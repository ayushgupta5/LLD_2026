"""The verified candidate profile used for matching and form answers.

Lives in autoapply_data/candidate.yaml (git-ignored). Every value there must
come from the candidate's own confirmed profile; the agent never invents one.
A form question with no verified answer becomes an "uncertain" item for the
human, never a guess.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class Employer(BaseModel):
    company: str
    title: str
    start: date
    end: date | None = None
    location: str | None = None


class Education(BaseModel):
    degree: str
    field: str
    institution: str
    start_year: int
    end_year: int
    grade: str | None = None


class Candidate(BaseModel):
    full_name: str
    first_name: str
    last_name: str
    email: str
    phone: str
    location: str
    linkedin: str | None = None
    github: str | None = None
    portfolio: str | None = None

    citizenship: str
    authorized_countries: list[str] = Field(default_factory=list)
    needs_sponsorship_elsewhere: bool = True
    notice_period_days: int

    employers: list[Employer]
    education: list[Education]
    years_experience_override: float | None = None

    skills_primary: list[str]
    skills_secondary: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)

    target_titles: list[str]
    preferred_cities: list[str]
    acceptable_cities: list[str] = Field(default_factory=list)
    remote_ok_countries: list[str] = Field(default_factory=list)
    abroad_countries: list[str] = Field(default_factory=list)

    # Free-form answers the candidate has explicitly approved for reuse.
    approved_answers: dict[str, str] = Field(default_factory=dict)

    @property
    def years_experience(self) -> float:
        """Professional experience from the earliest employment start date,
        unless the candidate set an explicit override. Never rounded up."""
        if self.years_experience_override is not None:
            return self.years_experience_override
        start = min(e.start for e in self.employers)
        days = (date.today() - start).days
        return round(days / 365.25, 1)

    @property
    def current_employer(self) -> Employer | None:
        current = [e for e in self.employers if e.end is None]
        return current[0] if current else None


def load_candidate(path: Path) -> Candidate:
    if not path.is_file():
        raise FileNotFoundError(
            f"{path} not found. Create it from autoapply/candidate.example.yaml with your verified details."
        )
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Candidate.model_validate(data)
