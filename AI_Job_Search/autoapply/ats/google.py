"""Google Careers (server-rendered result and detail pages)."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .base import JobPosting, clean_description, workplace_from

RESULTS = "https://www.google.com/about/careers/applications/jobs/results/"
_JOB = re.compile(r"jobs/results/(\d{6,})-([a-z0-9-]+)")


class GoogleAdapter:
    name = "google"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        locations = [r for r in regions] or ["India"]
        ids: dict[str, str] = {}
        for loc in locations:
            for q in config.get("queries") or ("software engineer", "backend"):
                for page in range(1, config.get("pages", 3) + 1):
                    r = client.request("GET", RESULTS, params=[("location", loc), ("q", q),
                                                               ("target_level", "MID"), ("target_level", "ADVANCED"),
                                                               ("page", str(page))])
                    if r.status_code != 200:
                        break
                    found = _JOB.findall(r.text)
                    new = 0
                    for jid, slug in found:
                        if jid not in ids:
                            ids[jid] = slug
                            new += 1
                    if new == 0:
                        break
        out: list[JobPosting] = []
        for jid, slug in ids.items():
            guess_title = slug.replace("-", " ")
            if not title_filter(guess_title):
                continue
            url = f"{RESULTS}{jid}-{slug}"
            r = client.request("GET", url)
            if r.status_code != 200:
                continue
            soup = BeautifulSoup(r.text, "html.parser")
            title = (soup.title.string if soup.title and soup.title.string else guess_title).split(" — ")[0].strip()
            body_text, verdict = clean_description(r.text)
            m = re.search(r"place\s+(.+?)\s+bar_chart", body_text or "")
            loc = m.group(1).strip() if m else None
            if not title_filter(title):
                continue
            desc = None
            if body_text:
                start = body_text.find("Minimum qualifications")
                end = body_text.find("Information collected and processed")
                desc = body_text[start:end if end > start else None].strip() if start >= 0 else None
            out.append(JobPosting(
                external_id=jid, title=title, url=url, location=loc,
                description=desc if location_filter(loc) else None, apply_url=url,
                workplace=workplace_from(loc), guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
