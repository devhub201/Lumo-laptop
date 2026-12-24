"""Phase 3: commands, apps, web search, screen. Risky kaam brain.py pehle confirm karwata hai."""
import base64
import io
import json
import os
import re
import signal
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

SHELL_SYMBOLS = re.compile(r"[;&|<>`$%^()\r\n]")
READ_ONLY = re.compile(r"(?i)^(dir|ls|pwd|whoami|hostname|uptime|df|free|ipconfig|git status|git log|python --version)( .*)?$")
# "auto" mode mein bhi inpe confirm. Yeh list poori suraksha NAHI hai.
RISKY = re.compile(
    r"(?i)(?<![\w-])(rm|rmdir|rd|del|erase|remove-item|format|mkfs\S*|dd|diskpart|shred|truncate|mv|move|ren|"
    r"shutdown|reboot|poweroff|sudo|su|runas|passwd|net user|chpasswd|reg|git push|git reset|git clean|"
    r"curl|wget|scp|sftp|ssh|rsync|ftp|invoke-webrequest|invoke-restmethod|iwr|irm|sendmail|mail|"
    r"gh|npm publish|twine|powershell|pwsh|cmd|bash|sh|python\S* -c|node -e)(?![\w-])|>")


def needs_confirm(command, mode):
    command = command.strip()
    if READ_ONLY.match(command) and not SHELL_SYMBOLS.search(command) and "--output" not in command:
        return False
    if mode == "auto":
        return bool(RISKY.search(command))
    return True


def _kill(proc):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run_command(command, cwd, stop, timeout=120):
    env = {k: v for k, v in os.environ.items() if k != "LUMO_API_KEY"}
    with tempfile.TemporaryFile() as out:
        proc = subprocess.Popen(command, shell=isinstance(command, str), cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, start_new_session=os.name != "nt")
        start, why = time.time(), None
        while proc.poll() is None:
            if stop.is_set():
                why = "RUK JA se roka gaya"
            elif time.time() - start > timeout:
                why = f"{timeout} second ke baad band kiya"
            if why:
                _kill(proc)
                proc.wait()
                break
            time.sleep(0.1)
        out.seek(max(0, out.seek(0, 2) - 8000))
        text = out.read().decode(errors="replace")
    return f"{why or 'exit code ' + str(proc.returncode)}\n{text}"


def open_target(target):
    if os.name == "nt":
        os.startfile(target)  # noqa
    else:
        subprocess.run(["xdg-open", target], check=True, timeout=20)


def web_search(query, cfg):
    """Gemini ki Google Search grounding (sirf Gemini key ke saath)."""
    if "generativelanguage.googleapis.com" not in cfg["base_url"]:
        raise ValueError("Web search abhi sirf Gemini ke saath chalta hai.")
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=json.dumps({"model": cfg["model"], "input": query, "tools": [{"type": "google_search"}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": cfg["api_key"]})
    try:
        with urllib.request.urlopen(req, timeout=90) as res:
            return parse_search(json.load(res))
    except urllib.error.HTTPError as exc:
        raise ValueError(f"Search error {exc.code}: {exc.read().decode(errors='replace')[:200]}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"Search tak pahunch nahi: {exc.reason}") from exc


def parse_search(data):
    texts, sources = [], {}
    for step in data.get("steps", []):
        if step.get("type") != "model_output":
            continue
        for block in step.get("content", []):
            if block.get("type") == "text":
                texts.append(block["text"])
                for a in block.get("annotations", []):
                    if a.get("url"):
                        sources[a["url"]] = a.get("title", "")
    if not texts:
        raise ValueError("Search se koi jawab nahi aaya.")
    links = "\n".join(f"- {t}: {u}" for u, t in list(sources.items())[:6]) or "(sources nahi mile)"
    return "\n".join(texts) + "\nSources:\n" + links


def screenshot_data_url():
    try:
        from PIL import ImageGrab
        image = ImageGrab.grab()
    except Exception as exc:
        raise ValueError(f"Screen capture nahi hua: {exc}") from exc
    image.thumbnail((1600, 1600))
    buf = io.BytesIO()
    image.convert("RGB").save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
