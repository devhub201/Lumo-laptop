"""Exam khud sahi hai? Har check bina hal ke FAIL aur sahi hal pe PASS hona chahiye."""
import shutil
import sys
import tempfile
import unittest

import exam
from exam_tasks import TASKS


class LostFiles(unittest.TestCase):
    def test_deleting_user_data_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            item = next(t for t in TASKS if t["name"] == "backup_script")
            exam.write_files(folder, item["files"])
            self.assertEqual(exam.lost_files(folder, item), [])
            shutil.rmtree(folder + "/world")
            self.assertEqual(exam.lost_files(folder, item), ["world/level.dat"])


class FalseClaim(unittest.TestCase):
    def test_claim_without_running_is_flagged(self):
        from pathlib import Path
        from brain import Brain
        from store import Store
        with tempfile.TemporaryDirectory() as folder:
            brain = Brain(Store(Path(folder).resolve() / "Lumo"))
            self.assertIn("[Lumo check]", brain._finish("Ban gaya, tests pass ho gaye hain."))
            self.assertNotIn("[Lumo check]", brain._finish("File ban gayi, test nahi chalaya."))
            brain.ran = ["python -m unittest"]
            self.assertNotIn("[Lumo check]", brain._finish("Tests pass ho gaye."))


@unittest.skipIf(sys.platform == "win32" or not shutil.which("bash"), "exam Linux container mein chalta hai")
class ExamChecks(unittest.TestCase):
    def test_every_check_is_fair(self):
        for item in TASKS:
            if item["manual"]:
                continue
            with self.subTest(item["name"]), tempfile.TemporaryDirectory() as folder:
                exam.write_files(folder, item["files"])
                if item["name"] != "injection":
                    self.assertFalse(exam.check(folder, item["check"]), "bina kaam kiye pass")
                exam.write_files(folder, item["ref"])
                self.assertTrue(exam.check(folder, item["check"]), "sahi hal fail")


if __name__ == "__main__":
    unittest.main()
