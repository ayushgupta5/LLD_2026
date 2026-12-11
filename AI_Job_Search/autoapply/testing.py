"""Shared fixtures for the autoapply unit tests (no network, no real data)."""

from __future__ import annotations

import tempfile
from datetime import date
from pathlib import Path

from .candidate import Candidate, Education, Employer
from .config import Settings
from .db import make_sessionmaker


def make_settings(tmp: Path, **overrides) -> Settings:
    values = dict(data_dir=tmp, database_url=f"sqlite:///{tmp / 'test.db'}", resume_path=tmp / "resume.pdf",
                  tracker_csv=tmp / "tracker.csv", min_host_interval=0.0, max_retries=2, http_timeout=5.0)
    values.update(overrides)
    s = Settings(**values)
    s.ensure_dirs()
    return s


def make_factory(settings: Settings):
    return make_sessionmaker(settings.db_url)


def fake_pdf(path: Path, body: bytes = b"original resume bytes") -> Path:
    path.write_bytes(b"%PDF-1.7\n" + body + b"\n%%EOF\n")
    return path


def make_candidate(**overrides) -> Candidate:
    start = date(date.today().year - 6, 1, 1)
    values = dict(
        full_name="Test Person", first_name="Test", last_name="Person", email="test@example.com",
        phone="+00 0000000000", location="Bengaluru, India", citizenship="India", authorized_countries=["India"],
        notice_period_days=30,
        employers=[Employer(company="Acme", title="Software Engineer", start=start)],
        education=[Education(degree="B.Tech", field="CS", institution="Uni", start_year=2012, end_year=2016)],
        skills_primary=["Go", "Java", "Kafka", "Redis", "MySQL", "AWS", "gRPC", "microservices"],
        skills_secondary=["Docker", "Kubernetes", "PostgreSQL"],
        target_titles=["Software Engineer", "Senior Software Engineer", "Backend Engineer"],
        preferred_cities=["Bengaluru", "Bangalore"], acceptable_cities=["Hyderabad", "Pune"],
        remote_ok_countries=["India"], abroad_countries=["Singapore", "Germany", "United Kingdom"],
        years_experience_override=6.0,
    )
    values.update(overrides)
    return Candidate(**values)


def tempdir() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory(prefix="autoapply-test-")
