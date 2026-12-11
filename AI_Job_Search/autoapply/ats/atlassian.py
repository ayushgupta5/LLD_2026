"""Atlassian careers listing feed (the JSON behind atlassian.com/company/careers/all-jobs)."""

from __future__ import annotations

from .base import JobPosting, clean_description, workplace_from

API = "https://www.atlassian.com/endpoint/careers/listings"


class AtlassianAdapter:
    name = "atlassian"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        data = client.get_json(API)
        out: list[JobPosting] = []
        for j in data if isinstance(data, list) else []:
            title = j.get("title") or ""
            locs = j.get("locations") or []
            loc = " / ".join(locs) if isinstance(locs, list) else str(locs)
            if not title_filter(title):
                continue
            desc = verdict = None
            if location_filter(loc):
                raw = "\n".join(f"<h3>{k}</h3>{j.get(k) or ''}" for k in ("overview", "responsibilities", "qualifications"))
                desc, verdict = clean_description(raw)
            apply_url = j.get("applyUrl") or ""
            out.append(JobPosting(
                external_id=str(j.get("id")), title=title,
                url=apply_url.replace("?mode=apply", "") or f"https://www.atlassian.com/company/careers/details/{j.get('id')}",
                location=loc, description=desc, apply_url=apply_url or None,
                posted_at=((j.get("portalJobPost") or {}).get("updatedDate") or "")[:10] or None,
                workplace=workplace_from(loc), guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
