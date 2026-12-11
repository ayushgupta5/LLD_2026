# autoapply: assessment, architecture and phased plan

Status date: 2026-12-11. This file is the living design record for the autonomous
job-search agent. The README next to it covers install and day-to-day use.

## 1. Existing implementation assessment

The repository is the open-source **AI Job Search** framework, personalised for
Ayush Kumar Gupta. It is a *Claude Code workflow*, not a service:

| Area | What exists | Reused by autoapply |
|---|---|---|
| Slash commands (`.claude/commands/*.md`) | `/setup`, `/scrape`, `/rank`, `/apply`, `/outcome`, `/interview`, `/upskill`, ... | Untouched. They keep working alongside autoapply. |
| Skills (`.claude/skills/`) | Candidate profile, evaluation rubric (eligibility gate, weights, thresholds), CV and cover-letter templates | The rubric thresholds and gates are mirrored in `autoapply/matching.py`. |
| `tools/job_key.py` | Canonical, collision-safe dedup key | Imported as the job dedup key. |
| `tools/robots_check.py` | RFC 9309 robots parser, cautious on ties | Imported; every host is robots-checked before scanning. |
| `tools/posting_guard.py` | Hidden-text / prompt-injection gate for postings | Imported; every job description is cleaned before it is stored or scored. |
| `tools/rank_state.py` | Tracker helpers (`norm`, `tracker_pairs`) | Imported; jobs already in `job_search_tracker.csv` are flagged as duplicates. |
| `job_search_tracker.csv` | Hand-run application tracker | Read for dedup. Never written by autoapply. |
| `tests/` | 72 unittest modules for the framework | New `tests/test_autoapply_*.py` follow the same style. |

What did **not** exist: no database, no server, no scheduler, no ATS adapters
(portal CLIs are opt-in TypeScript tools and none are installed), no form
automation, no approval flow, no notifications.

## 2. Missing functionality (against the requested spec)

1. Company registry with per-company scan status, built from the Excel list.
2. **Career-portal resolution.** The provided workbook (`Job Switch Tracker 2027.xlsx`)
   has 134 company rows but **no career URLs**, so the agent must find and verify each
   company's official job board itself, and say so per company when it cannot.
3. ATS adapters (Greenhouse, Lever, Ashby, SmartRecruiters, Workday, custom portals).
4. Persistent job store with dedup, change detection and closed-listing detection.
5. Deterministic eligibility rules + 0-100 score; Claude API refinement on top.
6. Resume integrity (SHA-256, never modified).
7. Application preparation (Playwright), approval gate, audited submission.
8. Dashboard (mobile + desktop), Telegram notifications.
9. Scheduler (2-3 runs/day), resumable runs, exports.

## 3. Critical risks and how the design handles them

| Risk | Handling |
|---|---|
| Submitting without consent | `applications.authorize_submission()` is the only path to a submit. It requires an `approve` decision bound to the **exact version hash** of the prepared application, unexpired and unused, plus a fresh resume hash check. Any edit changes the hash and voids prior approvals. Scheduled runs never call it. Covered by tests. |
| Resume altered or substituted | The resume is opened read-only, hashed and registered; every use re-hashes and refuses on mismatch. No code path writes to it. |
| CAPTCHA / MFA / login walls | Never bypassed. The adapter stops and the application becomes `needs_human` with the reason. Many Greenhouse/Workday forms carry reCAPTCHA, so for those the agent prepares everything and **you** press Submit in a prefilled browser window. |
| Site terms / rate limits | Official public job-board APIs first; robots.txt checked per host; per-host throttle; exponential backoff honouring `Retry-After`; a generic user agent with no personal data. LinkedIn, Naukri and similar are out of scope. |
| Wrong portal match (e.g. a "grab" board that is not Grab) | Auto-resolved boards are marked `verified` only when the board's own name matches the company; otherwise the company is `needs_review` with the evidence. |
| Experience misrepresented | The candidate file is the single source of truth. Your prompt says ~5 years; your CV dates (Nov 2020 to now) give 6.1. The agent uses the configured value and never rounds up. **Open question for you.** |
| Personal data in logs | Log formatter redacts e-mail addresses and phone numbers; resume contents are never logged; `autoapply_data/` is git-ignored. |
| Prompt injection inside postings | Descriptions pass through `posting_guard` and are treated as data; the Claude scorer (phase 4) receives them as quoted content with a fixed JSON schema. |

## 4. Architecture

```
autoapply/
  config.py        Settings from env / .env (AUTOAPPLY_*), paths, schedule, secrets
  db.py            SQLAlchemy engine + session_scope (transactions), SQLite now, Postgres-ready
  models.py        Company, ScanRun, CompanyScan, Job, JobEvaluation, Application, Approval, ResumeRecord, AuditLog
  candidate.py     Verified candidate profile (autoapply_data/candidate.yaml, git-ignored)
  companies.py     Excel/CSV importer (all sheets with a "Company" column, merge + aliases)
  http.py          Polite HTTP client: robots, per-host throttle, retries with backoff
  ats/
    base.py        Adapter protocol + JobPosting dataclass
    greenhouse.py  lever.py  ashby.py  smartrecruiters.py  workday.py
    amazon.py      google.py           (custom portals with public endpoints)
    resolver.py    portals.yaml seeds + verified auto-probing of ATS boards
  matching.py      Deterministic rules: title, seniority, location, experience, skills -> score + class
  scanner.py       Resumable scan runs with per-company status and reason, closes vanished jobs
  resume.py        SHA-256 register / verify, read-only
  applications.py  State machine + approval gate (the only route to submission)
  reports.py       Summary + CSV / XLSX export
  cli.py           python -m autoapply <command>
```

Planned for later phases: `scoring_claude.py` (Claude API, structured JSON),
`forms/` (Playwright fillers per ATS), `web/` (FastAPI dashboard + session auth),
`notify/telegram.py`, `scheduler.py` (APScheduler, Asia/Kolkata).

Application state machine:

```
prepared -> pending_approval -> approved -> submitting -> submitted
     \             |               |              \-> failed (retry needs new approval)
      \            +-> rejected    +-> expired (re-approve)
       +-> needs_human (missing info, CAPTCHA, login)
any edit -> new version_hash -> pending_approval (old approvals void)
```

## 5. Phased plan

| Phase | Scope | Status |
|---|---|---|
| 1 | Assessment, architecture, package skeleton, config, logging | done (this change) |
| 2 | Database models, company import, resume guard, dedup, approval gate + tests | done (this change) |
| 3 | Portal resolution + Greenhouse / Lever / Ashby / SmartRecruiters / Workday / Amazon / Google / Atlassian adapters, resumable scanner, deterministic matching, reports/exports | done (this change) |
| 4 | Claude API scoring (structured JSON, validated, cached by content hash) | next |
| 5 | Playwright form preparation (Greenhouse, Lever, Ashby first; Workday with your logged-in profile) | |
| 6 | FastAPI dashboard (mobile-friendly, authenticated), Telegram bot with approve/reject deep links | |
| 7 | APScheduler 2-3x daily, start/stop/manual run, run history | |
| 8-10 | Hardening, more custom adapters (Microsoft, Apple, Meta, Uber...), deployment docs | |
