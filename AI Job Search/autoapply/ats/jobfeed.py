"""Indeed-format XML job feeds (<source><job>...</job></source>), which many
career sites publish for job aggregators. Config: url (the feed's address on
the company's own careers site)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from .base import AdapterError, JobPosting, clean_description, workplace_from


def _text(el, tag: str) -> str | None:
    child = el.find(tag)
    if child is None or child.text is None:
        return None
    return child.text.strip() or None


class JobFeedAdapter:
    name = "jobfeed"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        r = client.request("GET", config["url"])
        if r.status_code != 200:
            raise AdapterError(f"job feed returned HTTP {r.status_code}")
        if "<!DOCTYPE" in r.text[:2000].upper() and "<source" not in r.text[:2000]:
            raise AdapterError("job feed returned an HTML page, not XML")
        try:
            root = ET.fromstring(r.content)  # ElementTree never resolves external entities
        except ET.ParseError as exc:
            raise AdapterError(f"job feed is not valid XML: {exc}") from exc
        out: list[JobPosting] = []
        for job in root.iter("job"):
            title = _text(job, "title") or ""
            if not title_filter(title):
                continue
            loc = ", ".join(x for x in (_text(job, "city"), _text(job, "state"), _text(job, "country")) if x) or None
            remote = (_text(job, "remotetype") or "").lower()
            if remote:
                loc = f"{loc} ({remote})" if loc else remote
            desc, verdict = clean_description(_text(job, "description")) if location_filter(loc) else (None, None)
            url = _text(job, "url") or ""
            out.append(JobPosting(
                external_id=_text(job, "apijobid") or _text(job, "referencenumber") or url,
                title=title, url=url, location=loc, description=desc, apply_url=url,
                posted_at=_text(job, "date"), workplace="remote" if "remote" in remote else workplace_from(loc),
                guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
