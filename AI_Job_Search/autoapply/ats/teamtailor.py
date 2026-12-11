"""Teamtailor career sites: the public RSS feed at https://{host}/jobs.rss.
Each item's content:encoded body carries "Location: ..." in its header
block, which is the only place the feed states a location. Config: host."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from .base import AdapterError, JobPosting, clean_description, workplace_from

ENCODED = "{http://purl.org/rss/1.0/modules/content/}encoded"
LOCATION = re.compile(r"Locations?:\s*</strong>\s*([^<]+)", re.I)


def _date(value: str | None) -> str | None:
    try:
        return parsedate_to_datetime(value).date().isoformat() if value else None
    except (TypeError, ValueError):
        return None


class TeamtailorAdapter:
    name = "teamtailor"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        text = client.request("GET", f"https://{config['host']}/jobs.rss").text
        if text.lstrip()[:15].lower().startswith(("<!doctype", "<html")):
            raise AdapterError("jobs.rss returned an HTML page, not a feed")
        try:
            root = ET.fromstring(text)
        except ET.ParseError as e:
            raise AdapterError(f"jobs.rss is not valid XML: {e}") from e
        out: list[JobPosting] = []
        for item in root.findall("./channel/item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            if not title or not link or not title_filter(title):
                continue
            body = item.findtext(ENCODED) or item.findtext("description") or ""
            m = LOCATION.search(body)
            loc = m.group(1).strip() if m else None
            desc = verdict = None
            if location_filter(loc):
                desc, verdict = clean_description(body)
            out.append(JobPosting(
                external_id=link.rstrip("/").rsplit("/", 1)[-1], title=title, url=link, location=loc,
                description=desc, apply_url=link, posted_at=_date(item.findtext("pubDate")),
                workplace=workplace_from(loc or ""), guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
