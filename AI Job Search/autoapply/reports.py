"""Reports: per-company scan status, job lists, and CSV / Excel exports."""

from __future__ import annotations

import csv
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Application, Company, CompanyScan, Job, JobEvaluation, ScanRun

CLASS_ORDER = {"HIGH MATCH": 0, "POTENTIAL MATCH": 1, "NEEDS HUMAN REVIEW": 2, "NOT ELIGIBLE": 3}

JOB_COLUMNS = ["classification", "score", "company", "title", "location", "workplace", "experience_min_years",
               "posted_at", "status", "in_tracker", "application_state", "url", "apply_url", "reasons",
               "guard_verdict", "first_seen", "last_seen"]
COMPANY_COLUMNS = ["company", "tier", "priority", "regions", "ats_type", "ats_status", "scan_status", "reason",
                   "jobs_seen", "jobs_new", "jobs_closed", "attempts"]


def latest_run(session: Session) -> ScanRun | None:
    return session.scalar(select(ScanRun).order_by(ScanRun.id.desc()))


def company_rows(session: Session, run_id: int | None = None) -> list[dict]:
    """One row per company: its scan in `run_id`, or by default its most
    recent scan in any run (so a partial `scan --only` run does not hide the
    other companies' last known status)."""
    scans: dict[int, CompanyScan] = {}
    q = select(CompanyScan).order_by(CompanyScan.id)
    if run_id:
        q = q.where(CompanyScan.run_id == run_id)
    for cs in session.scalars(q):
        if cs.status not in ("pending", "running") or cs.company_id not in scans:
            scans[cs.company_id] = cs
    rows = []
    for c in session.scalars(select(Company).order_by(Company.name)):
        cs = scans.get(c.id)
        rows.append({
            "company": c.name, "tier": c.tier or "", "priority": c.priority or "",
            "regions": ", ".join(c.regions or []), "ats_type": c.ats_type or "", "ats_status": c.ats_status,
            "scan_status": cs.status if cs else "not in this run",
            "reason": (cs.reason if cs else c.ats_note) or "",
            "jobs_seen": cs.jobs_seen if cs else 0, "jobs_new": cs.jobs_new if cs else 0,
            "jobs_closed": cs.jobs_closed if cs else 0, "attempts": cs.attempts if cs else 0,
        })
    return rows


def job_rows(session: Session, classes: set[str] | None = None, include_closed: bool = False) -> list[dict]:
    rows = []
    q = select(Job)
    if not include_closed:
        q = q.where(Job.status == "open")
    for job in session.scalars(q):
        ev = session.scalar(select(JobEvaluation).where(JobEvaluation.job_id == job.id)
                            .order_by(JobEvaluation.id.desc()))
        cls = ev.classification if ev else "NEEDS HUMAN REVIEW"
        if classes and cls not in classes:
            continue
        app = session.scalar(select(Application).where(Application.job_id == job.id))
        rows.append({
            "classification": cls, "score": ev.score if ev else "", "company": job.company.name,
            "title": job.title, "location": job.location or "", "workplace": job.workplace or "",
            "experience_min_years": job.experience_min_years if job.experience_min_years is not None else "",
            "posted_at": job.posted_at or "", "status": job.status, "in_tracker": "yes" if job.in_tracker else "",
            "application_state": app.state if app else "", "url": job.canonical_url, "apply_url": job.apply_url or "",
            "reasons": " | ".join(ev.reasons) if ev else "", "guard_verdict": job.guard_verdict or "",
            "first_seen": job.first_seen.isoformat()[:19], "last_seen": job.last_seen.isoformat()[:19],
        })
    rows.sort(key=lambda r: (CLASS_ORDER.get(r["classification"], 9), -(r["score"] or 0), r["company"]))
    return rows


def _safe_cell(value):
    """Stop spreadsheet formula injection from third-party text (a posting
    title starting with '=' would otherwise run as a formula)."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def write_csv(rows: list[dict], columns: list[str], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _safe_cell(r.get(k, "")) for k in columns})
    return path


def write_xlsx(sheets: dict[str, tuple[list[str], list[dict]]], path: Path) -> Path:
    import openpyxl
    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter

    path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, (columns, rows) in sheets.items():
        ws = wb.create_sheet(name[:31])
        ws.append(columns)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for r in rows:
            ws.append([_safe_cell(r.get(c, "")) for c in columns])
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(columns, start=1):
            width = max([len(str(col))] + [min(60, len(str(r.get(col, "")))) for r in rows[:500]]) + 2
            ws.column_dimensions[get_column_letter(i)].width = min(62, width)
    wb.save(path)
    return path


def export_all(session: Session, out_dir: Path, stamp: str) -> list[Path]:
    jobs = job_rows(session)
    matches = [r for r in jobs if r["classification"] in ("HIGH MATCH", "POTENTIAL MATCH", "NEEDS HUMAN REVIEW")]
    comps = company_rows(session)
    return [
        write_csv(jobs, JOB_COLUMNS, out_dir / f"jobs_{stamp}.csv"),
        write_csv(comps, COMPANY_COLUMNS, out_dir / f"companies_{stamp}.csv"),
        write_xlsx({"Matches": (JOB_COLUMNS, matches), "All open jobs": (JOB_COLUMNS, jobs),
                    "Company scan status": (COMPANY_COLUMNS, comps)}, out_dir / f"autoapply_{stamp}.xlsx"),
    ]
