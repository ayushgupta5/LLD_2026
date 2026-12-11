"""SmartRecruiters public Posting API.
https://developers.smartrecruiters.com/docs/posting-api"""

from __future__ import annotations

from .base import DEFAULT_QUERIES, JobPosting, clean_description

API = "https://api.smartrecruiters.com/v1/companies/{cid}/postings"


class SmartRecruitersAdapter:
    name = "smartrecruiters"

    @staticmethod
    def probe(client, cid: str):
        r = client.request("GET", API.format(cid=cid) + "?limit=5")
        if r.status_code != 200:
            return None
        data = r.json()
        if not data.get("totalFound"):
            return None
        names = {((p.get("company") or {}).get("name") or "") for p in data.get("content", [])}
        return {"total": data["totalFound"], "names": sorted(n for n in names if n)}

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        cid = config["token"]
        seen: dict[str, dict] = {}
        for q in DEFAULT_QUERIES:
            offset = 0
            while offset < 400:
                data = client.get_json(API.format(cid=cid), params={"q": q, "limit": 100, "offset": offset})
                items = data.get("content", [])
                for p in items:
                    seen.setdefault(str(p["id"]), p)
                offset += 100
                if offset >= int(data.get("totalFound") or 0) or not items:
                    break
        out: list[JobPosting] = []
        for pid, p in seen.items():
            title = p.get("name") or ""
            l = p.get("location") or {}
            loc = ", ".join(x for x in (l.get("city"), l.get("region"), l.get("country")) if x) or None
            if l.get("remote"):
                loc = f"{loc} (remote)" if loc else "Remote"
            if not title_filter(title):
                continue
            desc = verdict = None
            apply_url = None
            if location_filter(loc):
                d = client.get_json(API.format(cid=cid) + f"/{pid}")
                sections = ((d.get("jobAd") or {}).get("sections") or {})
                raw = "\n".join(f"<h3>{s.get('title', '')}</h3>{s.get('text', '')}" for s in sections.values()
                                if isinstance(s, dict))
                desc, verdict = clean_description(raw)
                apply_url = d.get("applyUrl")
            out.append(JobPosting(
                external_id=pid, title=title, url=f"https://jobs.smartrecruiters.com/{cid}/{pid}", location=loc,
                description=desc, apply_url=apply_url or f"https://jobs.smartrecruiters.com/{cid}/{pid}",
                posted_at=(p.get("releasedDate") or "")[:10] or None,
                workplace="remote" if l.get("remote") else None, guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
