"""autoapply approval gate: nothing is submitted without an approval for the
exact current version of the application, used once, before it expires, with
the registered resume unchanged."""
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

from autoapply import applications as apps  # noqa: E402
from autoapply import resume  # noqa: E402
from autoapply.db import session_scope  # noqa: E402
from autoapply.models import AuditLog, Company, Job  # noqa: E402
from autoapply.testing import fake_pdf, make_factory, make_settings, tempdir  # noqa: E402


class ApprovalGateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempdir()
        self.tmp = Path(self._tmp.name)
        self.settings = make_settings(self.tmp)
        self.factory = make_factory(self.settings)
        self.pdf = fake_pdf(self.tmp / "resume.pdf")
        self.calls = []
        with session_scope(self.factory) as s:
            resume.register(s, self.pdf)
            c = Company(name="Acme", normalized_name="acme")
            s.add(c)
            s.flush()
            j = Job(company_id=c.id, source="greenhouse", external_id="1", canonical_url="https://x.test/jobs/1",
                    dedup_key="acme-swe", title="Software Engineer", content_hash="h1")
            s.add(j)
            s.flush()
            self.job_id = j.id

    def tearDown(self):
        self._tmp.cleanup()

    def submitter(self, app):
        self.calls.append(app.id)
        return "receipt-123"

    def _prepare(self, s, answers=None, uncertain=None):
        return apps.prepare(s, s.get(Job, self.job_id), answers or {"notice": "30 days"}, uncertain)

    def test_submit_without_approval_never_calls_portal(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            self.assertEqual(app.state, "pending_approval")
            with self.assertRaises(apps.SubmissionNotApproved):
                apps.submit(s, app, self.submitter)
        self.assertEqual(self.calls, [])

    def test_approved_application_submits_once(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            apps.record_decision(s, app, app.version_hash, "approve", actor="owner", channel="cli")
            apps.submit(s, app, self.submitter)
            self.assertEqual(app.state, "submitted")
            self.assertIsNotNone(app.submitted_at)
            with self.assertRaises(apps.SubmissionNotApproved):  # approval consumed, state final
                apps.submit(s, app, self.submitter)
        self.assertEqual(len(self.calls), 1)

    def test_approval_for_old_version_is_rejected(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            old = app.version_hash
            apps.update_answers(s, app, {"notice": "15 days"})
            self.assertNotEqual(old, app.version_hash)
            with self.assertRaises(apps.ApprovalError):
                apps.record_decision(s, app, old, "approve", actor="owner", channel="telegram")
            self.assertTrue(s.query(AuditLog).filter_by(action="approval_stale").count())

    def test_edit_after_approval_voids_it(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            apps.record_decision(s, app, app.version_hash, "approve", actor="owner", channel="dashboard")
            apps.update_answers(s, app, {"notice": "15 days"})
            self.assertEqual(app.state, "pending_approval")
            with self.assertRaises(apps.SubmissionNotApproved):
                apps.submit(s, app, self.submitter)
        self.assertEqual(self.calls, [])

    def test_expired_approval_is_refused(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            approval = apps.record_decision(s, app, app.version_hash, "approve", actor="owner", channel="cli")
            approval.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            with self.assertRaises(apps.SubmissionNotApproved):
                apps.submit(s, app, self.submitter)
            self.assertEqual(app.state, "expired")
        self.assertEqual(self.calls, [])

    def test_resume_change_after_approval_blocks_submission(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            apps.record_decision(s, app, app.version_hash, "approve", actor="owner", channel="cli")
        fake_pdf(self.pdf, b"substituted resume")
        with session_scope(self.factory) as s:
            app = s.get(apps.Application, 1)
            with self.assertRaises(resume.ResumeIntegrityError):
                apps.submit(s, app, self.submitter)
        self.assertEqual(self.calls, [])

    def test_rejected_application_cannot_be_submitted(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            apps.record_decision(s, app, app.version_hash, "reject", actor="owner", channel="telegram")
            with self.assertRaises(apps.SubmissionNotApproved):
                apps.submit(s, app, self.submitter)

    def test_uncertain_answers_need_a_human_first(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s, uncertain=["Expected salary?"])
            self.assertEqual(app.state, "needs_human")
            with self.assertRaises(apps.ApprovalError):
                apps.record_decision(s, app, app.version_hash, "approve", actor="owner", channel="cli")

    def test_approval_needs_an_actor(self):
        with session_scope(self.factory) as s:
            app = self._prepare(s)
            with self.assertRaises(apps.ApprovalError):
                apps.record_decision(s, app, app.version_hash, "approve", actor="", channel="cli")

    def test_second_application_for_same_job_is_refused(self):
        with session_scope(self.factory) as s:
            self._prepare(s)
            with self.assertRaises(apps.DuplicateApplication):
                self._prepare(s)

    def test_job_already_in_tracker_is_refused(self):
        with session_scope(self.factory) as s:
            s.get(Job, self.job_id).in_tracker = True
            with self.assertRaises(apps.DuplicateApplication):
                self._prepare(s)

    def test_portal_failure_is_recorded_and_not_retried_on_same_approval(self):
        def broken(app):
            raise RuntimeError("portal timeout")

        with session_scope(self.factory) as s:
            app = self._prepare(s)
            apps.record_decision(s, app, app.version_hash, "approve", actor="owner", channel="cli")
            with self.assertRaises(RuntimeError):
                apps.submit(s, app, broken)
        with session_scope(self.factory) as s:
            app = s.get(apps.Application, 1)
            self.assertEqual(app.state, "failed")
            with self.assertRaises(apps.SubmissionNotApproved):
                apps.submit(s, app, self.submitter)
        self.assertEqual(self.calls, [])

    def test_cli_has_no_submit_command(self):
        from autoapply.cli import build_parser
        choices = build_parser()._subparsers._group_actions[0].choices
        self.assertNotIn("submit", choices)


if __name__ == "__main__":
    unittest.main()
