"""Lever public Postings API. https://github.com/lever/postings-api"""

from __future__ import annotations

from datetime import datetime, timezone

from .base import JobPosting, clean_description, workplace_from

API = {"global": "https://api.lever.co/v0/postings/{token}", "eu": "https://api.eu.lever.co/v0/postings/{token}"}


def _iso(ms) -> str | None:
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        return None


class LeverAdapter:
    name = "lever"

    @staticmethod
    def postings(client, token: str, region: str = "global"):
        r = client.request("GET", API[region].format(token=token) + "?mode=json")
        if r.status_code != 200:
            return None
        data = r.json()
        return data if isinstance(data, list) else None

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        data = self.postings(client, config["token"], config.get("region", "global")) or []
        out: list[JobPosting] = []
        for j in data:
            title = j.get("text") or ""
            cats = j.get("categories") or {}
            locs = [cats.get("location")] + list(cats.get("allLocations") or [])
            loc = " / ".join(dict.fromkeys(x for x in locs if x)) or None
            if not title_filter(title):
                continue
            desc = verdict = None
            if location_filter(loc):
                parts = [j.get("description") or ""]
                for block in j.get("lists") or []:
                    parts.append(f"<h3>{block.get('text', '')}</h3><ul>{block.get('content', '')}</ul>")
                parts.append(j.get("additional") or "")
                desc, verdict = clean_description("\n".join(parts))
            salary = j.get("salaryRange") or {}
            out.append(JobPosting(
                external_id=str(j["id"]), title=title, url=j.get("hostedUrl") or "", location=loc,
                description=desc, apply_url=j.get("applyUrl"), posted_at=_iso(j.get("createdAt")),
                workplace=(j.get("workplaceType") or workplace_from(loc)),
                salary_text=(f"{salary.get('currency', '')} {salary.get('min')}-{salary.get('max')} {salary.get('interval', '')}".strip()
                             if salary.get("min") else None),
                guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
