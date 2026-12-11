"""Original-resume protection.

The resume PDF is the source of truth. This module only ever opens it in
binary read mode: there is no code path that writes, renames or regenerates
it. Its SHA-256 is registered once and re-checked before every use; any
mismatch stops the workflow and asks the human.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import ResumeRecord, audit


class ResumeIntegrityError(RuntimeError):
    pass


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _check_pdf(path: Path) -> None:
    if not path.is_file():
        raise ResumeIntegrityError(f"resume not found at {path}")
    with path.open("rb") as fh:
        if fh.read(5) != b"%PDF-":
            raise ResumeIntegrityError(f"{path.name} is not a PDF file")


def register(session: Session, path: Path, actor: str = "cli") -> ResumeRecord:
    """Record the resume's hash. Re-registering a different file requires an
    explicit call; the previous record is deactivated, never deleted."""
    path = path.resolve()
    _check_pdf(path)
    digest = sha256_of(path)
    current = active_record(session)
    if current and current.sha256 == digest and current.path == str(path):
        return current
    if current:
        current.active = False
    rec = ResumeRecord(path=str(path), sha256=digest, size_bytes=path.stat().st_size, active=True)
    session.add(rec)
    session.flush()
    audit(session, actor, "resume_registered", "resume", rec.id, sha256=digest, file=path.name,
          replaced=current.sha256 if current else None)
    return rec


def active_record(session: Session) -> ResumeRecord | None:
    return session.scalar(select(ResumeRecord).where(ResumeRecord.active.is_(True)).order_by(ResumeRecord.id.desc()))


def verify(session: Session) -> ResumeRecord:
    """Re-hash the registered resume; raise if missing or changed."""
    rec = active_record(session)
    if rec is None:
        raise ResumeIntegrityError("no resume registered; run: python -m autoapply resume register")
    path = Path(rec.path)
    _check_pdf(path)
    digest = sha256_of(path)
    if digest != rec.sha256:
        raise ResumeIntegrityError(
            f"{path.name} changed since it was registered (expected {rec.sha256[:12]}..., found {digest[:12]}...). "
            "Nothing will be uploaded until you re-register it deliberately."
        )
    return rec
