"""Import the company list (Excel or CSV) into the registry.

Every sheet whose header row has a "Company" column is read. A company that
appears on several sheets (e.g. Google in India and abroad) becomes one record
with the union of its target regions. Nothing in the file is dropped: each row
is either imported, merged into an existing company, or reported back.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Company, audit

# Rows that name the same employer differently. Keys and values are normalized names.
ALIASES = {
    "amazon aws": "amazon",
    "amazon web services": "amazon",
    "citadel citadel securities": "citadel",
    "bytedance tiktok": "bytedance",
    "shopee sea": "shopee",
    "eternal zomato blinkit": "eternal",
    "samsung r d bengaluru": "samsung r d",
    "line yahoo": "ly corporation",
    "ly corporation line yahoo": "ly corporation",
}

URL_HEADERS = ("career url", "careers url", "career portal", "careers page", "career page url", "url", "portal")


def normalize_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()
    return ALIASES.get(text, text)


@dataclass
class ImportReport:
    rows_read: int = 0
    created: list[str] = field(default_factory=list)
    merged: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    skipped: list[tuple[str, str]] = field(default_factory=list)  # (row description, reason)


def _rows_from_xlsx(path: Path):
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        header = [str(h).strip().lower() if h is not None else "" for h in rows[0]]
        if "company" not in header:
            continue
        for i, row in enumerate(rows[1:], start=2):
            yield ws.title, i, {header[j]: row[j] for j in range(min(len(header), len(row))) if header[j]}


def _rows_from_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for i, row in enumerate(reader, start=2):
            yield path.stem, i, {str(k).strip().lower(): v for k, v in row.items() if k}


def _split(value) -> list[str]:
    if value is None:
        return []
    return [p.strip() for p in re.split(r"[/,;]", str(value)) if p.strip()]


def import_companies(session: Session, path: Path, actor: str = "cli") -> ImportReport:
    report = ImportReport()
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        rows = _rows_from_xlsx(path)
    elif path.suffix.lower() == ".csv":
        rows = _rows_from_csv(path)
    else:
        raise ValueError(f"unsupported file type: {path.suffix}")

    seen_in_file: dict[str, Company] = {}
    for sheet, line, row in rows:
        report.rows_read += 1
        raw_name = row.get("company")
        if raw_name is None or not str(raw_name).strip():
            if any(v not in (None, "") for v in row.values()):
                report.skipped.append((f"{sheet}!row {line}", "no company name"))
            continue
        name = str(raw_name).strip()
        key = normalize_name(name)
        if not key:
            report.skipped.append((f"{sheet}!row {line}", f"company name {name!r} has no letters or digits"))
            continue

        country = row.get("country")
        regions = _split(country) if country else ["India"]
        cities = _split(row.get("city"))
        career_url = next((str(row[h]).strip() for h in URL_HEADERS if row.get(h)), None)

        company = seen_in_file.get(key) or session.scalar(select(Company).where(Company.normalized_name == key))
        if company is None:
            company = Company(name=name, normalized_name=key, regions=[], cities=[], source_sheets=[])
            session.add(company)
            report.created.append(name)
        elif key in seen_in_file:
            report.merged.append(f"{name} ({sheet})")
        else:
            report.updated.append(name)
        seen_in_file[key] = company

        company.regions = sorted(set(company.regions or []) | set(regions))
        company.cities = sorted(set(company.cities or []) | set(cities))
        company.source_sheets = sorted(set(company.source_sheets or []) | {sheet})
        # India-sheet values win for tier/priority/status; abroad rows fill gaps.
        if sheet.lower() == "companies" or not company.tier:
            company.tier = str(row.get("tier") or company.tier or "") or None
            company.priority = str(row.get("priority") or company.priority or "") or None
            company.sheet_status = str(row.get("status") or company.sheet_status or "") or None
        if row.get("visa & relocation"):
            company.visa_note = str(row["visa & relocation"])
        note = row.get("why it fits you") or row.get("notes")
        if note and not company.notes:
            company.notes = str(note)
        if career_url:
            company.career_url = career_url
    session.flush()
    audit(session, actor, "import_companies", "company", None, file=path.name,
          rows=report.rows_read, created=len(report.created), merged=len(report.merged))
    return report
