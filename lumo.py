"""Lumo desktop app. Chalao: python lumo.py"""
import os
import sys
import threading
from pathlib import Path

from brain import Brain
from daily import briefing
from guard import Guard
from store import Store

HERE = Path(__file__).resolve().parent


class Api:
    """UI (ui.html) yahan ke functions bulata hai."""

    def __init__(self, store=None):
        self._store = store or Store()
        self._brain = Brain(self._store)
        self._busy = threading.Lock()
        self._guard = Guard(self._store, self._brain.config)

    def _safe(self, fn):
        try:
            return {"ok": True, "data": fn()}
        except Exception as exc:  # har error screen pe dikhna chahiye
            return {"ok": False, "error": str(exc)}

    def send(self, text):
        if text.strip().lower() in ("lumo ruk ja", "ruk ja"):
            return self.stop()
        if not self._busy.acquire(blocking=False):
            return {"ok": False, "error": "Pehla kaam chal raha hai. Ruk ja dabao ya ruko."}
        try:
            return self._safe(lambda: self._brain.reply(text))
        finally:
            self._busy.release()

    def stop(self):
        self._brain.stop.set()
        self._guard.stop.set()  # app dobara kholne tak guard bhi band
        return {"ok": True, "data": "Rok raha hoon."}

    def tick(self):
        return self._safe(lambda: {
            "servers": self._guard.status(), "paused": self._guard.stop.is_set(),
            "notes": self._guard.take_alerts() + ["Reminder: " + r["text"] for r in self._brain.reminders.pop_due()]})

    def briefing(self):
        return self._safe(lambda: briefing(self._store, self._brain.reminders, self._guard.status()))

    def status(self):
        def read():
            cfg = self._brain.config()
            return {"key": bool(cfg["api_key"]), "model": cfg["model"],
                    "used": self._brain.used_today(), "limit": cfg["daily_limit"]}
        return self._safe(read)

    def chats(self):
        return self._safe(lambda: self._store.chats(limit=100))

    def delete_chat(self, turn):
        if self._busy.locked():
            return {"ok": False, "error": "Kaam chal raha hai, khatam hone do."}
        return self._safe(lambda: self._store.delete_turn(turn))

    def memories(self):
        return self._safe(self._store.memories)

    def forget(self, item_id):
        return self._safe(lambda: self._store.forget(item_id))

    def actions(self):
        return self._safe(lambda: self._store.actions()[::-1][:100])

    def undo(self, action_id):
        return self._safe(lambda: self._store.undo(action_id))


def autostart(enable):
    script = HERE / "lumo.py"
    if sys.platform == "win32":
        target = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/lumo.bat"
        python = Path(sys.executable).with_name("pythonw.exe")
        content = f'@echo off\nstart "" "{python}" "{script}"\n'
    elif sys.platform.startswith("linux"):
        target = Path.home() / ".config/autostart/lumo.desktop"
        content = f'[Desktop Entry]\nType=Application\nName=Lumo\nExec="{sys.executable}" "{script}"\n'
    else:
        raise SystemExit("Autostart abhi sirf Windows aur Linux pe hai.")
    if enable:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        print(f"Autostart on: {target}")
    else:
        target.unlink(missing_ok=True)
        print("Autostart off")


def main():
    if "--autostart" in sys.argv:
        value = sys.argv[-1]
        if value not in ("on", "off"):
            raise SystemExit("Use: python lumo.py --autostart on|off")
        return autostart(value == "on")
    try:
        import webview
    except ImportError:
        raise SystemExit("pywebview nahi mila. Chalao: pip install -r requirements.txt")
    api = Api()
    window = webview.create_window("Lumo", str(HERE / "ui.html"), js_api=api, width=1280, height=800,
                                   min_size=(900, 600), background_color="#02060c")
    api._brain.confirm = lambda question: bool(window.create_confirmation_dialog("Lumo: confirm", question))
    api._guard.start()
    webview.start()


if __name__ == "__main__":
    main()
