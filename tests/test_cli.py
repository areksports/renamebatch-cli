import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from renamebatch.cli import main


class CliTests(unittest.TestCase):
    def test_preview_does_not_rename(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "photo.jpg").write_text("p")
            output = io.StringIO()

            with redirect_stdout(output):
                code = main([str(root), "--prefix", "trip-"])

            self.assertEqual(code, 0)
            self.assertFalse((root / "trip-0001.jpg").exists())
            self.assertIn("photo.jpg -> trip-0001.jpg", output.getvalue())

    def test_apply_renames_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "photo.jpg").write_text("p")

            with redirect_stdout(io.StringIO()):
                code = main([str(root), "--prefix", "trip-", "--apply"])

            self.assertEqual(code, 0)
            self.assertTrue((root / "trip-0001.jpg").exists())

    def test_missing_directory_returns_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing"
            error = io.StringIO()

            with redirect_stderr(error):
                code = main([str(missing), "--prefix", "trip-"])

            self.assertEqual(code, 2)
            self.assertIn("error:", error.getvalue())

    def test_empty_directory_reports_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = io.StringIO()

            with redirect_stdout(output):
                code = main([tmp, "--prefix", "trip-"])

            self.assertEqual(code, 0)
            self.assertIn("No files to rename.", output.getvalue())


if __name__ == "__main__":
    unittest.main()
