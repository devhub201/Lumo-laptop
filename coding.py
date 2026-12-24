"""Phase 4: coding agent ke helpers: edit, search, test chalana, skills."""
import json
import re

import system
from store import now

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
TEST_FILE = re.compile(r"(?i)(^|[/\\])(tests?|__tests__)[/\\]|(^|[/\\])test_[^/\\]*$|(_test|\.test|\.spec)\.\w+$")


def is_test_file(path):
    return bool(TEST_FILE.search(str(path)))


def edit_file(store, name, old, new):
    text = store.safe_path(name).read_text(encoding="utf-8")
    if not old or text.count(old) != 1:
        raise ValueError(f"old text file mein {text.count(old) if old else 0} baar mila, theek ek baar chahiye.")
    store.write_file(name, text.replace(old, new))


def search_code(folder, query):
    hits = []
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if not path.is_file() or path.is_symlink() or SKIP & set(rel.parts) or path.stat().st_size > 500_000:
            continue
        if path.name.startswith(".env") or path.suffix in (".pem", ".key"):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if query.lower() in line.lower():
                hits.append(f"{rel}:{number}: {line.strip()[:160]}")
                if len(hits) >= 50:
                    return "\n".join(hits)
    return "\n".join(hits) or "Kuch nahi mila"


def run_tests(store, folder, command, stop):
    out = system.run_command(command, folder, stop, timeout=300)
    ok = out.startswith("exit code 0\n")
    record = {"folder": folder.name, "command": command, "ok": ok, "date": now()}
    (store.root / "logs" / "tests.json").write_text(json.dumps(record), encoding="utf-8")
    store.log(f"Tests {'pass' if ok else 'FAIL'}: {folder.name}", None)
    return ("PASS\n" if ok else "FAIL\n") + out


def skill_path(store, name):
    safe = re.sub(r"[^a-z0-9_-]+", "-", name.lower()).strip("-")
    if not safe:
        raise ValueError("Skill ka naam khaali hai.")
    folder = store.root / "memory" / "skills"
    folder.mkdir(exist_ok=True)
    return folder / f"{safe}.md"


def skill_names(store):
    return sorted(p.stem for p in (store.root / "memory" / "skills").glob("*.md"))
