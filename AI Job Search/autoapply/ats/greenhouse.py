"""Greenhouse public Job Board API (no key needed for reading published jobs).
https://developers.greenhouse.io/job-board.html"""

from __future__ import annotations

from ..http import PoliteClient
from .base import JobPosting, clean_description, workplace_from

API = "https://boards-api.greenhouse.io/v1/boards/{token}"


class GreenhouseAdapter:
    name = "greenhouse"

    @staticmethod
    def board_name(client: PoliteClient, token: str) -> str | None:
        r = client.request("GET", API.format(token=token))
        if r.status_code != 200:
            return None
        return (r.json() or {}).get("name")

    def fetch(self, client, config, *, title_filter, location_filter, regions, limit):
        token = config["token"]
        data = client.get_json(API.format(token=token) + "/jobs?content=true")
        out: list[JobPosting] = []
        for j in data.get("jobs", []):
            title = j.get("title") or ""
            loc = (j.get("location") or {}).get("name")
            if not title_filter(title):
                continue
            desc, verdict = clean_description(j.get("content")) if location_filter(loc) else (None, None)
            out.append(JobPosting(
                external_id=str(j["id"]), title=title, url=j.get("absolute_url") or "",
                location=loc, description=desc, apply_url=j.get("absolute_url"),
                posted_at=j.get("first_published") or j.get("updated_at"),
                workplace=workplace_from(loc), guard_verdict=verdict,
            ))
            if len(out) >= limit:
                break
        return out
