"""Find and verify each company's official job board.

Order of precedence:
  1. portals.yaml (curated, checked by a human or by a recorded probe);
  2. a career URL given in the input file (ATS detected from the URL);
  3. auto-probing public ATS APIs with tokens derived from the company name.

An auto-probed board is only "verified" when the board itself names the
company. Anything weaker is "needs_review" and is NOT scanned, so another
employer's jobs can never be attributed to this one.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

import yaml

from ..companies import normalize_name
from ..http import FetchBlocked, FetchError, PoliteClient
from ..models import Company
from . import ADAPTERS
from .ashby import AshbyAdapter
from .greenhouse import GreenhouseAdapter
from .lever import LeverAdapter
from .smartrecruiters import SmartRecruitersAdapter

RECHECK_AFTER = timedelta(days=7)
_STOP = {"inc", "india", "the", "group", "holdings", "corporation", "corp", "co", "ltd", "llc", "research", "capital",
         "networks", "technologies", "bengaluru"}


def load_portals(path: Path) -> dict[str, dict]:
    if not path.is_file():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {normalize_name(k): v for k, v in data.items()}


def candidate_tokens(name: str) -> list[str]:
    words = [w for w in re.split(r"[^a-z0-9]+", name.lower()) if w]
    core = [w for w in words if w not in _STOP] or words
    out = ["".join(words), "".join(core), "-".join(core)]
    if len(core) > 1 and len(core[0]) >= 5:
        out.append(core[0])
    return list(dict.fromkeys(t for t in out if len(t) >= 3))


# Words a board may add to a company's name without naming a different business.
_BOARD_SUFFIXES = {"inc", "incorporated", "corp", "corporation", "co", "company", "ltd", "limited", "llc", "llp", "plc",
                   "gmbh", "bv", "ag", "sa", "pvt", "private", "global", "group", "holdings", "technologies",
                   "technology", "tech", "labs", "careers", "career", "jobs", "job", "board", "boards", "india", "hq", "the"}


def _core_words(name: str) -> list[str]:
    return [w for w in normalize_name(name).split() if w not in _BOARD_SUFFIXES]


def names_match(company: str, board: str | None) -> bool:
    """True only when the board's name is the company's name, ignoring legal
    and generic suffixes ("Zeta Global" = "Zeta", "Acme Corp" = "Acme").
    A board that adds other words ("Wise Worksite Field Sales") is a
    different business until a human says otherwise."""
    if not board:
        return False
    a, b = _core_words(company), _core_words(board)
    return bool(a) and a == b


def mentions(company: str, text: str) -> bool:
    """Whole-word mention of the company in posting text ("cred" must not match "credit")."""
    name = normalize_name(company)
    return bool(name) and f" {name} " in f" {normalize_name(text)} "


def from_url(url: str) -> tuple[str, dict] | None:
    parts = urlsplit(url if "://" in url else "https://" + url)
    host, segs = parts.netloc.lower(), [s for s in parts.path.split("/") if s]
    if host.endswith("greenhouse.io") and segs:
        return "greenhouse", {"token": segs[0]}
    if host in ("jobs.lever.co", "jobs.eu.lever.co") and segs:
        return "lever", {"token": segs[0], "region": "eu" if ".eu." in host else "global"}
    if host == "jobs.ashbyhq.com" and segs:
        return "ashby", {"token": segs[0]}
    if host in ("jobs.smartrecruiters.com", "careers.smartrecruiters.com") and segs:
        return "smartrecruiters", {"token": segs[0]}
    if host.endswith("myworkdayjobs.com") and segs:
        site = segs[1] if len(segs) > 1 and re.fullmatch(r"[a-z]{2}-[A-Z]{2}", segs[0]) else segs[0]
        return "workday", {"host": host, "tenant": host.split(".")[0], "site": site}
    return None


def _set(company: Company, ats: str | None, config: dict, status: str, note: str) -> None:
    company.ats_type, company.ats_config, company.ats_status, company.ats_note = ats, config, status, note
    company.ats_checked_at = datetime.now(timezone.utc)


def _probe(client: PoliteClient, company: Company) -> bool:
    """Try each public ATS API for each candidate token. Each API call is
    isolated: one API being blocked (robots.txt) or failing never stops the
    others from being tried, and a block is never mistaken for a board."""
    tried = candidate_tokens(company.name)
    weak: list[str] = []
    unavailable: dict[str, str] = {}  # api -> why it could not be checked

    def attempt(api: str, fn):
        if api in unavailable:
            return None
        try:
            return fn()
        except FetchBlocked as exc:
            unavailable[api] = f"{api} not checked: {exc}"
        except FetchError as exc:
            weak.append(f"{api}: {exc}")
        return None

    for token in tried:
        board = attempt("greenhouse", lambda: GreenhouseAdapter.board_name(client, token))
        if board is not None:
            if names_match(company.name, board):
                _set(company, "greenhouse", {"token": token}, "verified", f"Greenhouse board '{board}' ({token})")
                return True
            weak.append(f"greenhouse:{token} names itself '{board}'")
        sr = attempt("smartrecruiters", lambda: SmartRecruitersAdapter.probe(client, token))
        if sr:
            if any(names_match(company.name, n) for n in sr["names"]):
                _set(company, "smartrecruiters", {"token": token}, "verified",
                     f"SmartRecruiters '{', '.join(sr['names'])}' ({sr['total']} postings)")
                return True
            weak.append(f"smartrecruiters:{token} names {sr['names']}")
        postings = attempt("lever", lambda: LeverAdapter.postings(client, token))
        if postings:
            blob = " ".join((p.get("descriptionPlain") or "")[:3000] for p in postings[:10])
            if mentions(company.name, blob):
                _set(company, "lever", {"token": token}, "verified",
                     f"Lever board '{token}' ({len(postings)} postings mention {company.name})")
                return True
            weak.append(f"lever:{token} ({len(postings)} postings, company name not found in text)")
        ashby = attempt("ashby", lambda: AshbyAdapter.board(client, token))
        if ashby and ashby.get("jobs"):
            blob = " ".join((j.get("descriptionPlain") or "")[:3000] for j in ashby["jobs"][:10])
            if mentions(company.name, blob):
                _set(company, "ashby", {"token": token}, "verified",
                     f"Ashby board '{token}' ({len(ashby['jobs'])} jobs mention {company.name})")
                return True
            weak.append(f"ashby:{token} ({len(ashby['jobs'])} jobs, company name not found in text)")
    skipped = ("; " + "; ".join(unavailable.values())) if unavailable else ""
    if weak:
        _set(company, None, {}, "needs_review", "Possible boards, not confirmed: " + "; ".join(weak) + skipped)
    else:
        checked = [a for a in ("greenhouse", "smartrecruiters", "lever", "ashby") if a not in unavailable]
        _set(company, None, {}, "none_found",
             f"No {'/'.join(checked)} board under {tried}{skipped}. "
             "Add its careers URL to the input file or an entry to autoapply/ats/portals.yaml.")
    return False


def resolve(client: PoliteClient, company: Company, portals: dict[str, dict], force: bool = False) -> str:
    """Set company.ats_* and return the resulting ats_status."""
    entry = portals.get(company.normalized_name)
    if entry:
        ats = entry.get("ats")
        config = {k: v for k, v in entry.items() if k not in ("ats", "note")}
        if ats in ADAPTERS:
            _set(company, ats, config, "verified", entry.get("note") or "curated in portals.yaml")
        else:
            _set(company, ats or "custom", {"url": entry.get("url")}, "unsupported",
                 f"Custom portal {entry.get('url')}: no adapter yet. {entry.get('note') or ''}".strip())
        return company.ats_status
    if company.career_url:
        found = from_url(company.career_url)
        if found:
            _set(company, found[0], found[1], "verified", f"from career URL in the input file: {company.career_url}")
        else:
            _set(company, "custom", {"url": company.career_url}, "unsupported",
                 f"Career URL {company.career_url} is not a supported ATS yet.")
        return company.ats_status
    checked = company.ats_checked_at
    if checked is not None and checked.tzinfo is None:
        checked = checked.replace(tzinfo=timezone.utc)
    if (not force and company.ats_status in ("verified", "needs_review", "none_found")
            and checked and datetime.now(timezone.utc) - checked < RECHECK_AFTER):
        return company.ats_status
    _probe(client, company)
    return company.ats_status
