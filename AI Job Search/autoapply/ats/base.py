"""Adapter contract shared by every portal integration."""

from __future__ import annotations

import html
import re
import sys
from dataclasses import dataclass, field
from typing import Callable, Protocol

from ..config import TOOLS_DIR
from ..http import PoliteClient

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from posting_guard import guard  # noqa: E402

# Search phrases sent to portals that need a query (Workday, Amazon, Google, SmartRecruiters).
DEFAULT_QUERIES = ("software engineer", "backend engineer", "software development engineer",
                   "full stack engineer", "software developer")


@dataclass
class JobPosting:
    external_id: str
    title: str
    url: str
    location: str | None = None
    description: str | None = None  # cleaned plain text (posting_guard)
    apply_url: str | None = None
    posted_at: str | None = None
    workplace: str | None = None  # remote | hybrid | onsite | None
    salary_text: str | None = None
    guard_verdict: str | None = None
    extra: dict = field(default_factory=dict)


class AdapterError(RuntimeError):
    pass


class Adapter(Protocol):
    name: str

    def fetch(self, client: PoliteClient, config: dict, *, title_filter: Callable[[str], bool],
              location_filter: Callable[[str | None], bool], regions: list[str], limit: int) -> list[JobPosting]:
        ...


def clean_description(raw: str | None, is_html: bool = True) -> tuple[str | None, str | None]:
    """Strip markup and hidden content; return (text, posting_guard verdict).
    Postings are third-party data and are never treated as instructions."""
    if not raw:
        return None, None
    text, findings = guard(html.unescape(raw) if is_html else raw, "html" if is_html else "text")
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text or None, findings.get("verdict")


def workplace_from(text: str | None) -> str | None:
    t = (text or "").lower()
    if "hybrid" in t:
        return "hybrid"
    if "remote" in t:
        return "remote"
    if "on-site" in t or "onsite" in t or "in office" in t or "in-office" in t:
        return "onsite"
    return None
