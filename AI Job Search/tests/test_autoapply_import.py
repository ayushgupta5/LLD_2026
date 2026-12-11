"""autoapply company importer: every row is imported, merged or reported."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import openpyxl
    import sqlalchemy  # noqa: F401
    import pydantic_settings  # noqa: F401
except ImportError:
    raise unittest.SkipTest("autoapply dependencies not installed (pip install -r requirements-autoapply.txt)")

from autoapply.companies import import_companies, normalize_name  # noqa: E402
from autoapply.db import session_scope  # noqa: E402
from autoapply.models import Company  # noqa: E402
from autoapply.testing import make_factory, make_settings, tempdir  # noqa: E402


class ImporterTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempdir()
        self.tmp = Path(self._tmp.name)
        self.factory = make_factory(make_settings(self.tmp))

    def tearDown(self):
        self._tmp.cleanup()

    def _workbook(self) -> Path:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Companies"
        ws.append(["Company", "Tier", "Priority", "Status", "Notes"])
        ws.append(["Google", "Tier 1", "High", "Not applied", "infra"])
        ws.append(["Amazon / AWS", "Tier 1", "High", "Applied", None])
        ws.append([None, None, None, None, None])
        ws.append([None, "Tier 2", None, None, "orphan row"])
        ws2 = wb.create_sheet("Abroad companies")
        ws2.append(["Company", "Tier", "Country", "City", "Visa & relocation"])
        ws2.append(["Google", "Tier 1", "Singapore", "Singapore", "EP sponsored"])
        ws2.append(["Amazon", "Tier 1", "Germany", "Berlin", "Blue Card"])
        ws2.append(["Stripe", "Tier 1", "Ireland", "Dublin", None])
        ws3 = wb.create_sheet("Tier guide")
        ws3.append(["Tier", "Meaning"])
        ws3.append(["Tier 1", "big tech"])
        path = self.tmp / "companies.xlsx"
        wb.save(path)
        return path

    def test_import_merges_sheets_and_aliases(self):
        with session_scope(self.factory) as s:
            rep = import_companies(s, self._workbook())
        self.assertEqual(sorted(rep.created), ["Amazon / AWS", "Google", "Stripe"])
        self.assertEqual(len(rep.merged), 2)
        self.assertEqual(rep.skipped, [("Companies!row 5", "no company name")])
        with session_scope(self.factory) as s:
            google = s.query(Company).filter_by(normalized_name="google").one()
            self.assertEqual(google.regions, ["India", "Singapore"])
            self.assertEqual(google.priority, "High")
            self.assertEqual(google.visa_note, "EP sponsored")
            amazon = s.query(Company).filter_by(normalized_name="amazon").one()
            self.assertEqual(amazon.regions, ["Germany", "India"])
            self.assertEqual(s.query(Company).count(), 3)

    def test_reimport_is_idempotent(self):
        path = self._workbook()
        with session_scope(self.factory) as s:
            import_companies(s, path)
        with session_scope(self.factory) as s:
            rep = import_companies(s, path)
            self.assertEqual(rep.created, [])
            self.assertEqual(s.query(Company).count(), 3)

    def test_csv_with_career_url(self):
        p = self.tmp / "c.csv"
        p.write_text("Company,Career URL\nAcme Corp,https://boards.greenhouse.io/acme\n", encoding="utf-8")
        with session_scope(self.factory) as s:
            import_companies(s, p)
            c = s.query(Company).one()
            self.assertEqual(c.career_url, "https://boards.greenhouse.io/acme")
            self.assertEqual(c.regions, ["India"])

    def test_normalize_name(self):
        self.assertEqual(normalize_name("  Amazon / AWS "), "amazon")
        self.assertEqual(normalize_name("Zeta (Better World)"), "zeta better world")
        self.assertEqual(normalize_name("Société Générale"), "societe generale")


if __name__ == "__main__":
    unittest.main()
