"""Workday candidate-experience (CXS) endpoints, the JSON API behind every
*.myworkdayjobs.com career site. Config: host, tenant, site."""

from __future__ import annotations

from .base import DEFAULT_QUERIES, JobPosting, clean_description, workplace_from

PAGE = 20  # Workday rejects larger pages


class WorkdayAdapter:
    name = "workday"

    @staticmethod
    def base(config: dict) -> str:
        return f"https://{config['host']}/wday/cxs/{config['tenant']}/{config['site']}"

    @classmethod
    def probe(cls, client, config: dict):
        r = client.request("POST", cls.base(config) + "/jobs",
                           json={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": "software engineer"})
        if r.status_code != 200:
            return None
        return (r.json() or {}).get("total")

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        base = self.base(config)
        seen: dict[str, dict] = {}
        queries = config.get("queries") or DEFAULT_QUERIES
        for q in queries:
            offset = 0
            while offset < config.get("max_per_query", 200):
                data = client.post_json(base + "/jobs", {"appliedFacets": {}, "limit": PAGE, "offset": offset,
                                                         "searchText": q})
                items = data.get("jobPostings") or []
                for p in items:
                    if p.get("externalPath"):
                        seen.setdefault(p["externalPath"], p)
                offset += PAGE
                if not items or offset >= int(data.get("total") or 0):
                    break
        out: list[JobPosting] = []
        for path, p in seen.items():
            title = p.get("title") or ""
            loc = p.get("locationsText")
            if not title_filter(title):
                continue
            ext_id = (p.get("bulletFields") or [path.rsplit("_", 1)[-1]])[0]
            public = f"https://{config['host']}/{config['site']}{path}"
            desc = verdict = None
            posted = p.get("postedOn")
            if location_filter(loc) or (loc or "").lower().endswith("locations"):
                d = client.get_json(base + path).get("jobPostingInfo") or {}
                locs = [d.get("location")] + list(d.get("additionalLocations") or [])
                loc = " / ".join(dict.fromkeys(x for x in locs if x)) or loc
                desc, verdict = clean_description(d.get("jobDescription"))
                ext_id = d.get("jobReqId") or ext_id
                public = d.get("externalUrl") or public
                posted = d.get("startDate") or posted
            out.append(JobPosting(
                external_id=str(ext_id), title=title, url=public, location=loc, description=desc,
                apply_url=public.rstrip("/") + "/apply", posted_at=posted, workplace=workplace_from(loc),
                guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
