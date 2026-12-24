"""Gmail/GitHub rules, sandbox, browser tests."""
import tempfile
import unittest
from pathlib import Path

import accounts
import sandbox
from brain import Brain
from browser import Browser
from store import Store


class Accounts(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        base = Path(self.dir.name).resolve()
        self.store = Store(base / "Lumo")
        self.store.home = base
        self.brain = Brain(self.store)
        self.asked = []
        self.brain.confirm = lambda q: self.asked.append(q) or False

    def tearDown(self):
        self.dir.cleanup()

    def test_sending_and_github_writes_always_ask(self):
        self.brain.config = lambda: {"command_mode": "auto"}
        with self.assertRaises(ValueError):
            self.brain.run_tool("send_mail", {"to": "a@b.c", "subject": "s", "body": "b"})
        with self.assertRaises(ValueError):
            self.brain.run_tool("github", {"method": "delete", "path": "/repos/a/b", "body": ""})
        self.assertEqual(len(self.asked), 2)

    def test_outside_content_turns_auto_off(self):
        self.brain.config = lambda: {"command_mode": "auto"}
        self.assertEqual(self.brain.mode(), "auto")
        self.brain.tainted = True
        with self.assertRaises(ValueError):
            self.brain.run_tool("run_command", {"command": "python x.py"})

    def test_missing_accounts_say_so(self):
        with self.assertRaisesRegex(ValueError, "gmail_address"):
            accounts.read_mail({})
        with self.assertRaisesRegex(ValueError, "github_token"):
            accounts.github({}, "GET", "/user", "")

    def test_sandbox_is_locked_down(self):
        cmd = sandbox.argv("/x", "ls", False, "n")
        self.assertIn("none", cmd)
        self.assertIn("ALL", cmd)
        self.assertEqual(cmd[cmd.index("-v") + 1], "/x:/work")

    def test_vps_sandbox_line_and_bad_host(self):
        line = sandbox.remote_line("echo 'a b'; ls", False, "n")
        self.assertIn('-v "$HOME/lumo-sandbox:/work"', line)
        self.assertIn("--network none", line)
        self.assertIn("""'echo '"'"'a b'"'"'; ls'""", line)  # poori command container ke andar
        with self.assertRaisesRegex(ValueError, "user@ip"):
            sandbox.run_remote(self.store, "-oProxyCommand=x", 22, "ls", False, None)

    def test_browser_opens_clicks_and_refuses_password(self):
        try:
            import playwright  # noqa
        except ImportError:
            self.skipTest("playwright install nahi hai")
        import http.server
        import threading

        class Page(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<button onclick=\"this.textContent='dab gaya'\">dabao</button>"
                                 b"<input placeholder=naam><input type=password placeholder=pass>")

            def log_message(self, *a):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Page)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        browser = Browser(Path(self.dir.name) / "profile", headless=True)
        try:
            browser.open(f"http://127.0.0.1:{server.server_port}")
            self.assertIn("dab gaya", browser.click("dabao"))
            browser.type("naam", "peter")
            with self.assertRaisesRegex(ValueError, "Password"):
                browser.type("pass", "x")
        finally:
            browser.close()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
