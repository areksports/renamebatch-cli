import sqlite3
import tempfile
import unittest
from pathlib import Path

from renamebatch.core import PlanError, apply_plan, build_plan


class BuildPlanTests(unittest.TestCase):
    def test_numbers_files_and_preserves_extensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "b.jpg").write_text("b")
            (root / "a.txt").write_text("a")

            plan = build_plan(root, "trip-", start=3, width=2)

            self.assertEqual(
                [item.target.name for item in plan.items],
                ["trip-03.txt", "trip-04.jpg"],
            )

    def test_hidden_files_are_skipped_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".secret").write_text("s")
            (root / "photo.jpg").write_text("p")

            plan = build_plan(root, "trip-")

            self.assertEqual(len(plan), 1)
            self.assertEqual(plan.items[0].source.name, "photo.jpg")

    def test_existing_target_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "photo.jpg").write_text("p")
            (root / "trip-0001.jpg").write_text("existing")

            with self.assertRaises(PlanError):
                build_plan(root, "trip-")

    def test_prefix_with_path_separator_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(PlanError):
                build_plan(Path(tmp), "bad/prefix-")

    def test_apply_renames_and_records_journal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "photo.jpg").write_text("p")
            journal = root / "renames.sqlite"
            plan = build_plan(root, "trip-")

            applied = apply_plan(plan, journal)

            self.assertEqual(len(applied), 1)
            self.assertTrue((root / "trip-0001.jpg").exists())
            with sqlite3.connect(journal) as connection:
                count = connection.execute("SELECT COUNT(*) FROM renames").fetchone()[0]
            self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
