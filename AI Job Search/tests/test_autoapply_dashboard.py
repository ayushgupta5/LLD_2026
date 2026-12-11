"""autoapply daily dashboard: what it shows, link safety, and that posting
text can never become HTML or script on the page."""
import json
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import sqlalchemy  # noqa: F401
    import pydantic_settings  # noqa: F401
except ImportError:
    raise unittest.SkipTest("autoapply dependencies not installed (pip install -r requirements-autoapply.txt)")

from autoapply import dashboard  # noqa: E402
from autoapply.db import session_scope  # noqa: E402
from autoapply.models import Company, CompanyScan, Job, JobEvaluation, ScanRun  # noqa: E402
from autoapply.testing import make_factory, make_settings, tempdir  # noqa: E402

NOW = datetime(2026, 12, 11, 6, 0, tzinfo=timezone.utc)
EVIL = 'Senior Engineer </script><img src=x onerror="alert(1)"> & <b>bold</b>'


def embedded(html: str) -> dict:
    return json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', html, re.S).group(1))


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempdir()
        self.settings = make_settings(Path(self._tmp.name))
        self.factory = make_factory(self.settings)
        with session_scope(self.factory) as s:
            acme = Company(name="Acme", normalized_name="acme", ats_type="greenhouse", ats_status="verified",
                           ats_config={"token": "acme"})
            manual = Company(name="Manual Co", normalized_name="manual co", ats_type="custom", ats_status="unsupported",
                             ats_config={"url": "https://careers.manual.test/jobs"}, tier="Tier 1")
            wd = Company(name="Busy Workday", normalized_name="busy workday", ats_type="workday", ats_status="verified",
                         ats_config={"host": "busy.wd5.myworkdayjobs.com", "tenant": "busy", "site": "ext"})
            s.add_all([acme, manual, wd])
            s.flush()
            full = ScanRun(trigger="manual", status="completed", started_at=NOW - timedelta(hours=3),
                           finished_at=NOW - timedelta(hours=2))
            s.add(full)
            s.flush()
            s.add_all([CompanyScan(run_id=full.id, company_id=acme.id, status="ok"),
                       CompanyScan(run_id=full.id, company_id=manual.id, status="unsupported", reason="no API"),
                       CompanyScan(run_id=full.id, company_id=wd.id, status="failed", reason="HTTP 429")])
            partial = ScanRun(trigger="manual", status="completed", started_at=NOW - timedelta(minutes=5))
            s.add(partial)
            s.flush()
            s.add(CompanyScan(run_id=partial.id, company_id=acme.id, status="ok"))

            def job(ext, title, loc, cls, url, first_seen, score=80):
                j = Job(company_id=acme.id, source="greenhouse", external_id=ext, canonical_url=url, dedup_key=ext,
                        title=title, location=loc, content_hash=ext, first_seen=first_seen, last_seen=NOW,
                        guard_verdict="posting_guard: clean")
                s.add(j)
                s.flush()
                s.add(JobEvaluation(job_id=j.id, content_hash=ext, evaluator="rules", rules_version="t", score=score,
                                    classification=cls, reasons=["title fits (28/30)", EVIL]))
            job("1", EVIL, "Bengaluru, India", "HIGH MATCH", "https://jobs.acme.test/1", NOW - timedelta(hours=1))
            job("2", "Backend Engineer", "Pune, India", "POTENTIAL MATCH", "https://jobs.acme.test/2", NOW - timedelta(days=5), 60)
            job("3", "Software Engineer", "London, United Kingdom", "NEEDS HUMAN REVIEW", "javascript:alert(1)", NOW)
            job("4", "Sales Manager", "Bengaluru", "NOT ELIGIBLE", "https://jobs.acme.test/4", NOW, 10)

    def tearDown(self):
        self._tmp.cleanup()

    def build(self) -> tuple[str, dict]:
        with session_scope(self.factory) as s:
            data = dashboard.collect(s, now=NOW)
        return dashboard.render(data), data

    def test_shows_matches_only_with_safe_links(self):
        _, data = self.build()
        self.assertEqual(sorted(j["title"] for j in data["jobs"]), ["Backend Engineer", EVIL])
        # NOT ELIGIBLE left out; a javascript: link is dropped with its job
        self.assertNotIn("Sales Manager", [j["title"] for j in data["jobs"]])

    def test_posting_text_cannot_break_out_of_the_data_block(self):
        html, _ = self.build()
        block = re.search(r'id="data">(.*?)</script>', html, re.S).group(1)
        self.assertNotIn("<", block)
        self.assertNotIn(">", block)
        self.assertEqual(html.count("</script>"), 2)  # the data block and the app script, nothing injected
        self.assertIn(EVIL, [j["title"] for j in embedded(html)["jobs"]])  # text survives intact as data
        self.assertNotIn(".innerHTML", html)
        self.assertIn("default-src 'none'", html)

    def test_regions_and_new_badge(self):
        _, data = self.build()
        by_title = {j["title"]: j for j in data["jobs"]}
        self.assertEqual(by_title[EVIL]["region"], "bengaluru")
        self.assertEqual(by_title["Backend Engineer"]["region"], "india")
        self.assertTrue(by_title[EVIL]["new"])
        self.assertFalse(by_title["Backend Engineer"]["new"])
        self.assertEqual(dashboard.region_of("London, United Kingdom"), "abroad")
        self.assertEqual(dashboard.region_of(""), "unknown")

    def test_header_uses_last_full_scan_not_a_partial_rerun(self):
        _, data = self.build()
        self.assertEqual(data["scan"]["companies"], 3)
        self.assertEqual(data["latest"]["companies"], 1)

    def test_manual_list_has_links_and_reasons(self):
        _, data = self.build()
        manual = {m["company"]: m for m in data["manual"]}
        self.assertEqual(set(manual), {"Manual Co", "Busy Workday"})
        self.assertEqual(manual["Manual Co"]["url"], "https://careers.manual.test/jobs")
        self.assertEqual(manual["Busy Workday"]["url"], "https://busy.wd5.myworkdayjobs.com/ext")
        self.assertEqual(manual["Busy Workday"]["label"], "Site refused (will retry)")
        self.assertEqual(data["manual"][0]["company"], "Manual Co")  # check-manually rows first

    def test_short_date_and_reason_cleanup(self):
        self.assertEqual(dashboard.short_date("2026-12-03T07:37:44-05:00"), "2026-12-03")
        self.assertEqual(dashboard.short_date("Fri, 11 Dec 2026"), "Fri, 11 Dec 2026")
        self.assertEqual(dashboard.CUSTOM_PREFIX.sub("", "Custom portal https://a.test/: no adapter yet. Site answers 403."),
                         "Site answers 403.")

    def test_safe_url(self):
        self.assertEqual(dashboard.safe_url(" https://a.test/x "), "https://a.test/x")
        for bad in ("javascript:alert(1)", "data:text/html,x", "file:///etc/passwd", "https://", "", None):
            self.assertEqual(dashboard.safe_url(bad), "", bad)

    def test_write_is_atomic_and_offline(self):
        with session_scope(self.factory) as s:
            path = dashboard.write(s, Path(self._tmp.name) / "dash")
        html = path.read_text(encoding="utf-8")
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertFalse(path.with_suffix(".tmp").exists())
        self.assertNotRegex(html, r'(src|href)="https?://')  # loads nothing from the network


if __name__ == "__main__":
    unittest.main()
