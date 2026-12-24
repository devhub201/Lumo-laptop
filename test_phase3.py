"""Phase 3 tests. Chalao: python -m unittest -v"""
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import system
from brain import Brain
from store import Store
from test_lumo import call


class Phase3(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name).resolve()
        self.store = Store(base / "Lumo")
        self.store.home = base
        self.brain = Brain(self.store)
        self.asked = []

    def tearDown(self):
        self.dir.cleanup()

    def answer(self, yes):
        self.brain.confirm = lambda q: self.asked.append(q) or yes

    def test_which_commands_need_confirm(self):
        self.assertFalse(system.needs_confirm("git status", "ask"))
        for bad in ("rm -rf x", "ls && rm x", "git log --output=x", "echo hi > f", "pip install x"):
            self.assertTrue(system.needs_confirm(bad, "ask"), bad)
        for bad in ("rm x", "del x", "git push", "shutdown /s", "curl http://a", "powershell -c x", "echo a>b"):
            self.assertTrue(system.needs_confirm(bad, "auto"), bad)
        self.assertFalse(system.needs_confirm("python build.py", "auto"))

    def test_refused_command_does_not_run(self):
        self.answer(False)
        replies = [call("run_command", command="echo hi > made.txt"), {"content": "nahi chalayi"}]
        self.brain.call = lambda m: replies.pop(0)
        self.brain.reply("file bana")
        self.assertEqual(len(self.asked), 1)
        self.assertFalse((self.store.projects / "made.txt").exists())

    def test_allowed_command_runs_and_is_logged(self):
        self.answer(True)
        out = self.brain.run_tool("run_command", {"command": "echo hello"})
        self.assertIn("hello", out)
        self.assertIn("Command: echo hello", self.store.actions()[-1]["what"])

    def test_stop_kills_running_command(self):
        stop = threading.Event()
        threading.Timer(0.5, stop.set).start()
        start = time.time()
        out = system.run_command(f'"{sys.executable}" -c "import time; time.sleep(30)"', self.dir.name, stop)
        self.assertLess(time.time() - start, 10)
        self.assertIn("RUK JA", out)

    def test_outside_projects_asks_and_undoes(self):
        note = self.store.home / "note.txt"
        self.answer(False)
        with self.assertRaises(ValueError):
            self.brain.run_tool("write_file", {"name": str(note), "content": "x"})
        self.assertFalse(note.exists())
        self.answer(True)
        self.brain.run_tool("write_file", {"name": str(note), "content": "x"})
        self.store.undo(self.store.actions()[-1]["id"])
        self.assertFalse(note.exists())

    def test_secrets_and_own_data_blocked(self):
        for bad in (".ssh/config", "a/.env", "key.pem", "Lumo/config/settings.json"):
            with self.assertRaises(ValueError, msg=bad):
                self.store.safe_path(str(self.store.home / bad))

    def test_search_result_parsing(self):
        data = {"steps": [{"type": "model_output", "content": [{"type": "text", "text": "Jawab",
                "annotations": [{"url": "https://a.example", "title": "A"}]}]}]}
        self.assertIn("https://a.example", system.parse_search(data))


if __name__ == "__main__":
    unittest.main()
