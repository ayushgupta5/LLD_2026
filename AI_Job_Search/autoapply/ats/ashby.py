"""Ashby public job board API.
https://developers.ashbyhq.com/docs/public-job-posting-api"""

from __future__ import annotations

from .base import JobPosting, clean_description, workplace_from

API = "https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true"


class AshbyAdapter:
    name = "ashby"

    @staticmethod
    def board(client, token: str):
        r = client.request("GET", API.format(token=token))
        if r.status_code != 200:
            return None
        data = r.json()
        return data if isinstance(data, dict) and "jobs" in data else None

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        data = self.board(client, config["token"]) or {"jobs": []}
        out: list[JobPosting] = []
        for j in data.get("jobs", []):
            if j.get("isListed") is False:
                continue
            title = j.get("title") or ""
            locs = [j.get("location")] + [s.get("location") for s in j.get("secondaryLocations") or []]
            loc = " / ".join(dict.fromkeys(x for x in locs if x)) or None
            if not title_filter(title):
                continue
            desc, verdict = (clean_description(j.get("descriptionHtml")) if location_filter(loc) else (None, None))
            comp = (j.get("compensation") or {}).get("compensationTierSummary")
            workplace = (j.get("workplaceType") or "").lower() or ("remote" if j.get("isRemote") else workplace_from(loc))
            out.append(JobPosting(
                external_id=str(j.get("id") or j.get("jobUrl")), title=title, url=j.get("jobUrl") or "",
                location=loc, description=desc, apply_url=j.get("applyUrl") or j.get("jobUrl"),
                posted_at=(j.get("publishedAt") or "")[:10] or None, workplace=workplace,
                salary_text=comp, guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
