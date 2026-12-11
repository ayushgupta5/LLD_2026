# autoapply

An approval-gated job search agent. It reads your company list, finds each company's official job board, lists the software engineering roles, scores them against your verified profile, and reports every company's scan status. It **never submits an application by itself**.

Design record, risks and phase plan: [ARCHITECTURE.md](ARCHITECTURE.md).

## What works today (phases 1-3)

| Capability | Where |
|---|---|
| Import companies from Excel (every sheet with a `Company` column) or CSV; merges a company listed on several sheets | `companies.py` |
| Find and verify each company's board: curated `ats/portals.yaml`, a career URL in the input file, or probing the Greenhouse, SmartRecruiters, Lever and Ashby public APIs (a board counts as verified only if it names the company) | `ats/resolver.py` |
| Read jobs from Greenhouse, Lever, Ashby, SmartRecruiters, Workday, Oracle Recruiting Cloud, Jibe (iCIMS) career sites, Teamtailor RSS, Indeed-format XML job feeds, amazon.jobs, Google Careers, Atlassian and PhonePe | `ats/*.py` |
| Polite HTTP: robots.txt first (RFC 9309), per-host rate limit, retries with backoff and `Retry-After`, generic User-Agent with no personal data | `http.py` |
| Clean every description with `tools/posting_guard.py` (hidden text, invisible characters, prompt-injection lines) and keep its verdict | `ats/base.py` |
| Score 0-100 and classify each job as HIGH MATCH, POTENTIAL MATCH, NOT ELIGIBLE or NEEDS HUMAN REVIEW, with reasons | `matching.py` |
| Resumable scan runs: a status and reason for every company, a lock against parallel runs, closed-job detection, no duplicates | `scanner.py` |
| Duplicate prevention: unique canonical URL, unique (company, source, job id), and a check against `job_search_tracker.csv` | `dedup.py`, `models.py` |
| Resume guard: the original PDF is read-only, SHA-256 registered and re-checked before use | `resume.py` |
| Approval gate: submission needs an approval for the exact current version, unexpired and unused, with the resume unchanged | `applications.py` |
| CSV and Excel exports; JSON logs with e-mail and phone numbers masked; audit trail in the database | `reports.py`, `logging_setup.py`, `models.AuditLog` |
| Daily dashboard: one offline HTML page with today's matches, a link to each official job page, and the companies to check by hand; a double-click Play button (`Daily Job Search.command`) runs scan, export and dashboard | `dashboard.py`, `cli.py` |

Not built yet: Claude scoring, form filling, the FastAPI approval dashboard, Telegram and the scheduler (phases 4-7). Day-to-day use is described in `JOB_SEARCH_README.md` at the repository root.

## Setup

```bash
python3 -m venv .venv
```

```bash
.venv/bin/python -m pip install -r requirements-autoapply.txt
```

Copy `autoapply/candidate.example.yaml` to `autoapply_data/candidate.yaml` and fill it with verified facts only. `autoapply_data/` is git-ignored: it holds the database, logs, exports and your profile.

Optional settings go in environment variables or the git-ignored `.env`, all prefixed `AUTOAPPLY_` (for example `AUTOAPPLY_RESUME_PATH`, `AUTOAPPLY_MIN_HOST_INTERVAL`, `AUTOAPPLY_DATABASE_URL=postgresql+psycopg://...`). See `config.py`. Nothing secret is stored in code or in the database.

## Usage

```bash
.venv/bin/python -m autoapply import "/path/to/Job Switch Tracker 2027.xlsx"
```

```bash
.venv/bin/python -m autoapply resume register
```

```bash
.venv/bin/python -m autoapply scan
```

```bash
.venv/bin/python -m autoapply scan --only amazon google
```

```bash
.venv/bin/python -m autoapply scan --resume
```

```bash
.venv/bin/python -m autoapply report --limit 50
```

```bash
.venv/bin/python -m autoapply rescore
```

```bash
.venv/bin/python -m autoapply export
```

```bash
.venv/bin/python -m autoapply status
```

```bash
.venv/bin/python -m autoapply daily
```

```bash
.venv/bin/python -m autoapply dashboard
```

- `scan` is read-only. A run interrupted with Ctrl-C (or a crash) continues with `--resume`; finished companies are not fetched again.
- `resolve --force` (or `scan --force-resolve`) re-probes boards; a probe result is otherwise reused for 7 days.
- `rescore` re-applies the current matching rules to stored jobs without any network request.
- `daily` is the Play button: a full read-only scan, an export, then the dashboard (`autoapply_data/dashboard/index.html`) opened in the browser. `--no-scan` skips the scan. `dashboard` only rebuilds and opens the page, offline. Posting text reaches the page only as escaped JSON rendered with `textContent`, and a Content-Security-Policy blocks all network loads; applied / not-interested marks stay in the browser's local storage.
- `report` shows each company's most recent scan, so a partial `scan --only` run does not hide the rest.
- A board found by probing is verified only when its name is the company's name (legal and generic words such as Inc, LLP, Global or Job Board are ignored); anything else is `needs_review`. The SmartRecruiters API is disallowed by its robots.txt, so it is reported as "not checked" rather than probed.
- To add a board the resolver cannot find, add an entry to `ats/portals.yaml` (after checking the company's own careers page) or a `Career URL` column to the input file.

## Company scan statuses

| Status | Meaning |
|---|---|
| `ok` | Board read; the reason gives the number of engineering postings |
| `no_portal` | No public board found; the reason lists what was tried |
| `needs_review` | A board was found but does not name the company, so it was not scanned |
| `unsupported` | Custom portal with no adapter yet (for example Meta) |
| `blocked` | robots.txt disallows it, or robots.txt was unreachable |
| `failed` | The board answered with an error after retries; the reason has the detail |

## Safety rules built into the code

- No code path submits an application without `applications.authorize_submission`, which checks the approval's version hash, expiry and single use, and re-hashes the resume. Editing an application creates a new version, which voids earlier approvals. The CLI has no submit command.
- `resume.py` opens the PDF only with mode `rb`. A test checks this on the code itself.
- Questions without a verified answer put the application in `needs_human`; they are never guessed.
- Postings are third-party data: they are cleaned, never followed as instructions, and spreadsheet exports escape cells starting with `=`, `+`, `-` or `@`.
- No CAPTCHA solving, no login automation, no anti-bot evasion. A blocked or failed site is reported, not worked around.

## Tests

```bash
.venv/bin/python -m unittest tests.test_autoapply_resume tests.test_autoapply_approval tests.test_autoapply_matching tests.test_autoapply_import tests.test_autoapply_scan
```

They use a temporary database and a fake network. When the dependencies are not installed (as in this repo's CI), the files are skipped.
