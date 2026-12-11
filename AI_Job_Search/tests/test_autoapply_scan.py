"""autoapply HTTP politeness, portal resolution and scan runs, against a fake
network (httpx.MockTransport). No real request is made."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import httpx
    import sqlalchemy  # noqa: F401
    import pydantic_settings  # noqa: F401
except ImportError:
    raise unittest.SkipTest("autoapply dependencies not installed (pip install -r requirements-autoapply.txt)")

from autoapply.ats import resolver  # noqa: E402
from autoapply.db import session_scope  # noqa: E402
from autoapply.dedup import canonical_url  # noqa: E402
from autoapply.http import FetchBlocked, FetchError, PoliteClient  # noqa: E402
from autoapply.models import AuditLog, Company, CompanyScan, Job, JobEvaluation, ScanRun  # noqa: E402
from autoapply.scanner import ScanLocked, run_scan, scan_lock  # noqa: E402
from autoapply.testing import make_candidate, make_factory, make_settings, tempdir  # noqa: E402

DESC = "<p>Build services in Go and Kafka.</p><p>4+ years of software development experience.</p>"


def gh_jobs(*jobs):
    return {"jobs": [
        {"id": jid, "title": title, "absolute_url": f"https://boards.greenhouse.io/acme/jobs/{jid}?gh_src=abc",
         "location": {"name": loc}, "content": DESC, "updated_at": "2026-12-01"} for jid, title, loc in jobs]}


class FakeNet:
    """Routes requests by URL; records every request made."""

    def __init__(self):
        self.routes = {}
        self.requests = []

    def add(self, url, status=200, body=None, headers=None):
        self.routes.setdefault(url, []).append((status, body, headers or {}))

    def handler(self, request):
        self.requests.append(str(request.url))
        key = str(request.url).split("?")[0]
        queue = self.routes.get(str(request.url)) or self.routes.get(key)
        if not queue:
            return httpx.Response(404, text="not found")
        status, body, headers = queue[0] if len(queue) == 1 else queue.pop(0)
        if isinstance(body, (dict, list)):
            return httpx.Response(status, json=body, headers=headers)
        return httpx.Response(status, text=body or "", headers=headers)


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempdir()
        self.tmp = Path(self._tmp.name)
        self.settings = make_settings(self.tmp)
        self.factory = make_factory(self.settings)
        self.net = FakeNet()
        self.client = PoliteClient(self.settings, transport=httpx.MockTransport(self.net.handler))
        self.candidate = make_candidate()
        sleeper = mock.patch("autoapply.http.time.sleep")
        sleeper.start()
        self.addCleanup(sleeper.stop)

    def tearDown(self):
        self.client.close()
        self._tmp.cleanup()


class HttpTests(Base):
    def test_robots_disallow_blocks(self):
        self.net.add("https://a.test/robots.txt", body="User-agent: *\nDisallow: /private\n")
        with self.assertRaises(FetchBlocked):
            self.client.request("GET", "https://a.test/private/x")
        self.net.add("https://a.test/ok", body="fine")
        self.assertEqual(self.client.request("GET", "https://a.test/ok").status_code, 200)

    def test_robots_unreachable_blocks_whole_host(self):
        self.net.add("https://b.test/robots.txt", status=503)
        with self.assertRaises(FetchBlocked):
            self.client.request("GET", "https://b.test/jobs")

    def test_robots_404_allows(self):
        self.net.add("https://c.test/jobs", body="ok")
        self.assertEqual(self.client.request("GET", "https://c.test/jobs").status_code, 200)

    def test_retries_then_succeeds(self):
        self.net.add("https://d.test/api", status=503)
        self.net.add("https://d.test/api", status=429, headers={"Retry-After": "2"})
        self.net.add("https://d.test/api", body={"ok": True})
        self.assertEqual(self.client.get_json("https://d.test/api"), {"ok": True})

    def test_retries_exhausted(self):
        self.net.add("https://e.test/api", status=503)
        with self.assertRaises(FetchError):
            self.client.get_json("https://e.test/api")
        api_calls = [u for u in self.net.requests if u.endswith("/api")]
        self.assertEqual(len(api_calls), self.settings.max_retries + 1)

    def test_user_agent_carries_no_personal_data(self):
        ua = self.client.client.headers["User-Agent"]
        self.assertNotIn("@", ua)
        self.assertNotIn(self.candidate.full_name, ua)


class ResolverTests(Base):
    def test_from_url(self):
        self.assertEqual(resolver.from_url("https://boards.greenhouse.io/acme"), ("greenhouse", {"token": "acme"}))
        self.assertEqual(resolver.from_url("https://jobs.lever.co/acme/123")[0], "lever")
        self.assertEqual(resolver.from_url("https://acme.wd3.myworkdayjobs.com/en-US/External"),
                         ("workday", {"host": "acme.wd3.myworkdayjobs.com", "tenant": "acme", "site": "External"}))
        self.assertIsNone(resolver.from_url("https://careers.acme.com"))

    def test_probe_verifies_only_matching_board_name(self):
        self.net.add("https://boards-api.greenhouse.io/v1/boards/acme", body={"name": "Acme Corp"})
        c = Company(name="Acme", normalized_name="acme")
        self.assertEqual(resolver.resolve(self.client, c, {}), "verified")
        self.assertEqual(c.ats_config, {"token": "acme"})

    def test_board_with_other_name_needs_review(self):
        self.net.add("https://boards-api.greenhouse.io/v1/boards/zeta", body={"name": "Zeta Global"})
        c = Company(name="Zeta", normalized_name="zeta")
        # "zeta" is contained in "zetaglobal", so this one IS verified; a truly different name is not:
        self.net.add("https://boards-api.greenhouse.io/v1/boards/orbit", body={"name": "Planet Labs"})
        o = Company(name="Orbit", normalized_name="orbit")
        self.assertEqual(resolver.resolve(self.client, c, {}), "verified")
        self.assertEqual(resolver.resolve(self.client, o, {}), "needs_review")
        self.assertIn("Planet Labs", o.ats_note)

    def test_names_match_is_exact_apart_from_suffixes(self):
        self.assertTrue(resolver.names_match("Zeta", "Zeta Global"))
        self.assertTrue(resolver.names_match("Acme", "Acme Corp, Inc."))
        self.assertTrue(resolver.names_match("Booking.com", "Booking.com"))
        self.assertTrue(resolver.names_match("Rubrik", "Rubrik Job Board"))
        self.assertTrue(resolver.names_match("Graviton Research Capital", "Graviton Research Capital LLP"))
        self.assertFalse(resolver.names_match("Wise", "Wise Worksite Field Sales "))
        self.assertFalse(resolver.names_match("Grab", "Grabango"))
        self.assertFalse(resolver.names_match("Uber", None))

    def test_mentions_is_whole_word(self):
        self.assertTrue(resolver.mentions("CRED", "At CRED, we build for the creditworthy"))
        self.assertFalse(resolver.mentions("CRED", "Grow our credit card business"))

    def test_nothing_found_says_what_was_tried(self):
        c = Company(name="Nowhere Labs", normalized_name="nowhere labs")
        self.assertEqual(resolver.resolve(self.client, c, {}), "none_found")
        self.assertIn("portals.yaml", c.ats_note)

    def test_blocked_api_does_not_stop_other_apis_or_count_as_a_board(self):
        self.net.add("https://api.smartrecruiters.com/robots.txt", body="User-agent: *\nDisallow: /v1/companies\n")
        self.net.add("https://api.ashbyhq.com/posting-api/job-board/acme",
                     body={"jobs": [{"title": "Engineer", "descriptionPlain": "Join Acme to build things"}]})
        c = Company(name="Acme", normalized_name="acme")
        self.assertEqual(resolver.resolve(self.client, c, {}), "verified")
        self.assertEqual(c.ats_type, "ashby")
        n = Company(name="Nowhere Labs", normalized_name="nowhere labs")
        self.assertEqual(resolver.resolve(self.client, n, {}), "none_found")
        self.assertIn("smartrecruiters not checked", n.ats_note)

    def test_curated_entry_keeps_url_for_feed_adapters(self):
        c = Company(name="Grab", normalized_name="grab")
        portals = {"grab": {"ats": "jobfeed", "url": "https://careers.grab.test/feed.xml", "note": "official"}}
        self.assertEqual(resolver.resolve(self.client, c, portals), "verified")
        self.assertEqual(c.ats_config, {"url": "https://careers.grab.test/feed.xml"})

    def test_workday_tenants_share_one_throttle(self):
        with mock.patch("autoapply.http.time.monotonic", return_value=100.0):
            self.client._throttle("a.wd5.myworkdayjobs.com")
            self.client._throttle("b.wd1.myworkdayjobs.com")
        self.assertNotIn("a.wd5.myworkdayjobs.com", self.client._last)
        self.assertEqual(self.client._last["myworkdayjobs.com"], 103.0)  # second tenant waits 3 s

    def test_slow_down_spaces_requests(self):
        self.client.slow_down("x.test", 6)
        self.assertEqual(self.client._interval["x.test"], 6.0)
        self.client.slow_down("x.test", 2)  # never faster than a previous setting
        self.assertEqual(self.client._interval["x.test"], 6.0)

    def test_curated_custom_portal_is_unsupported_not_skipped(self):
        c = Company(name="Meta", normalized_name="meta")
        portals = {"meta": {"ats": "custom", "url": "https://www.metacareers.com/jobs", "note": "JS only"}}
        self.assertEqual(resolver.resolve(self.client, c, portals), "unsupported")
        self.assertIn("metacareers", c.ats_note)


class ScanTests(Base):
    def _companies(self):
        with session_scope(self.factory) as s:
            s.add(Company(name="Acme", normalized_name="acme", regions=["India"]))
            s.add(Company(name="Nowhere Labs", normalized_name="nowhere labs", regions=["India"]))

    def _board(self, *jobs):
        self.net.routes.pop("https://boards-api.greenhouse.io/v1/boards/acme/jobs", None)
        self.net.add("https://boards-api.greenhouse.io/v1/boards/acme", body={"name": "Acme"})
        self.net.add("https://boards-api.greenhouse.io/v1/boards/acme/jobs", body=gh_jobs(*jobs))

    def _scan(self, **kw):
        return run_scan(self.settings, self.factory, self.candidate, client=self.client, workers=1, **kw)

    def test_every_company_gets_a_status_and_reason(self):
        self._companies()
        self._board((1, "Senior Software Engineer", "Bengaluru, India"), (2, "Account Executive", "Bengaluru"))
        run_id = self._scan()
        with session_scope(self.factory) as s:
            scans = {cs.company.name: cs for cs in s.query(CompanyScan).filter_by(run_id=run_id)}
            self.assertEqual(set(scans), {"Acme", "Nowhere Labs"})
            self.assertEqual(scans["Acme"].status, "ok")
            self.assertEqual(scans["Nowhere Labs"].status, "no_portal")
            self.assertTrue(scans["Nowhere Labs"].reason)
            jobs = s.query(Job).all()
            self.assertEqual([j.title for j in jobs], ["Senior Software Engineer"])  # sales role filtered out
            self.assertEqual(jobs[0].canonical_url, "https://boards.greenhouse.io/acme/jobs/1")
            ev = s.query(JobEvaluation).one()
            self.assertEqual(ev.classification, "HIGH MATCH")
            self.assertEqual(s.get(ScanRun, run_id).status, "completed")

    def test_rescan_is_idempotent_and_closes_vanished_jobs(self):
        self._companies()
        self._board((1, "Software Engineer", "Bengaluru"), (2, "Backend Engineer", "Bengaluru"))
        self._scan()
        self._board((1, "Software Engineer", "Bengaluru"))
        run2 = self._scan()
        with session_scope(self.factory) as s:
            self.assertEqual(s.query(Job).count(), 2)
            self.assertEqual(s.query(JobEvaluation).count(), 2)  # unchanged content is not re-scored
            closed = s.query(Job).filter_by(status="closed").one()
            self.assertEqual(closed.external_id, "2")
            acme = s.query(CompanyScan).filter_by(run_id=run2).join(Company).filter(Company.name == "Acme").one()
            self.assertEqual((acme.jobs_seen, acme.jobs_new, acme.jobs_closed), (1, 0, 1))

    def test_rescore_counts_only_new_evaluations(self):
        from autoapply import matching
        from autoapply.scanner import rescore_open_jobs
        self._companies()
        self._board((1, "Software Engineer", "Bengaluru"))
        self._scan()
        with session_scope(self.factory) as s:
            self.assertEqual(rescore_open_jobs(s, self.candidate), 0)
        with mock.patch.object(matching, "RULES_VERSION", "rules-test"):
            with session_scope(self.factory) as s:
                self.assertEqual(rescore_open_jobs(s, self.candidate), 1)

    def test_tracker_roles_are_flagged(self):
        (self.tmp / "tracker.csv").write_text(
            "date,company,role,location,fit_score,status,cv_file,cover_letter_file,notes\n"
            "2026-12-01,Acme,Software Engineer,Bengaluru,80,applied,,,\n", encoding="utf-8")
        self._companies()
        self._board((1, "Software Engineer", "Bengaluru"))
        self._scan()
        with session_scope(self.factory) as s:
            self.assertTrue(s.query(Job).one().in_tracker)

    def test_resume_continues_an_interrupted_run(self):
        self._companies()
        self._board((1, "Software Engineer", "Bengaluru"))
        with session_scope(self.factory) as s:
            run = ScanRun(trigger="manual", status="interrupted")
            s.add(run)
            s.flush()
            acme = s.query(Company).filter_by(name="Acme").one()
            other = s.query(Company).filter_by(name="Nowhere Labs").one()
            s.add(CompanyScan(run_id=run.id, company_id=acme.id, status="ok", reason="done before the crash"))
            s.add(CompanyScan(run_id=run.id, company_id=other.id, status="pending"))
            run_id = run.id
        self.assertEqual(self._scan(resume=True), run_id)
        with session_scope(self.factory) as s:
            scans = {cs.company.name: cs for cs in s.query(CompanyScan).filter_by(run_id=run_id)}
            self.assertEqual(scans["Acme"].reason, "done before the crash")  # not fetched again
            self.assertEqual(scans["Nowhere Labs"].status, "no_portal")
            self.assertEqual(s.query(Job).count(), 0)

    def test_adapter_failure_is_recorded_not_raised(self):
        self._companies()
        self.net.add("https://boards-api.greenhouse.io/v1/boards/acme", body={"name": "Acme"})
        self.net.add("https://boards-api.greenhouse.io/v1/boards/acme/jobs", status=503)
        run_id = self._scan(only=["acme"])
        with session_scope(self.factory) as s:
            cs = s.query(CompanyScan).filter_by(run_id=run_id).one()
            self.assertEqual(cs.status, "failed")
            self.assertIn("503", cs.reason)
            self.assertTrue(s.query(AuditLog).filter_by(action="scan_completed").count())

    def test_lock_prevents_concurrent_scans(self):
        lock = self.tmp / "scan.lock"
        with scan_lock(lock):
            with self.assertRaises(ScanLocked):
                with scan_lock(lock):
                    pass
        self.assertFalse(lock.exists())

    def test_stale_lock_is_replaced(self):
        lock = self.tmp / "scan.lock"
        lock.write_text("999999")
        with scan_lock(lock):
            self.assertTrue(lock.exists())

    def test_canonical_url_strips_tracking(self):
        self.assertEqual(canonical_url("HTTPS://Boards.Greenhouse.io/acme/jobs/1/?gh_src=x&utm_source=li#apply"),
                         "https://boards.greenhouse.io/acme/jobs/1")
        self.assertEqual(canonical_url("https://x.test/job?id=5&ref=feed"), "https://x.test/job?id=5")


if __name__ == "__main__":
    unittest.main()
