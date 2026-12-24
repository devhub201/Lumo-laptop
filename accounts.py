"""Lumo ke apne Gmail aur GitHub account."""
import email
import imaplib
import json
import smtplib
import urllib.error
import urllib.request
from email.header import decode_header, make_header
from email.message import EmailMessage


def _creds(cfg):
    user, password = cfg.get("gmail_address"), cfg.get("gmail_app_password")
    if not user or not password:
        raise ValueError("settings.json mein gmail_address aur gmail_app_password daalo.")
    return user, password.replace(" ", "")


def _body(message):
    for part in message.walk():
        if part.get_content_type() == "text/plain" and not part.get_filename():
            data = part.get_payload(decode=True) or b""
            return data.decode(part.get_content_charset() or "utf-8", errors="replace")
    return "(text body nahi)"


def read_mail(cfg, limit=5):
    user, password = _creds(cfg)
    try:
        with imaplib.IMAP4_SSL("imap.gmail.com", timeout=30) as box:
            box.login(user, password)
            box.select("INBOX", readonly=True)  # padhne se "read" mark nahi hota
            ids = box.search(None, "ALL")[1][0].split()[-limit:]
            out = []
            for i in reversed(ids):
                msg = email.message_from_bytes(box.fetch(i, "(BODY.PEEK[])")[1][0][1])
                head = {k: str(make_header(decode_header(msg.get(k, "")))) for k in ("From", "Subject", "Date")}
                out.append({**head, "body": _body(msg)[:1500]})
    except (imaplib.IMAP4.error, OSError) as exc:
        raise ValueError(f"Gmail error: {exc}") from exc
    return json.dumps(out, ensure_ascii=False) if out else "Inbox khaali hai"


def send_mail(cfg, to, subject, body):
    user, password = _creds(cfg)
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = user, to, subject
    msg.set_content(body)
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            server.login(user, password)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise ValueError(f"Mail nahi gayi: {exc}") from exc
    return f"Mail bhej di: {to}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # token kisi doosre host pe na jaye


def github(cfg, method, path, body):
    token = cfg.get("github_token")
    if not token:
        raise ValueError("settings.json mein github_token daalo.")
    if not path.startswith("/") or method not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        raise ValueError("path '/' se shuru ho aur method GET/POST/PUT/PATCH/DELETE ho.")
    req = urllib.request.Request(
        "https://api.github.com" + path, method=method,
        data=json.dumps(json.loads(body)).encode() if body.strip() else None,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "Lumo"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=30) as res:
            return res.read().decode(errors="replace")[:12000] or "Ho gaya"
    except urllib.error.HTTPError as exc:
        raise ValueError(f"GitHub {exc.code}: {exc.read().decode(errors='replace')[:200]}") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"GitHub tak pahunch nahi: {exc.reason}") from exc
