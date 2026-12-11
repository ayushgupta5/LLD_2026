"""Duplicate prevention: canonical URLs, dedup keys and tracker cross-checks.

Three layers stop a job being stored or applied to twice:
  1. canonical_url is UNIQUE in the jobs table;
  2. (company, source, external_id) is UNIQUE;
  3. dedup_key (tools/job_key.make_key: company + title) is checked against
     existing jobs and against job_search_tracker.csv, so a role already
     applied to by hand is flagged before the agent prepares it again.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .config import TOOLS_DIR

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from job_key import make_key  # noqa: E402
from rank_state import norm, tracker_pairs  # noqa: E402

# Query parameters that only track where a click came from.
_TRACKING = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
             "gh_src", "source", "src", "ref", "referrer", "lever-source", "lever-origin", "gclid", "fbclid"}


def canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=False) if k.lower() not in _TRACKING]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower() or "https", parts.netloc.lower(), path, urlencode(sorted(query)), ""))


def dedup_key(company: str, title: str, url: str = "") -> str:
    return make_key(company, title, url)


def content_hash(*parts) -> str:
    blob = json.dumps([p if p is not None else "" for p in parts], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class TrackerIndex:
    """company+role pairs from the hand-run tracker CSV (read-only)."""

    def __init__(self, path: Path):
        self.pairs = tracker_pairs(path)

    def contains(self, company: str, title: str) -> bool:
        return (norm(company), norm(title)) in self.pairs
