"""Email to the dairy when an enquiry comes in. Account details are set in the admin panel (Email alerts)."""
import base64
import hashlib
import smtplib
import ssl
import threading
from email.message import EmailMessage
from email.utils import formataddr

from cryptography.fernet import Fernet, InvalidToken

from . import auth, store
from .web import SITE

DOMAIN = SITE.split("://")[-1]


def _fernet() -> Fernet:
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"smtp:" + auth.secret()).digest()))


def encrypt(password: str) -> str:
    return _fernet().encrypt(password.encode()).decode()


def ready(s: dict) -> bool:
    return bool(s.get("smtp_host") and s.get("smtp_user") and s.get("smtp_password") and s.get("alert_to"))


def send(s: dict, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["Subject"], msg["To"] = " ".join(subject.split()), s["alert_to"]
    msg["From"] = formataddr((f"{s['business_name']} Website", s["smtp_user"]))  # the name shown in the inbox
    msg.set_content(body)
    try:
        password = _fernet().decrypt(s["smtp_password"].encode()).decode()
    except InvalidToken:
        raise RuntimeError("Saved email password cannot be read. Type it again and save.")
    port = int(s.get("smtp_port") or 465)
    context = ssl.create_default_context()
    if port == 465:
        server = smtplib.SMTP_SSL(s["smtp_host"], port, timeout=20, context=context)
    else:
        server = smtplib.SMTP(s["smtp_host"], port, timeout=20)
        server.starttls(context=context)
    with server:
        server.login(s["smtp_user"], password)
        server.send_message(msg)


def lead_text(lead: dict, number) -> tuple[str, str]:
    """Subject and body. The subject alone says which website, what they want, where and who."""
    want = ", ".join(v for v in (lead["products"] or "Enquiry", lead["quantity"], lead["area"]) if v)
    subject = f"[{DOMAIN}] New lead: {want} - {lead['business'] or lead['name']}"
    rows = [("Product", lead["products"] or "Not chosen"), ("Quantity per day", lead["quantity"]), ("Delivery area", lead["area"]), None,
            ("Name", lead["name"]), ("Mobile", lead["phone"]), ("Business", lead["business"]), ("Type of business", lead["type"]),
            ("Message", lead["message"]), None,
            ("Website", DOMAIN), ("Form filled on", SITE + lead["page"] if lead["page"].startswith("/") else ""),
            ("Came from", lead["source"]), ("Time", store.now()), ("Lead number", number)]
    body = "\n".join("" if r is None else f"{r[0]}: {r[1]}" for r in rows if r is None or r[1])
    return subject, f"{body}\n\nCall: +91 {lead['phone']}\nWhatsApp: https://wa.me/91{lead['phone']}\nAll leads: {SITE}/admin"


def lead_alert(lead_id: int, subject: str, body: str) -> None:
    """Send in the background; a failure is kept on the lead so the admin can see it."""
    s = store.settings()
    if not ready(s):
        return

    def run():
        try:
            send(s, subject, body)
            error = None
        except Exception as e:
            error = str(e)[:300]
        with store.db() as c:
            c.execute("UPDATE leads SET email_error = ? WHERE id = ?", (error, lead_id))

    threading.Thread(target=run, daemon=True).start()
