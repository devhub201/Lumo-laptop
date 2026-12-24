"""Phase 1 tests (nakli AI ke saath, API key ki zarurat nahi). Chalao: python -m unittest -v"""
import json
import tempfile
import unittest

from brain import Brain
from lumo import Api
from store import Store, redact


def call(name, /, **args):
    return {"role": "assistant", "tool_calls": [{"id": "1", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}]}


class Phase1(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = Store(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def test_memory_and_chat_survive_restart(self):
        self.store.remember("Peter ko Hinglish pasand hai")
        self.store.add_chat("user", "node fix kal karenge")
        again = Store(self.dir.name)
        self.assertEqual(again.memories()[0]["text"], "Peter ko Hinglish pasand hai")
        self.assertEqual(len(again.search_chats("node")), 1)

    def test_forget_removes_text_from_log_too(self):
        item = self.store.remember("gupt baat")
        self.store.forget(item["id"])
        self.assertEqual(self.store.memories(), [])
        self.assertNotIn("gupt baat", self.store.log_file.read_text(encoding="utf-8"))

    def test_forget_also_removes_source_chat(self):
        brain = Brain(self.store)
        replies = [{"content": "haan"}, call("remember", text="Peter ko chai pasand hai"), {"content": "Yaad rakha"}]
        brain.call = lambda messages: replies.pop(0)
        brain.reply("node ka kya hua")
        brain.reply("mujhe adrak wali chai pasand hai")
        self.store.forget(self.store.memories()[0]["id"])
        left = [c["text"] for c in self.store.chats()]
        self.assertEqual(left, ["node ka kya hua", "haan"])

    def test_undo_edit_new_file_and_trash(self):
        s = self.store
        s.write_file("a.txt", "one")
        s.write_file("a.txt", "two")
        s.undo(s.actions()[-1]["id"])
        self.assertEqual(s.read_file("a.txt"), "one")
        s.trash_file("a.txt")
        s.undo(s.actions()[-1]["id"])
        self.assertEqual(s.read_file("a.txt"), "one")
        s.undo(s.actions()[0]["id"])
        self.assertFalse((s.projects / "a.txt").exists())

    def test_undo_refuses_to_overwrite_your_changes(self):
        self.store.write_file("a.txt", "lumo")
        (self.store.projects / "a.txt").write_text("tumhara edit")
        with self.assertRaises(ValueError):
            self.store.undo(self.store.actions()[-1]["id"])
        self.assertEqual(self.store.read_file("a.txt"), "tumhara edit")

    def test_cannot_leave_projects_folder(self):
        for bad in ("../config/settings.json", "/etc/passwd", "x/../../a"):
            with self.assertRaises(ValueError):
                self.store.write_file(bad, "no")

    def test_secrets_are_hidden(self):
        for text in ("password: hunter2", "mera api key hai sk-abcdefghijklmnop1234"):
            self.assertNotIn("hunter2", redact(text))
            self.assertNotIn("abcdefgh", redact(text))

    def test_tool_loop(self):
        brain = Brain(self.store)
        replies = [call("write_file", name="n.txt", content="hi"), {"content": "Bana di"}]
        brain.call = lambda messages: replies.pop(0)
        self.assertEqual(brain.reply("file bana"), "Bana di")
        self.assertEqual(self.store.read_file("n.txt"), "hi")

    def test_stop_prevents_the_tool(self):
        brain = Brain(self.store)

        def slow_call(messages):
            brain.stop.set()  # jawab aane se pehle RUK JA daba
            return call("write_file", name="n.txt", content="hi")

        brain.call = slow_call
        self.assertIn("Ruk gaya", brain.reply("file bana"))
        self.assertFalse((self.store.projects / "n.txt").exists())

    def test_missing_key_is_shown_not_hidden(self):
        import os
        os.environ.pop("LUMO_API_KEY", None)
        result = Api(self.store).send("hello")
        self.assertFalse(result["ok"])
        self.assertIn("API key", result["error"])


if __name__ == "__main__":
    unittest.main()
