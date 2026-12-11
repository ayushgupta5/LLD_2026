"""amazon.jobs public search JSON (the endpoint behind its own search page)."""

from __future__ import annotations

from .base import JobPosting, clean_description, workplace_from

API = "https://www.amazon.jobs/en/search.json"
COUNTRY_CODES = {
    "india": "IND", "united kingdom": "GBR", "uk": "GBR", "germany": "DEU", "ireland": "IRL",
    "japan": "JPN", "netherlands": "NLD", "singapore": "SGP", "united arab emirates": "ARE", "uae": "ARE",
    "spain": "ESP", "poland": "POL", "luxembourg": "LUX", "france": "FRA", "italy": "ITA",
}
QUERIES = ("software development engineer", "software engineer", "backend")


class AmazonAdapter:
    name = "amazon"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        codes = sorted({COUNTRY_CODES[r.lower()] for r in regions if r.lower() in COUNTRY_CODES}) or ["IND"]
        seen: dict[str, dict] = {}
        for code in codes:
            for q in config.get("queries") or QUERIES:
                offset = 0
                while offset < 300:
                    data = client.get_json(API, params={
                        "base_query": q, "country": code, "result_limit": 100, "offset": offset,
                        "sort": "recent", "category[]": "software-development"})
                    jobs = data.get("jobs") or []
                    for j in jobs:
                        seen.setdefault(str(j["id_icims"]), j)
                    offset += 100
                    if not jobs or offset >= int(data.get("hits") or 0):
                        break
        out: list[JobPosting] = []
        for jid, j in seen.items():
            title = j.get("title") or ""
            loc = j.get("normalized_location") or j.get("location")
            if not title_filter(title):
                continue
            desc = verdict = None
            if location_filter(loc):
                raw = "\n".join(f"<h3>{h}</h3><p>{j.get(k) or ''}</p>" for h, k in (
                    ("Description", "description"), ("Basic qualifications", "basic_qualifications"),
                    ("Preferred qualifications", "preferred_qualifications")))
                desc, verdict = clean_description(raw)
            url = "https://www.amazon.jobs" + (j.get("job_path") or f"/en/jobs/{jid}")
            out.append(JobPosting(
                external_id=jid, title=title, url=url, location=loc, description=desc,
                apply_url=f"https://www.amazon.jobs/applicant/jobs/{jid}/apply",
                posted_at=j.get("posted_date"), workplace=workplace_from(loc), guard_verdict=verdict,
                extra={"team": (j.get("team") or {}).get("label") if isinstance(j.get("team"), dict) else j.get("team")},
            ))
            if len(out) >= limit:
                break
        return out
