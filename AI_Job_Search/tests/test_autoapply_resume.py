"""autoapply resume guard: the original PDF is hashed, never modified, and any
change to it blocks use until it is deliberately re-registered."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
try:
    import sqlalchemy  # noqa: F401
    import pydantic_settings  # noqa: F401
except ImportError:  # CI installs only openpyxl; autoapply has its own requirements file
    raise unittest.SkipTest("autoapply dependencies not installed (pip install -r requirements-autoapply.txt)")

from autoapply import resume  # noqa: E402
from autoapply.db import session_scope  # noqa: E402
from autoapply.testing import fake_pdf, make_factory, make_settings, tempdir  # noqa: E402


class ResumeGuardTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempdir()
        self.tmp = Path(self._tmp.name)
        self.settings = make_settings(self.tmp)
        self.factory = make_factory(self.settings)
        self.pdf = fake_pdf(self.tmp / "resume.pdf")

    def tearDown(self):
        self._tmp.cleanup()

    def test_register_hashes_without_touching_the_file(self):
        before = self.pdf.read_bytes()
        mtime = self.pdf.stat().st_mtime_ns
        with session_scope(self.factory) as s:
            rec = resume.register(s, self.pdf)
            self.assertEqual(rec.sha256, resume.sha256_of(self.pdf))
            self.assertEqual(rec.size_bytes, len(before))
        self.assertEqual(self.pdf.read_bytes(), before)
        self.assertEqual(self.pdf.stat().st_mtime_ns, mtime)

    def test_verify_passes_for_unchanged_file(self):
        with session_scope(self.factory) as s:
            resume.register(s, self.pdf)
        with session_scope(self.factory) as s:
            self.assertEqual(resume.verify(s).sha256, resume.sha256_of(self.pdf))

    def test_changed_file_is_refused(self):
        with session_scope(self.factory) as s:
            resume.register(s, self.pdf)
        fake_pdf(self.pdf, b"silently edited resume")
        with session_scope(self.factory) as s:
            with self.assertRaises(resume.ResumeIntegrityError) as ctx:
                resume.verify(s)
            self.assertIn("changed since it was registered", str(ctx.exception))

    def test_missing_file_is_refused(self):
        with session_scope(self.factory) as s:
            resume.register(s, self.pdf)
        self.pdf.unlink()
        with session_scope(self.factory) as s:
            with self.assertRaises(resume.ResumeIntegrityError):
                resume.verify(s)

    def test_non_pdf_is_refused(self):
        docx = self.tmp / "resume.docx"
        docx.write_bytes(b"PK\x03\x04 not a pdf")
        with session_scope(self.factory) as s:
            with self.assertRaises(resume.ResumeIntegrityError):
                resume.register(s, docx)

    def test_unregistered_verify_fails(self):
        with session_scope(self.factory) as s:
            with self.assertRaises(resume.ResumeIntegrityError):
                resume.verify(s)

    def test_reregistering_keeps_history(self):
        with session_scope(self.factory) as s:
            first = resume.register(s, self.pdf).sha256
        fake_pdf(self.pdf, b"new version chosen by the candidate")
        with session_scope(self.factory) as s:
            second = resume.register(s, self.pdf)
            self.assertNotEqual(first, second.sha256)
            from autoapply.models import ResumeRecord
            rows = s.query(ResumeRecord).all()
            self.assertEqual(len(rows), 2)
            self.assertEqual([r.active for r in rows], [False, True])

    def test_module_never_opens_the_resume_for_writing(self):
        """Static check on the code (not the docstrings): every open() is
        binary read-only and no file-mutating method is called."""
        import ast
        tree = ast.parse(Path(resume.__file__).read_text())
        mutators = {"write_bytes", "write_text", "unlink", "rename", "replace", "touch", "chmod", "rmdir"}
        opens = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                self.assertNotIn(node.func.attr, mutators)
                if node.func.attr == "open":
                    opens += 1
                    self.assertEqual([a.value for a in node.args], ["rb"])
        self.assertGreater(opens, 0)


if __name__ == "__main__":
    unittest.main()
