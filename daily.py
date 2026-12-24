"""Phase 5: reminders aur daily briefing. Sab local, AI credits nahi lagte."""
import json
import threading
import uuid
from datetime import datetime, timedelta


class Reminders:
    def __init__(self, store):
        self.store = store
        self.path = store.root / "memory" / "reminders.json"
        self.lock = threading.RLock()

    def all(self):
        return self.store._load(self.path)

    def add(self, text, when):
        at = datetime.fromisoformat(when)  # galat format ho to ValueError
        if at.tzinfo:
            at = at.astimezone().replace(tzinfo=None)
        item = {"id": uuid.uuid4().hex[:8], "text": text.strip(), "at": at.isoformat(timespec="minutes"),
                "done": False, "told": False}
        with self.lock:
            self.store._save(self.path, self.all() + [item])
        self.store.log(f"Reminder: {item['text']} ({item['at']})", None)
        return item

    def _update(self, item_id, **changes):
        with self.lock:
            items = self.all()
            if not any(r["id"] == item_id for r in items):
                raise ValueError("Woh reminder nahi mila.")
            self.store._save(self.path, [{**r, **changes} if r["id"] == item_id else r for r in items])

    def done(self, item_id):
        self._update(item_id, done=True)

    def pop_due(self, now=None):
        """Jo time pe aa gaye aur abhi tak bataye nahi."""
        now = now or datetime.now()
        with self.lock:
            due = [r for r in self.all()
                   if not r["done"] and not r["told"] and datetime.fromisoformat(r["at"]) <= now]
            for r in due:
                self._update(r["id"], told=True)
        return due


def briefing(store, reminders, servers, now=None):
    now = now or datetime.now()
    today, yesterday = now.date().isoformat(), (now - timedelta(days=1)).date().isoformat()
    lines = []
    open_items = [r for r in reminders.all() if not r["done"] and r["at"][:10] <= today]
    lines.append("Aaj: " + (", ".join(r["text"] for r in open_items[:4]) or "koi reminder nahi"))
    tests = store.root / "logs" / "tests.json"
    if tests.exists():
        last = json.loads(tests.read_text(encoding="utf-8"))
        lines.append(f"Aakhri test run {'pass' if last['ok'] else 'FAIL'} ({last['folder']})")
    done = [a for a in store.actions() if a["date"].startswith(yesterday) and not a["undone"]]
    lines.append(f"Kal maine {len(done)} kaam kiye")
    down = [s["name"] for s in servers if s["up"] is False]
    if servers:
        lines.append("Down: " + ", ".join(down) if down else
                     "Servers check ho rahe hain" if any(s["up"] is None for s in servers) else "Servers online")
    return ". ".join(lines) + "."
