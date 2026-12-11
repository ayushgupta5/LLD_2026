"""Command line: python -m autoapply <command> ...

Commands that only read public listings (import, resolve, scan, report,
export) run unattended. Nothing in this CLI submits an application: the
submit path is phase 5 and will require an approval recorded for the exact
application version (see applications.authorize_submission).
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select

from .config import get_settings
from .db import make_sessionmaker, session_scope
from .logging_setup import setup_logging


def _ctx(args):
    settings = get_settings()
    settings.ensure_dirs()
    setup_logging(settings.data_dir / "logs", verbose=getattr(args, "verbose", False))
    return settings, make_sessionmaker(settings.db_url)


def cmd_import(args) -> int:
    from .companies import import_companies

    settings, factory = _ctx(args)
    with session_scope(factory) as s:
        rep = import_companies(s, Path(args.file).expanduser())
    print(f"rows read: {rep.rows_read}  created: {len(rep.created)}  merged across sheets: {len(rep.merged)}  "
          f"updated: {len(rep.updated)}  skipped: {len(rep.skipped)}")
    for name in rep.merged:
        print(f"  merged: {name}")
    for where, why in rep.skipped:
        print(f"  skipped {where}: {why}")
    return 0


def cmd_resume(args) -> int:
    from . import resume

    settings, factory = _ctx(args)
    with session_scope(factory) as s:
        if args.action == "register":
            path = Path(args.path).expanduser() if args.path else settings.resume_path
            rec = resume.register(s, path)
            print(f"registered {Path(rec.path).name}  sha256={rec.sha256}  {rec.size_bytes} bytes (file left untouched)")
        else:
            rec = resume.verify(s)
            print(f"OK {Path(rec.path).name} sha256={rec.sha256}")
    return 0


def cmd_resolve(args) -> int:
    from .ats.resolver import load_portals, resolve
    from .http import PoliteClient
    from .models import Company

    settings, factory = _ctx(args)
    portals = load_portals(settings.portals_file)
    client = PoliteClient(settings)
    try:
        with session_scope(factory) as s:
            q = select(Company).order_by(Company.name)
            if args.only:
                q = q.where(Company.normalized_name.in_([o.lower() for o in args.only]))
            for c in s.scalars(q):
                status = resolve(client, c, portals, force=args.force)
                print(f"{status:13} {c.name:32} {c.ats_type or '':16} {(c.ats_note or '')[:110]}")
                s.commit()
    finally:
        client.close()
    return 0


def cmd_scan(args) -> int:
    from .candidate import load_candidate
    from .scanner import ScanLocked, run_scan

    settings, factory = _ctx(args)
    candidate = load_candidate(settings.candidate_file)

    def progress(name, status):
        print(f"  {status:12} {name}", flush=True)

    try:
        run_id = run_scan(settings, factory, candidate, trigger=args.trigger, resume=args.resume,
                          only=args.only, workers=args.workers, force_resolve=args.force_resolve,
                          progress=progress)
    except ScanLocked as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\ninterrupted; continue with: python -m autoapply scan --resume", file=sys.stderr)
        return 130
    args.run = run_id
    return cmd_report(args, reuse=(settings, factory))


def cmd_rescore(args) -> int:
    from .candidate import load_candidate
    from .scanner import rescore_open_jobs

    settings, factory = _ctx(args)
    candidate = load_candidate(settings.candidate_file)
    with session_scope(factory) as s:
        print(f"re-scored {rescore_open_jobs(s, candidate)} open jobs with the current rules (no network)")
    return 0


def cmd_report(args, reuse=None) -> int:
    from .reports import company_rows, job_rows, latest_run

    settings, factory = reuse or _ctx(args)
    with session_scope(factory) as s:
        run = latest_run(s)
        if run is None:
            print("no scans yet")
            return 0
        comps = company_rows(s, getattr(args, "run", None))
        print(f"\nScan run {run.id} ({run.trigger}, {run.status}) started {run.started_at:%Y-%m-%d %H:%M} UTC")
        print("Company status (latest scan of each company): " + ", ".join(f"{k} {v}" for k, v in Counter(r['scan_status'] for r in comps).most_common()))
        if not args.quiet_companies:
            for r in comps:
                print(f"  {r['scan_status']:13} {r['company']:32} {r['reason'][:100]}")
        jobs = job_rows(s)
        print("\nOpen jobs: " + ", ".join(f"{k} {v}" for k, v in Counter(r['classification'] for r in jobs).most_common()))
        shown = [r for r in jobs if r["classification"] in ("HIGH MATCH", "POTENTIAL MATCH", "NEEDS HUMAN REVIEW")]
        for r in shown[: args.limit]:
            flag = " [already in tracker]" if r["in_tracker"] else ""
            print(f"  {r['score']:>3} {r['classification']:18} {r['company']:18} {r['title'][:55]:55} "
                  f"{r['location'][:30]}{flag}")
            print(f"      {r['url']}")
    return 0


def cmd_export(args) -> int:
    from .reports import export_all

    settings, factory = _ctx(args)
    out = Path(args.out).expanduser() if args.out else settings.data_dir / "exports"
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    with session_scope(factory) as s:
        for p in export_all(s, out, stamp):
            print(p)
    return 0


def _open(path: Path) -> None:
    import webbrowser
    webbrowser.open(path.resolve().as_uri())


def cmd_dashboard(args, reuse=None) -> int:
    from .dashboard import write

    settings, factory = reuse or _ctx(args)
    with session_scope(factory) as s:
        path = write(s, settings.data_dir / "dashboard")
    print(f"dashboard: {path}")
    if not args.no_open:
        _open(path)
    return 0


def cmd_daily(args) -> int:
    """The Play button: scan every company (read-only), export, rebuild the
    dashboard and open it. Never applies or submits anything."""
    settings, factory = _ctx(args)
    if not args.no_scan:
        print("Scanning all companies (read-only). This takes a few minutes...", flush=True)
        scan_args = argparse.Namespace(trigger=args.trigger, resume=False, only=None, workers=args.workers,
                                       force_resolve=False, limit=0, quiet_companies=True, verbose=args.verbose)
        rc = cmd_scan(scan_args)
        if rc == 2:  # another scan holds the lock: still show the latest results
            print("Showing the latest results instead.", file=sys.stderr)
        elif rc != 0:
            print("Scan stopped early; the dashboard shows what was saved.", file=sys.stderr)
    cmd_export(argparse.Namespace(out=None, verbose=args.verbose))
    return cmd_dashboard(args, reuse=(settings, factory))


def cmd_status(args) -> int:
    from .models import Application, Company, Job, ResumeRecord, ScanRun

    settings, factory = _ctx(args)
    with session_scope(factory) as s:
        print(f"database: {settings.db_url}")
        print(f"companies: {s.scalar(select(func.count(Company.id)))}  "
              f"jobs open: {s.scalar(select(func.count(Job.id)).where(Job.status == 'open'))}  "
              f"applications: {s.scalar(select(func.count(Application.id)))}  "
              f"scan runs: {s.scalar(select(func.count(ScanRun.id)))}")
        rec = s.scalar(select(ResumeRecord).where(ResumeRecord.active.is_(True)))
        print(f"resume: {Path(rec.path).name + ' ' + rec.sha256[:16] + '...' if rec else 'not registered'}")
        print(f"candidate profile: {'present' if settings.candidate_file.is_file() else 'MISSING'} "
              f"({settings.candidate_file})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m autoapply", description=__doc__.split("\n\n")[0])
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("import", help="import companies from an Excel or CSV file")
    sp.add_argument("file")
    sp.set_defaults(func=cmd_import)

    sp = sub.add_parser("resume", help="register or verify the original resume PDF (read-only)")
    sp.add_argument("action", choices=["register", "verify"])
    sp.add_argument("--path")
    sp.set_defaults(func=cmd_resume)

    sp = sub.add_parser("resolve", help="find and verify each company's job board")
    sp.add_argument("--only", nargs="*")
    sp.add_argument("--force", action="store_true", help="re-probe even if checked within 7 days")
    sp.set_defaults(func=cmd_resolve)

    sp = sub.add_parser("scan", help="scan all companies' boards (read-only)")
    sp.add_argument("--resume", action="store_true", help="continue the last interrupted run")
    sp.add_argument("--only", nargs="*", help="normalized company names, e.g. amazon google")
    sp.add_argument("--workers", type=int, default=4)
    sp.add_argument("--force-resolve", action="store_true")
    sp.add_argument("--trigger", default="manual", choices=["manual", "scheduled"])
    sp.add_argument("--limit", type=int, default=40)
    sp.add_argument("--quiet-companies", action="store_true")
    sp.set_defaults(func=cmd_scan)

    sp = sub.add_parser("rescore", help="re-score stored open jobs with the current rules (offline)")
    sp.set_defaults(func=cmd_rescore)

    sp = sub.add_parser("report", help="print the latest scan's company status and matches")
    sp.add_argument("--limit", type=int, default=40)
    sp.add_argument("--quiet-companies", action="store_true")
    sp.set_defaults(func=cmd_report)

    sp = sub.add_parser("export", help="write CSV and Excel exports")
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("dashboard", help="rebuild the daily HTML dashboard from stored results (offline) and open it")
    sp.add_argument("--no-open", action="store_true")
    sp.set_defaults(func=cmd_dashboard)

    sp = sub.add_parser("daily", help="the Play button: scan, export, rebuild the dashboard and open it (never applies)")
    sp.add_argument("--no-scan", action="store_true", help="skip the scan; just rebuild from stored results")
    sp.add_argument("--no-open", action="store_true")
    sp.add_argument("--workers", type=int, default=4)
    sp.add_argument("--trigger", default="manual", choices=["manual", "scheduled"])
    sp.set_defaults(func=cmd_daily)

    sp = sub.add_parser("status", help="show database, resume and profile status")
    sp.set_defaults(func=cmd_status)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)
