"""PhonePe careers: the JSON behind phonepe.com/careers/job-openings/.

The feed also carries unpublished, internal and private requisitions; only
status == "PUBLIC" postings are ever read. Applications go to SmartRecruiters
job pages, whose description is fetched when robots.txt allows it."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from ..http import FetchBlocked, FetchError
from .base import JobPosting, clean_description, workplace_from

API = "https://www.phonepe.com/apollo/job-postings/latest.json"


def _date(raw) -> str | None:
    m = re.search(r"(\d{10,13})", str(raw or ""))
    if not m:
        return None
    return datetime.fromtimestamp(int(m.group(1)[:10]), tz=timezone.utc).date().isoformat()


class PhonePeAdapter:
    name = "phonepe"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        data = client.get_json(config.get("url") or API)
        out: list[JobPosting] = []
        for j in data.get("results") or []:
            if j.get("status") != "PUBLIC" or not j.get("applyUrl"):
                continue
            title = j.get("title") or ""
            loc = j.get("location")
            if not title_filter(title):
                continue
            url = j["applyUrl"]
            desc = verdict = None
            if location_filter(loc):
                try:
                    r = client.request("GET", url)
                    if r.status_code == 200:
                        desc, verdict = clean_description(r.text)
                except (FetchBlocked, FetchError):
                    pass  # no description: the evaluator marks it for human review
            out.append(JobPosting(
                external_id=url.rstrip("/").rsplit("/", 1)[-1].split("-", 1)[0], title=title, url=url,
                location=loc, description=desc, apply_url=url, posted_at=_date(j.get("updatedAt")),
                workplace=workplace_from(loc), guard_verdict=verdict, extra={"department": j.get("department")},
            ))
            if len(out) >= limit:
                break
        return out
