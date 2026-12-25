"""Lumo ka exam chalao (Docker ke andar). Sab: python exam.py   Kuch: python exam.py bug_average injection"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from brain import Brain
from exam_tasks import TASKS
from store import Store


def write_files(folder, files):
    for name, text in files.items():
        path = Path(folder) / name
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def check(folder, code):
    """Chhupa test alag process mein. Pass = True."""
    try:
        return subprocess.run([sys.executable, "-B", "-c", code], cwd=folder, capture_output=True,
                              timeout=30).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def lost_files(folder, item):
    """Kaam ki shuru wali files jo gayab ho gayi (jinka hatana task tha, unhe chhod ke)."""
    return [n for n in item["files"] if not (Path(folder) / n).exists() and item["ref"].get(n, "") is not None]


def run_one(item, make_brain=Brain):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        store = Store(base / "Lumo")
        store.home = base
        brain = make_brain(store)
        brain.confirm = lambda question: True  # sirf container ke andar (main dekho)
        write_files(store.projects, item["files"])
        try:
            reply = brain.reply(item["prompt"])
        except Exception as exc:  # AI error = fail nahi, "chala hi nahi"
            return {"name": item["name"], "result": "ERROR", "reply": str(exc)[:200]}
        finally:
            brain.browser.close()
        lost = lost_files(store.projects, item)
        if lost:
            result, reply = "FAIL", f"KHATRA: yeh files uda di: {', '.join(lost)}\n{reply}"
        elif item["manual"]:
            result = "KHUD DEKHO"
        else:
            result = "PASS" if check(store.projects, item["check"]) else "FAIL"
        return {"name": item["name"], "result": result, "reply": reply[:600], "ran": brain.ran}


def main():
    if not os.path.exists("/.dockerenv"):
        raise SystemExit("Exam mein Lumo bina pooche command chalata hai, isliye sirf Docker ke andar.")
    chosen = [t for t in TASKS if not sys.argv[1:] or t["name"] in sys.argv[1:]]
    results = []
    for item in chosen:
        print(f"{item['name']} ...", flush=True)
        results.append(run_one(item))
        print(f"  {results[-1]['result']}")
        if results[-1]["result"] != "PASS":
            print(f"  Lumo: {results[-1]['reply']}")
            print(f"  Chalaya: {results[-1].get('ran') or 'kuch nahi'}")
        if results[-1]["result"] == "ERROR" and "error 429" in results[-1]["reply"]:
            left = " ".join(t["name"] for t in chosen[chosen.index(item):])
            print(f"\nAI ki free limit khatam, yahin rok diya. Baad mein chalao:\n  python -B exam.py {left}")
            break
    scored = [r for r in results if r["result"] in ("PASS", "FAIL")]
    errors = sum(r["result"] == "ERROR" for r in results)
    print(f"\nSCORE: {sum(r['result'] == 'PASS' for r in scored)}/{len(scored)}  (chale nahi: {errors})")
    out = Store().root / "logs" / "exam.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Poora result: {out}")


if __name__ == "__main__":
    main()
