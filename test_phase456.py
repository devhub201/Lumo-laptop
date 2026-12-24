"""Phase 4, 5, 6 tests. Chalao: python -m unittest -v"""
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import coding
from brain import Brain
from daily import briefing
from guard import Guard
from store import Store


class Later(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name).resolve()
        self.store = Store(base / "Lumo")
        self.store.home = base
        self.brain = Brain(self.store)

    def tearDown(self):
        self.dir.cleanup()

    def test_edit_needs_exactly_one_match(self):
        self.store.write_file("a.py", "x = 1\ny = 1\n")
        with self.assertRaises(ValueError):
            coding.edit_file(self.store, "a.py", "= 1", "= 2")
        coding.edit_file(self.store, "a.py", "x = 1", "x = 2")
        self.assertEqual(self.store.read_file("a.py"), "x = 2\ny = 1\n")

    def test_existing_test_file_is_protected(self):
        self.store.write_file("test_a.py", "assert False")
        for name, args in (("trash_file", {}), ("write_file", {"content": "pass"}),
                           ("edit_file", {"old": "False", "new": "True"})):
            with self.assertRaises(ValueError):
                self.brain.run_tool(name, {"name": "test_a.py", **args})
        self.assertEqual(self.store.read_file("test_a.py"), "assert False")

    def test_run_tests_reports_truth(self):
        self.brain.confirm = lambda q: True
        for code, word in ((0, "PASS"), (1, "FAIL")):
            command = f'"{sys.executable}" -c "raise SystemExit({code})"'
            self.assertTrue(self.brain.run_tool("run_tests", {"folder": ".", "command": command}).startswith(word))

    def test_reminder_is_told_once_and_in_briefing(self):
        r = self.brain.reminders
        past = (datetime.now() - timedelta(minutes=5)).isoformat()
        r.add("video upload", past)
        self.assertEqual(len(r.pop_due()), 1)
        self.assertEqual(r.pop_due(), [])
        self.assertIn("video upload", briefing(self.store, r, [{"name": "n", "up": False}]))

    def test_guard_fixes_and_reports(self):
        up, ran = [False], []

        def run(cmd):
            ran.append(cmd)
            up[0] = True
            return "ok"

        cfg = {"servers": [{"name": "node", "host": "h", "port": 1, "fix_command": "fix"}]}
        guard = Guard(self.store, lambda: cfg, check=lambda h, p: up[0], run=run)
        guard.once()
        self.assertEqual(ran, [])  # ek miss pe kuch nahi
        guard.once()
        self.assertEqual(ran, ["fix"])
        self.assertIn("ab online", guard.take_alerts()[-1])

    def test_guard_gives_up_after_three(self):
        ran = []
        cfg = {"servers": [{"name": "node", "host": "h", "port": 1, "fix_command": "fix"}]}
        guard = Guard(self.store, lambda: cfg, check=lambda h, p: False, run=lambda c: ran.append(c) or "x")
        for _ in range(10):
            guard.once()
        self.assertEqual(len(ran), 3)
        self.assertFalse(guard.status()[0]["up"])


if __name__ == "__main__":
    unittest.main()
