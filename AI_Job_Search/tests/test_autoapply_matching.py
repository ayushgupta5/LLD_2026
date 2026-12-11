"""autoapply deterministic matching: score, classification and hard blockers."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import pydantic  # noqa: F401
    import sqlalchemy  # noqa: F401
    import pydantic_settings  # noqa: F401
except ImportError:
    raise unittest.SkipTest("autoapply dependencies not installed (pip install -r requirements-autoapply.txt)")

from autoapply import matching as m  # noqa: E402
from autoapply.testing import make_candidate  # noqa: E402

GOOD_DESC = ("We build payments infrastructure in Go and Java on AWS with Kafka, Redis and MySQL. "
             "Minimum qualifications: 4+ years of professional software development experience. "
             "Experience with microservices and gRPC.")


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.c = make_candidate()

    def ev(self, title, desc=GOOD_DESC, loc="Bengaluru, India", workplace=None):
        return m.evaluate(title, desc, loc, workplace, self.c)

    def test_strong_backend_role_in_bengaluru_is_high(self):
        e = self.ev("Senior Software Engineer, Backend")
        self.assertEqual(e.classification, m.HIGH)
        self.assertGreaterEqual(e.score, 70)
        self.assertEqual(e.experience_min_years, 4)

    def test_score_is_bounded(self):
        for title in ("Software Engineer", "Backend Engineer", "Staff Engineer", "Intern"):
            e = self.ev(title)
            self.assertTrue(0 <= e.score <= 100)

    def test_experience_far_above_is_not_eligible(self):
        e = self.ev("Senior Software Engineer", GOOD_DESC.replace("4+ years", "10+ years"))
        self.assertEqual(e.classification, m.NOT_ELIGIBLE)
        self.assertTrue(any("10+ years" in r for r in e.reasons))

    def test_experience_slightly_above_needs_review(self):
        e = self.ev("Senior Software Engineer", GOOD_DESC.replace("4+ years", "7+ years"))
        self.assertEqual(e.classification, m.REVIEW)

    def test_range_uses_lower_bound(self):
        self.assertEqual(m.experience_required("3-5 years of experience in backend"), 3)
        self.assertEqual(m.experience_required("at least 6 years of industry experience"), 6)
        self.assertIsNone(m.experience_required("Great team, 5 days a week in office"))

    def test_excluded_titles(self):
        for title in ("Software Engineering Intern", "Engineering Manager, Payments", "Principal Engineer",
                      "Senior iOS Engineer", "QA Engineer", "Solutions Engineer", "ASIC Verification Engineer"):
            self.assertEqual(self.ev(title).classification, m.NOT_ELIGIBLE, title)

    def test_test_and_business_system_roles(self):
        for title in ("Senior Software Development Engineer in Test", "Software Engineer - UI Test"):
            self.assertEqual(self.ev(title).classification, m.NOT_ELIGIBLE, title)
        for title in ("Senior Software Engineer (NetSuite Developer)", "Senior Software Engineer Salesforce",
                      "Database Reliability Engineer", "Application Engineer"):
            self.assertEqual(self.ev(title).classification, m.REVIEW, title)
        # Building test infrastructure is platform engineering, not QA: only the word "test" itself excludes.
        self.assertEqual(self.ev("Senior Software Engineer, Testing Infrastructure Platform").classification,
                         m.HIGH)

    def test_infrastructure_and_bi_titles_need_review(self):
        for title in ("Business Intelligence Engineer (2-4 Years)", "Server Administratior Engineer 2",
                      "Network Delivery Engineer 1", "Site Operations Engineer", "Applications Developer II - Engineer"):
            self.assertEqual(self.ev(title).classification, m.REVIEW, title)
        self.assertEqual(self.ev("Oracle Cloud EPM TRCS Engineer").classification, m.REVIEW)
        self.assertEqual(self.ev("Software Engineer, Backend (5-7 years)").classification, m.HIGH)

    def test_hardware_driver_and_validation_roles(self):
        for title in ("Senior Linux Display Driver Development Engineer", "Senior AI/ML - NPU Validation Engineer",
                      "Senior Performance Analysis Engineer (CPU Architecture)", "AI Power & Performance Engineer",
                      "System Testing and Automation Engineer", "Senior Quality Engineer"):
            self.assertEqual(self.ev(title).classification, m.NOT_ELIGIBLE, title)
        self.assertEqual(self.ev("Software Engineer, Payments Validation Service").classification, m.NOT_ELIGIBLE)
        # ^ conservative trade-off: "validation" in a title is read as hardware validation

    def test_presales_support_and_training_titles(self):
        for title in ("Senior Applied Value Engineer -CMT - NAM", "Senior Value Engineer", "Technical Services Engineer",
                      "Senior Consulting Engineer", "Senior Technical Courseware Developer", "Demo Engineering Developer"):
            self.assertEqual(self.ev(title).classification, m.NOT_ELIGIBLE, title)

    def test_frontend_ops_and_deployment_titles_go_to_review(self):
        for title in ("Sr. Frontend Engineer - Process Modeling Team", "Software Engineer III - React Developer",
                      "Senior Front End Software Engineer", "Senior Deployment Engineer", "Senior Workato Engineer",
                      "Cloud Operations Engineer", "Production Engineer - Database Operations",
                      "Senior IT Automation Engineer", "Senior Engineer - Enterprise Architecture"):
            self.assertEqual(self.ev(title).classification, m.REVIEW, title)
        # full-stack roles that mention a front end stay backend-relevant
        for title in ("Senior Fullstack Engineer (Java Heavy + Front End)", "Software Engineer III - Java Full Stack",
                      "Senior Software Engineer - Backend"):
            self.assertEqual(self.ev(title).classification, m.HIGH, title)

    def test_non_engineering_title(self):
        self.assertEqual(self.ev("Product Designer").classification, m.NOT_ELIGIBLE)

    def test_staff_level_needs_review(self):
        self.assertEqual(self.ev("Staff Software Engineer").classification, m.REVIEW)

    def test_location_outside_allowed_countries(self):
        e = self.ev("Software Engineer", loc="San Francisco, CA")
        self.assertEqual(e.classification, m.NOT_ELIGIBLE)

    def test_allowed_abroad_country_still_matches(self):
        e = self.ev("Software Engineer", loc="Singapore")
        self.assertIn(e.classification, (m.HIGH, m.POTENTIAL))
        self.assertTrue(any("sponsorship" in r for r in e.reasons))

    def test_remote_restricted_to_us(self):
        e = self.ev("Backend Engineer", loc="Remote - US")
        self.assertEqual(e.classification, m.NOT_ELIGIBLE)

    def test_remote_tied_to_us_city_is_not_eligible(self):
        e = self.ev("Senior Backend Software Engineer",
                    loc="San Francisco - United States / Remote - Remote")
        self.assertEqual(e.classification, m.NOT_ELIGIBLE)
        self.assertEqual(self.ev("Senior Backend Engineer", loc="Remote - Americas").classification, m.NOT_ELIGIBLE)

    def test_indonesia_is_not_read_as_india(self):
        self.assertEqual(self.ev("Backend Engineer", loc="Jakarta, Indonesia").classification, m.NOT_ELIGIBLE)

    def test_remote_with_no_country_needs_review(self):
        self.assertEqual(self.ev("Backend Engineer", loc="Remote").classification, m.REVIEW)

    def test_multi_location_including_bengaluru_matches(self):
        e = self.ev("Senior Software Engineer", loc="Sydney - Australia / Bengaluru - India")
        self.assertEqual(e.classification, m.HIGH)

    def test_adjacent_discipline_needs_review(self):
        for title in ("Data Engineer, Analytics", "Senior Site Reliability Engineer", "Forward Deployed Engineer"):
            self.assertEqual(self.ev(title).classification, m.REVIEW, title)

    def test_junior_title_is_capped(self):
        e = self.ev("Software Development Engineer I")
        self.assertEqual(e.classification, m.POTENTIAL)
        self.assertEqual(self.ev("Software Dev Engineer I, Amazon University Talent").classification, m.NOT_ELIGIBLE)
        self.assertEqual(self.ev("Software Development Engineer II").classification, m.HIGH)

    def test_missing_description_needs_review(self):
        e = self.ev("Software Engineer", desc=None)
        self.assertEqual(e.classification, m.REVIEW)

    def test_missing_location_needs_review(self):
        e = self.ev("Software Engineer", loc=None)
        self.assertEqual(e.classification, m.REVIEW)

    def test_years_are_computed_from_dates_when_not_overridden(self):
        c = make_candidate(years_experience_override=None)
        self.assertTrue(5.5 < c.years_experience < 7.1)

    def test_title_filter(self):
        keep = m.make_title_filter()
        self.assertTrue(keep("Software Development Engineer II"))
        self.assertTrue(keep("Backend Developer"))
        self.assertFalse(keep("Account Executive"))
        self.assertFalse(keep("Software Sales Lead"))


if __name__ == "__main__":
    unittest.main()
