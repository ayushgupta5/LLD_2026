"""Oracle Recruiting Cloud (Candidate Experience) public REST API.

Config: host (e.g. abcd.fa.ocs.oraclecloud.com), site (site number, e.g. CX_1),
optional job_url (public page template with {id}, when the company fronts
Oracle with its own careers site)."""

from __future__ import annotations

from urllib.parse import quote

from .base import DEFAULT_QUERIES, JobPosting, clean_description, workplace_from

PAGE = 25
LIST = ("https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true"
        "&expand=requisitionList.secondaryLocations"
        "&finder=findReqs;siteNumber={site},keyword={kw},limit={limit},offset={offset},sortBy=POSTING_DATES_DESC")
DETAIL = ("https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?expand=all&onlyData=true"
          "&finder=ById;Id=%22{id}%22,siteNumber={site}")


class OracleHcmAdapter:
    name = "oracle_hcm"

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        host, site = config["host"], config["site"]
        seen: dict[str, dict] = {}
        for q in config.get("queries") or DEFAULT_QUERIES:
            offset = 0
            while offset < config.get("max_per_query", 300):
                data = client.get_json(LIST.format(host=host, site=site, kw=quote(q), limit=PAGE, offset=offset))
                block = (data.get("items") or [{}])[0]
                reqs = block.get("requisitionList") or []
                for r in reqs:
                    seen.setdefault(str(r["Id"]), r)
                offset += PAGE
                if not reqs or offset >= int(block.get("TotalJobsCount") or 0):
                    break
        out: list[JobPosting] = []
        for jid, r in seen.items():
            title = r.get("Title") or ""
            if not title_filter(title):
                continue
            locs = [r.get("PrimaryLocation")] + [s.get("Name") for s in r.get("secondaryLocations") or []]
            loc = " / ".join(dict.fromkeys(x for x in locs if x)) or None
            desc = verdict = None
            if location_filter(loc):
                d = (client.get_json(DETAIL.format(host=host, site=site, id=jid)).get("items") or [{}])[0]
                raw = "\n".join(d.get(k) or "" for k in ("ExternalDescriptionStr", "ExternalResponsibilitiesStr",
                                                          "ExternalQualificationsStr"))
                desc, verdict = clean_description(raw)
            apply_url = f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{jid}"
            url = config["job_url"].format(id=jid) if config.get("job_url") else apply_url
            out.append(JobPosting(
                external_id=jid, title=title, url=url, location=loc, description=desc, apply_url=apply_url,
                posted_at=r.get("PostedDate"), workplace=(r.get("WorkplaceType") or "").lower() or workplace_from(loc),
                guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
