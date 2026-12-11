"""Application lifecycle and the approval gate.

`authorize_submission` is the ONLY function that can release an application
for submission, and `submit` is the only caller allowed to invoke a portal
submitter. The gate requires, all at once:

  * the application is in state "approved";
  * an approve decision exists for the application's CURRENT version hash;
  * that approval is unexpired and has not been used before;
  * the registered resume still hashes to the value the application was built
    with (no silent substitution);
  * no other application for the same job was already submitted.

Editing anything about an application (answers, resume, job content) produces
a new version hash, which voids every earlier approval. Scheduled runs never
call `submit`: no approval, no submission.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import resume as resume_mod
from .models import Application, Approval, Job, audit

STATES = {"prepared", "pending_approval", "approved", "submitting", "submitted",
          "rejected", "expired", "failed", "needs_human", "withdrawn"}
FINAL = {"submitted", "rejected", "withdrawn"}


class ApprovalError(RuntimeError):
    pass


class SubmissionNotApproved(ApprovalError):
    pass


class DuplicateApplication(RuntimeError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime | None) -> datetime | None:
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def compute_version_hash(job: Job, answers: dict, resume_sha256: str) -> str:
    blob = json.dumps({"job": job.content_hash, "job_id": job.id, "answers": answers, "resume": resume_sha256},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def prepare(session: Session, job: Job, answers: dict, uncertain: list | None = None,
            actor: str = "agent") -> Application:
    if job.status != "open":
        raise ApprovalError(f"job {job.id} is {job.status}; not preparing an application")
    if job.in_tracker:
        raise DuplicateApplication(f"{job.company.name} / {job.title} is already in job_search_tracker.csv")
    existing = session.scalar(select(Application).where(Application.job_id == job.id))
    if existing is not None:
        raise DuplicateApplication(f"job {job.id} already has application {existing.id} ({existing.state})")
    rec = resume_mod.verify(session)
    app = Application(job_id=job.id, answers=answers, uncertain=list(uncertain or []),
                      resume_sha256=rec.sha256, state="needs_human" if uncertain else "pending_approval",
                      version_hash=compute_version_hash(job, answers, rec.sha256))
    session.add(app)
    session.flush()
    audit(session, actor, "application_prepared", "application", app.id, job_id=job.id,
          version_hash=app.version_hash, uncertain=len(app.uncertain))
    return app


def update_answers(session: Session, app: Application, answers: dict, uncertain: list | None = None,
                   actor: str = "agent") -> Application:
    """Any change is a new version: earlier approvals stop counting."""
    if app.state in FINAL or app.state == "submitting":
        raise ApprovalError(f"application {app.id} is {app.state}; it cannot be changed")
    rec = resume_mod.verify(session)
    app.answers = answers
    app.uncertain = list(uncertain or [])
    app.resume_sha256 = rec.sha256
    app.version += 1
    app.version_hash = compute_version_hash(app.job, answers, rec.sha256)
    app.state = "needs_human" if app.uncertain else "pending_approval"
    audit(session, actor, "application_revised", "application", app.id, version=app.version,
          version_hash=app.version_hash)
    return app


def record_decision(session: Session, app: Application, version_hash: str, decision: str,
                    actor: str, channel: str, ttl_hours: int = 48) -> Approval:
    if decision not in ("approve", "reject"):
        raise ApprovalError(f"unknown decision {decision!r}")
    if not actor:
        raise ApprovalError("an approval must name an authenticated actor")
    if version_hash != app.version_hash:
        audit(session, actor, "approval_stale", "application", app.id, offered=version_hash, current=app.version_hash)
        raise ApprovalError("this approval is for an older version of the application; review the current one")
    if decision == "approve" and app.state != "pending_approval":
        raise ApprovalError(f"application {app.id} is {app.state}, not pending approval")
    if decision == "reject" and app.state in FINAL:
        raise ApprovalError(f"application {app.id} is already {app.state}")
    approval = Approval(application_id=app.id, version_hash=version_hash, decision=decision, actor=actor,
                        channel=channel,
                        expires_at=_now() + timedelta(hours=ttl_hours) if decision == "approve" else None)
    session.add(approval)
    app.state = "approved" if decision == "approve" else "rejected"
    session.flush()
    audit(session, actor, f"application_{decision}d", "application", app.id, channel=channel,
          version_hash=version_hash, approval_id=approval.id)
    return approval


def authorize_submission(session: Session, app: Application) -> Approval:
    if app.state != "approved":
        raise SubmissionNotApproved(f"application {app.id} is {app.state}, not approved")
    approval = session.scalar(
        select(Approval)
        .where(Approval.application_id == app.id, Approval.decision == "approve",
               Approval.version_hash == app.version_hash, Approval.consumed_at.is_(None))
        .order_by(Approval.id.desc())
    )
    if approval is None:
        raise SubmissionNotApproved(f"application {app.id} has no unused approval for its current version")
    if _aware(approval.expires_at) is not None and _aware(approval.expires_at) < _now():
        app.state = "expired"
        audit(session, "system", "approval_expired", "application", app.id, approval_id=approval.id)
        raise SubmissionNotApproved(f"approval {approval.id} expired; the application must be revalidated")
    rec = resume_mod.verify(session)
    if rec.sha256 != app.resume_sha256:
        raise SubmissionNotApproved("the registered resume differs from the one this application was approved with")
    other = session.scalar(select(Application).where(Application.job_id == app.job_id,
                                                     Application.state == "submitted"))
    if other is not None and other.id != app.id:
        raise DuplicateApplication(f"job {app.job_id} already has a submitted application")
    return approval


def submit(session: Session, app: Application, submitter: Callable[[Application], str],
           actor: str = "agent") -> Application:
    """Run `submitter` only after the gate passes. The approval is consumed
    before the portal is touched, so a crash can never replay it."""
    approval = authorize_submission(session, app)
    approval.consumed_at = _now()
    app.state = "submitting"
    audit(session, actor, "submission_started", "application", app.id, approval_id=approval.id)
    # Commit now: if the process dies mid-submit, the approval stays consumed
    # and the row says "submitting", so nothing can replay it automatically.
    session.commit()
    try:
        receipt = submitter(app)
    except Exception as exc:  # the portal said no, or the browser broke
        app.state = "failed"
        app.error = f"{type(exc).__name__}: {exc}"[:2000]
        audit(session, actor, "submission_failed", "application", app.id, error=type(exc).__name__)
        session.commit()  # keep the failure on record even though we re-raise
        raise
    app.state = "submitted"
    app.submitted_at = _now()
    audit(session, actor, "submission_succeeded", "application", app.id, receipt=str(receipt)[:300])
    return app
