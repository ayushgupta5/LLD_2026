"""Jibe (iCIMS) career sites: the JSON at https://{host}/api/jobs that the
site's own search page uses. Config: host, optional job_url template with
{slug}. Postings flagged internal, or not searchable, are skipped. (The
"external" flag is not a visibility flag: public AMD postings carry
external=False, so it is deliberately ignored.)"""

from __future__ import annotations

from .base import DEFAULT_QUERIES, JobPosting, clean_description, workplace_from

PAGE = 100


class JibeAdapter:
    name = "jibe"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        host = config["host"]
        seen: dict[str, dict] = {}
        for region in regions or ["India"]:
            for q in config.get("queries") or DEFAULT_QUERIES:
                page = 1
                while page <= config.get("max_pages", 5):
                    d = client.get_json(f"https://{host}/api/jobs",
                                        params={"keywords": q, "location": region, "page": page, "limit": PAGE})
                    items = d.get("jobs") or []
                    for it in items:
                        data = it.get("data", it)
                        if data.get("internal") is True or data.get("searchable") is False:
                            continue
                        seen.setdefault(str(data.get("req_id") or data.get("slug")), data)
                    if not items or page * PAGE >= int(d.get("totalCount") or 0):
                        break
                    page += 1
        out: list[JobPosting] = []
        template = config.get("job_url") or f"https://{host}/careers-home/jobs/{{slug}}"
        for jid, data in seen.items():
            title = data.get("title") or ""
            if not title_filter(title):
                continue
            loc = data.get("full_location") or data.get("short_location")
            desc = verdict = None
            if location_filter(loc):
                raw = "\n".join(f"<h3>{h}</h3>{data.get(k) or ''}" for h, k in (
                    ("Description", "description"), ("Responsibilities", "responsibilities"),
                    ("Qualifications", "qualifications")))
                desc, verdict = clean_description(raw)
            out.append(JobPosting(
                external_id=jid, title=title, url=template.format(slug=data.get("slug") or jid), location=loc,
                description=desc, apply_url=data.get("apply_url"), posted_at=(data.get("posted_date") or "")[:10] or None,
                workplace=workplace_from(f"{loc} {data.get('location_type') or ''}"), guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
