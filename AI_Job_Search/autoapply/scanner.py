"""Scan runs: resolve each company's board, list its jobs, store and score them.

Guarantees:
  * every company in scope gets a CompanyScan row with a final status and a
    reason - nothing is skipped silently;
  * each company is committed on its own, so an interrupted run resumes where
    it stopped (`scan --resume`) and finished companies are not fetched again;
  * a lock file stops two scans running at once;
  * jobs are upserted on (company, source, external_id) and canonical URL, so
    re-running a scan never duplicates a job, and a job that disappears from a
    complete listing is marked closed (never deleted);
  * scans only read public listings. Nothing here prepares or submits an
    application.
"""

from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from . import matching
from .ats import ADAPTERS
from .ats.base import AdapterError, JobPosting
from .ats.resolver import load_portals, resolve
from .candidate import Candidate
from .config import Settings
from .db import session_scope
from .dedup import TrackerIndex, canonical_url, content_hash, dedup_key
from .http import FetchBlocked, FetchError, PoliteClient
from .logging_setup import log
from .models import Company, CompanyScan, Job, JobEvaluation, ScanRun, audit, utcnow

logger = logging.getLogger("autoapply.scanner")

STATUS_FOR_ATS = {
    "unsupported": "unsupported",
    "none_found": "no_portal",
    "needs_review": "needs_review",
    "unresolved": "no_portal",
}


class ScanLocked(RuntimeError):
    pass


@contextmanager
def scan_lock(path: Path):
    """Exclusive lock file holding the owner's pid; a stale lock (dead pid) is replaced."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        try:
            pid = int(path.read_text().strip() or 0)
        except (OSError, ValueError):
            pid = 0
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except ProcessLookupError:
                alive = False
            except PermissionError:
                alive = True
        if alive:
            raise ScanLocked(f"another scan is running (pid {pid}); lock file {path}")
        path.unlink(missing_ok=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        path.unlink(missing_ok=True)


@dataclass
class CompanyResult:
    status: str
    reason: str
    seen: int = 0
    new: int = 0
    closed: int = 0


def _evaluate(session: Session, job: Job, candidate: Candidate) -> bool:
    """Score the job with the current rules unless already done; True if a new evaluation was added."""
    exists = session.scalar(select(JobEvaluation.id).where(
        JobEvaluation.job_id == job.id, JobEvaluation.content_hash == job.content_hash,
        JobEvaluation.evaluator == "rules", JobEvaluation.rules_version == matching.RULES_VERSION))
    if exists:
        return False
    ev = matching.evaluate(job.title, job.description, job.location, job.workplace, candidate)
    job.experience_min_years = ev.experience_min_years
    session.add(JobEvaluation(job_id=job.id, content_hash=job.content_hash, evaluator="rules",
                              rules_version=matching.RULES_VERSION, score=ev.score,
                              classification=ev.classification, reasons=ev.reasons))
    return True


def rescore_open_jobs(session: Session, candidate: Candidate) -> int:
    """Re-run the current rules over stored open jobs (no network). Jobs
    already scored by this rules version are left alone. Returns the count."""
    n = 0
    for job in session.scalars(select(Job).where(Job.status == "open")):
        n += _evaluate(session, job, candidate)
    return n


def upsert_jobs(session: Session, company: Company, source: str, postings: list[JobPosting],
                candidate: Candidate, tracker: TrackerIndex | None, complete: bool) -> tuple[int, int, int]:
    """Store postings; return (seen, new, closed). Idempotent."""
    now = utcnow()
    seen_ids: set[int] = set()
    new = 0
    for p in postings:
        if not p.url or not p.external_id:
            continue
        curl = canonical_url(p.url)
        job = session.scalar(select(Job).where(Job.company_id == company.id, Job.source == source,
                                               Job.external_id == p.external_id))
        if job is None:
            job = session.scalar(select(Job).where(Job.canonical_url == curl))
        if job is not None and job.id in seen_ids:
            continue  # same posting listed twice in one board response
        chash = content_hash(p.title, p.location, p.description)
        if job is None:
            job = Job(company_id=company.id, source=source, external_id=p.external_id, canonical_url=curl,
                      dedup_key=dedup_key(company.name, p.title), title=p.title, content_hash=chash,
                      first_seen=now)
            session.add(job)
            new += 1
        elif job.description and not p.description:
            # A listing without the description (filtered out this time) must not wipe what we have.
            chash = job.content_hash
        job.title = p.title
        job.location = p.location
        job.workplace = p.workplace
        if p.description:
            job.description = p.description
            job.guard_verdict = p.guard_verdict
        job.apply_url = p.apply_url or job.apply_url
        job.posted_at = p.posted_at or job.posted_at
        job.salary_text = p.salary_text or job.salary_text
        job.content_hash = chash
        job.last_seen = now
        if job.status != "open":
            job.status, job.closed_at = "open", None
        if tracker is not None:
            job.in_tracker = tracker.contains(company.name, p.title)
        session.flush()
        seen_ids.add(job.id)
        _evaluate(session, job, candidate)
    closed = 0
    if complete:
        stale = session.scalars(select(Job).where(Job.company_id == company.id, Job.source == source,
                                                  Job.status == "open", Job.id.not_in(seen_ids or {-1})))
        for job in stale:
            job.status, job.closed_at = "closed", now
            closed += 1
    return len(seen_ids), new, closed


def scan_company(session: Session, client: PoliteClient, company: Company, candidate: Candidate,
                 portals: dict, tracker: TrackerIndex | None, settings: Settings,
                 force_resolve: bool = False) -> CompanyResult:
    ats_status = resolve(client, company, portals, force=force_resolve)
    if ats_status != "verified":
        return CompanyResult(STATUS_FOR_ATS.get(ats_status, "no_portal"), company.ats_note or ats_status)
    adapter = ADAPTERS.get(company.ats_type or "")
    if adapter is None:
        return CompanyResult("unsupported", f"no adapter for {company.ats_type}")
    limit = settings.max_jobs_per_company
    cfg = company.ats_config or {}
    if cfg.get("min_interval") and cfg.get("host"):
        client.slow_down(cfg["host"], cfg["min_interval"])
    try:
        postings = adapter.fetch(
            client, company.ats_config or {},
            title_filter=matching.make_title_filter(),
            location_filter=matching.make_location_filter(candidate, company.regions or []),
            regions=company.regions or ["India"], limit=limit)
    except FetchBlocked as exc:
        return CompanyResult("blocked", str(exc))
    except (FetchError, AdapterError) as exc:
        return CompanyResult("failed", str(exc))
    except (KeyError, ValueError, TypeError) as exc:
        return CompanyResult("failed", f"unexpected response from {company.ats_type}: {type(exc).__name__}: {exc}")
    complete = len(postings) < limit
    seen, new, closed = upsert_jobs(session, company, company.ats_type, postings, candidate, tracker, complete)
    note = f"{seen} engineering postings via {company.ats_type}"
    if seen == 0:
        note += (" - the board has no engineering roles listed; if the company is hiring, it may have moved to "
                 "another portal (check its careers page)")
    if not complete:
        note += f" (stopped at the {limit}-job cap; closed-job detection skipped)"
    return CompanyResult("ok", note, seen, new, closed)


def _start_or_resume(session: Session, trigger: str, resume: bool, company_ids: list[int]) -> ScanRun:
    if resume:
        run = session.scalar(select(ScanRun).where(ScanRun.status.in_(("running", "interrupted")))
                             .order_by(ScanRun.id.desc()))
        if run is not None:
            run.status = "running"
            return run
    run = ScanRun(trigger=trigger, status="running")
    session.add(run)
    session.flush()
    for cid in company_ids:
        session.add(CompanyScan(run_id=run.id, company_id=cid, status="pending"))
    audit(session, trigger, "scan_started", "scan_run", run.id, companies=len(company_ids))
    return run


def run_scan(settings: Settings, factory: sessionmaker[Session], candidate: Candidate, *,
             trigger: str = "manual", resume: bool = False, only: list[str] | None = None,
             workers: int = 4, force_resolve: bool = False, client: PoliteClient | None = None,
             progress=None) -> int:
    """Run (or resume) a scan; return the ScanRun id."""
    own_client = client is None
    client = client or PoliteClient(settings)
    portals = load_portals(settings.portals_file)
    tracker = TrackerIndex(settings.tracker_csv) if settings.tracker_csv.is_file() else None
    with scan_lock(settings.data_dir / "scan.lock"):
        with session_scope(factory) as s:
            q = select(Company.id).order_by(Company.id)
            if only:
                keys = [k.lower() for k in only]
                q = q.where(Company.normalized_name.in_(keys))
            ids = list(s.scalars(q))
            run = _start_or_resume(s, trigger, resume, ids)
            run_id = run.id
            pending = list(s.scalars(select(CompanyScan.id).where(
                CompanyScan.run_id == run_id, CompanyScan.status.in_(("pending", "running")))))

        def work(cs_id: int) -> tuple[str, str]:
            # Short transaction to mark the company as running. The scan itself
            # does its network calls before its first write, so a SQLite write
            # lock is never held while waiting on a remote server.
            with session_scope(factory) as s:
                cs = s.get(CompanyScan, cs_id)
                cs.status, cs.started_at, cs.attempts = "running", utcnow(), cs.attempts + 1
            with session_scope(factory) as s:
                cs = s.get(CompanyScan, cs_id)
                company = cs.company
                try:
                    result = scan_company(s, client, company, candidate, portals, tracker, settings, force_resolve)
                except Exception as exc:  # a bug in one adapter must not stop the run
                    logger.exception("scan of %s crashed", company.name)
                    result = CompanyResult("failed", f"internal error: {type(exc).__name__}: {exc}")
                cs.status, cs.reason = result.status, result.reason[:2000]
                cs.jobs_seen, cs.jobs_new, cs.jobs_closed = result.seen, result.new, result.closed
                cs.finished_at = utcnow()
                s.get(ScanRun, run_id).heartbeat_at = utcnow()
                log(logger, logging.INFO, "company scanned", company=company.name, status=result.status,
                    seen=result.seen, new=result.new)
                return company.name, result.status

        try:
            with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
                futures = [pool.submit(work, cs_id) for cs_id in pending]
                for fut in as_completed(futures):
                    name, status = fut.result()
                    if progress:
                        progress(name, status)
        except KeyboardInterrupt:
            with session_scope(factory) as s:
                s.get(ScanRun, run_id).status = "interrupted"
                audit(s, trigger, "scan_interrupted", "scan_run", run_id)
            raise
        finally:
            if own_client:
                client.close()

        with session_scope(factory) as s:
            run = s.get(ScanRun, run_id)
            counts: dict[str, int] = {}
            for cs in run.company_scans:
                counts[cs.status] = counts.get(cs.status, 0) + 1
            run.summary = {"companies": counts, "requests": client.request_count}
            run.status = "completed"
            run.finished_at = datetime.now(timezone.utc)
            audit(s, trigger, "scan_completed", "scan_run", run_id, **counts)
    return run_id
