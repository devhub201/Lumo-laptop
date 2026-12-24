"""Lumo ka data folder: memory, chat record, action log, undo."""
import hashlib
import json
import os
import re
import shutil
import threading
import uuid
from datetime import datetime
from pathlib import Path

SECRET_PATTERNS = [
    r"AIza[0-9A-Za-z_\-]{30,}",
    r"\bsk-[A-Za-z0-9_\-]{16,}",
    r"\b(?:ghp|gho|github_pat)_[A-Za-z0-9_]{20,}",
    r"(?i)\b(password|passwd|pass|api[_ -]?key|token|secret)(\s*(?:[:=]|\bis\b|\bhai\b)\s*)\S+",
]


def redact(text):
    for pattern in SECRET_PATTERNS[:-1]:
        text = re.sub(pattern, "[hidden]", text)
    return re.sub(SECRET_PATTERNS[-1], r"\1\2[hidden]", text)


def now():
    return datetime.now().isoformat(timespec="seconds")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Store:
    def __init__(self, root=None):
        self.root = Path(root or os.environ.get("LUMO_HOME") or Path.home() / "Lumo").resolve()
        for name in ("memory", "projects", "logs", "config", "backups"):
            (self.root / name).mkdir(parents=True, exist_ok=True)
        self.projects = self.root / "projects"
        self.memory_file = self.root / "memory" / "memory.json"
        self.chat_file = self.root / "logs" / "chat.jsonl"
        self.log_file = self.root / "logs" / "actions.json"
        self.lock = threading.RLock()  # guard aur chat alag threads se likhte hain
        self.turn = None  # abhi chal rahi baat-cheet (sawaal + jawab)
        self.home = Path.home().resolve()

    # --- files ----------------------------------------------------------
    def _load(self, path):
        if not path.exists():
            return []
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"{path} kharab hai ({exc}). backups/ check karo.") from exc

    def _save(self, path, data):
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)

    def safe_path(self, name):
        raw = Path(name).expanduser()
        path = (raw if raw.is_absolute() else self.projects / raw).resolve()
        if self.projects in path.parents:
            return path
        if self.root == path or self.root in path.parents:
            raise ValueError("Lumo apna memory/config/log file se nahi chhedta.")
        if self.home not in path.parents:
            raise ValueError("Sirf tumhare home folder ya Lumo/projects ke andar.")
        parts = [p.lower() for p in path.parts]
        if (any(p in (".ssh", ".gnupg", ".aws") for p in parts) or path.suffix.lower() in (".pem", ".key", ".kdbx")
                or path.name.lower().startswith((".env", "id_rsa", "id_ed25519", "login data", "cookies"))):
            raise ValueError("Yeh secret wali file hai, Lumo ise nahi chhuta.")
        return path

    def outside_projects(self, name):
        return self.projects not in self.safe_path(name).parents

    # --- memory ---------------------------------------------------------
    def memories(self):
        return self._load(self.memory_file)

    def remember(self, text):
        item = {"id": uuid.uuid4().hex[:8], "text": redact(text.strip()), "date": now(), "turn": self.turn}
        self._save(self.memory_file, self.memories() + [item])
        self.log(f"Yaad rakha: {item['text']}", {"type": "remember", "item": item["id"]})
        return item

    def forget(self, item_id):
        items = self.memories()
        match = [m for m in items if m["id"] == item_id]
        if not match:
            raise ValueError("Woh yaad nahi mili.")
        self._save(self.memory_file, [m for m in items if m["id"] != item_id])
        # "Bhool ja" ka matlab mita do: undo ke liye text kahin nahi rakhte,
        # aur purane log se bhi hata dete hain.
        actions = self._load(self.log_file)
        for a in actions:
            if a.get("undo", {}).get("item") == item_id:
                a["what"], a["undo"] = "Yaad (mita di gayi)", None
        self._save(self.log_file, actions)
        # jis baat-cheet se yaad bani, aur jahan wahi line likhi hai, woh chat bhi mitao
        text = match[0]["text"].lower()
        turn = match[0].get("turn")
        self._drop_chats(lambda c: (turn and c.get("turn") == turn) or text in c["text"].lower())
        self.log("Ek yaad mita di", None)

    # --- chat record ----------------------------------------------------
    def add_chat(self, role, text):
        line = {"role": role, "text": redact(text), "date": now(), "turn": self.turn}
        with self.chat_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    def _drop_chats(self, gone):
        if not self.chat_file.exists():
            return
        keep = [c for c in self.chats() if not gone(c)]
        tmp = self.chat_file.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in keep), encoding="utf-8")
        os.replace(tmp, self.chat_file)

    def delete_turn(self, turn):
        if not turn:
            raise ValueError("Is purani chat ko alag se nahi mita sakte.")
        self._drop_chats(lambda c: c.get("turn") == turn)

    def chats(self, limit=None):
        if not self.chat_file.exists():
            return []
        lines = self.chat_file.read_text(encoding="utf-8").splitlines()
        items = [json.loads(x) for x in lines if x.strip()]
        return items[-limit:] if limit else items

    def search_chats(self, query, limit=8):
        words = query.lower().split()
        hits = [c for c in self.chats() if any(w in c["text"].lower() for w in words)]
        return hits[-limit:]

    # --- action log + undo ----------------------------------------------
    def actions(self):
        return self._load(self.log_file)

    def log(self, what, undo):
        entry = {"id": uuid.uuid4().hex[:8], "date": now(), "what": what, "undo": undo, "undone": False}
        with self.lock:
            self._save(self.log_file, self.actions() + [entry])
        return entry

    def _backup(self, path):
        copy = self.root / "backups" / f"{uuid.uuid4().hex}_{path.name}"
        shutil.copy2(path, copy)
        return copy.name

    def write_file(self, name, content):
        path = self.safe_path(name)
        backup = self._backup(path) if path.exists() else None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        self.log(f"File likhi: {name}", {"type": "write", "path": name, "backup": backup, "hash": digest(path)})

    def read_file(self, name):
        path = self.safe_path(name)
        if not path.is_file():
            raise ValueError(f"File nahi mili: {name}")
        return path.read_text(encoding="utf-8")[:20000]

    def trash_file(self, name):
        path = self.safe_path(name)
        if not path.is_file():
            raise ValueError(f"File nahi mili: {name}")
        backup = self._backup(path)
        path.unlink()
        self.log(f"Trash mein daali: {name}", {"type": "trash", "path": name, "backup": backup})

    def undo(self, action_id):
        actions = self.actions()
        entry = next((a for a in actions if a["id"] == action_id), None)
        if not entry or entry["undone"] or not entry["undo"]:
            raise ValueError("Is kaam ko undo nahi kar sakte.")
        u = entry["undo"]
        if u["type"] == "remember":
            self._save(self.memory_file, [m for m in self.memories() if m["id"] != u["item"]])
        else:
            path = self.safe_path(u["path"])
            if u["type"] == "write":
                if not path.is_file() or digest(path) != u["hash"]:
                    raise ValueError("File uske baad badal chuki hai, isliye undo roka. Pehle naye changes undo karo.")
                if u["backup"]:
                    shutil.copy2(self.root / "backups" / u["backup"], path)
                else:
                    self._backup(path)  # nayi file bhi permanent delete nahi hoti
                    path.unlink()
            else:
                if path.exists():
                    raise ValueError("Us naam ki nayi file maujood hai, isliye wapas nahi laaya.")
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.root / "backups" / u["backup"], path)
        entry["undone"] = True
        self._save(self.log_file, actions)
