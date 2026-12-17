"""Admin panel of the website: leads, page content, business details, email alerts. Separate from the ERP."""
import csv
import io
import os
import re
import secrets
import sqlite3
import urllib.parse

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from . import auth, mail, store
from .web import PATHS, SECURE, env, ip_of, tell_search_engines, ten_digits

router = APIRouter(prefix="/admin")

STATUSES = ["new", "contacted", "won", "lost"]
TEXTS = {  # field: (label, rows, help)
    "name": ("Name", 1, ""),
    "summary": ("One-line summary", 1, "Shown in lists."),
    "answer": ("Short answer", 3, "First paragraph of the page. Google and AI assistants quote it, so say what, for whom and where in two sentences."),
    "uses": ("Good for (one per line)", 4, ""),
    "packs": ("Packs (one per line: pack | note)", 4, "Example: 1 litre pouch | Stores and kitchens"),
    "body": ("Text", 16, "Start a heading with ## and a list line with -. Use **bold** for bold."),
    "title": ("Google title", 1, "Best under 60 letters."),
    "description": ("Google description", 2, "Best under 155 letters."),
}
KINDS = {  # kind: (menu name, one of them, fields)
    "product": ("Products", "product", ["name", "summary", "answer", "uses", "packs", "body", "title", "description"]),
    "supply": ("Who we supply", "page", ["name", "summary", "answer", "body", "title", "description"]),
    "guide": ("Guides", "guide", ["name", "summary", "answer", "body", "title", "description"]),
    "faq": ("Questions", "question", ["name", "body"]),
}
DRAWINGS = {"pouch-blue": "Milk pouch, blue", "pouch-green": "Milk pouch, green", "bottle": "Bottle", "jar": "Ghee jar"}
DETAILS = [
    ("Contact", [("business_name", "Business name", 1), ("phone", "Phone (10 digits)", 1), ("phone2", "Second phone", 1),
                 ("whatsapp", "WhatsApp number", 1), ("email", "Email shown on the website", 1), ("address", "Address", 2),
                 ("areas", "Areas you deliver to (with commas)", 2), ("google_maps", "Google Business Profile link", 1),
                 ("instagram", "Instagram link", 1), ("facebook", "Facebook link", 1)]),
    ("Trust details", [("fssai", "FSSAI licence number", 1), ("gstin", "GSTIN", 1), ("min_order", "Minimum order, e.g. 50 litres a day", 1),
                       ("order_cutoff", "Orders can be changed until", 1), ("dispatch_time", "Vehicles leave from", 1)]),
    ("Home page", [("home_heading", "Main heading", 2), ("home_intro", "Text under the heading", 3), ("home_title", "Google title", 1),
                   ("home_description", "Google description", 2)]),
    ("About page", [("about", "Text", 14)]),
    ("Google and Bing", [("google_verification", "Google Search Console code", 1), ("bing_verification", "Bing Webmaster code", 1),
                         ("ga_id", "Google Analytics ID (G-...)", 1)]),
]


def go(url: str, message: str = "", error: bool = False) -> RedirectResponse:
    if message:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode({"bad" if error else "msg": message})
    return RedirectResponse(url, 303)


def guard(request: Request):
    """Runs before every /admin address. Returns a reply to stop the request, or None to let it through."""
    if request.method == "POST":  # a form on another website must not act as the admin
        origin = request.headers.get("origin")
        if not origin or urllib.parse.urlsplit(origin).netloc != request.headers.get("host"):
            return PlainTextResponse("Refused", 403)
    request.state.user = auth.user_of(request.cookies.get(auth.COOKIE))
    if not request.state.user and request.url.path != "/admin/login":
        return RedirectResponse("/admin/login", 303)
    return None


def page(name: str, request: Request, **kw) -> HTMLResponse:
    with store.db() as c:
        fresh = c.execute("SELECT count(*) FROM leads WHERE status = 'new'").fetchone()[0]
    q = request.query_params
    html = env.get_template("admin/" + name).render(user=request.state.user, kinds=KINDS, fresh=fresh, s=store.settings(),
                                                    msg=q.get("msg", "")[:200], bad=q.get("bad", "")[:250], **kw)
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


def signed_in(r: RedirectResponse, user: str) -> RedirectResponse:
    r.set_cookie(auth.COOKIE, auth.make_cookie(user), max_age=auth.MAX_AGE, httponly=True, samesite="lax", secure=SECURE, path="/admin")
    return r


# ---- Login ------------------------------------------------------------------

@router.get("/login")
def login_page(request: Request, bad: str = ""):
    if request.state.user:
        return go("/admin")
    return HTMLResponse(env.get_template("admin/login.html").render(bad=bad[:200]), headers={"Cache-Control": "no-store"})


@router.post("/login")
async def login(request: Request):
    form, ip = await request.form(), ip_of(request)
    if auth.locked(ip):
        return go("/admin/login", "Too many wrong tries. Wait 15 minutes.", True)
    name = str(form.get("username") or "").strip()
    if not await run_in_threadpool(auth.check, name, str(form.get("password") or "")):
        auth.failed(ip)
        return go("/admin/login", "Wrong username or password.", True)
    return signed_in(go("/admin"), name)


@router.post("/logout")
def logout():
    r = go("/admin/login")
    r.delete_cookie(auth.COOKIE, path="/admin")
    return r


# ---- Leads ------------------------------------------------------------------

@router.get("")
def leads(request: Request, status: str = "", q: str = ""):
    where, args = [], []
    if status in STATUSES:
        where.append("status = ?")
        args.append(status)
    if q.strip():
        where.append("(name || ' ' || phone || ' ' || ifnull(business,'') || ' ' || ifnull(area,'')) LIKE ?")
        args.append(f"%{q.strip()}%")
    month = store.ago(days=30)
    with store.db() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM leads" + (" WHERE " + " AND ".join(where) if where else "") +
                                           " ORDER BY id DESC LIMIT 300", args)]
        counts = {r[0]: r[1] for r in c.execute("SELECT status, count(*) FROM leads GROUP BY status")}
        stats = {k: c.execute("SELECT ifnull(sum(n), 0) FROM clicks WHERE kind = ? AND day > ?", (k, month[:10])).fetchone()[0]
                 for k in ("whatsapp", "call")}
        stats["leads"] = c.execute("SELECT count(*) FROM leads WHERE created_at > ?", (month,)).fetchone()[0]
    return page("leads.html", request, tab="leads", rows=rows, counts=counts, stats=stats, statuses=STATUSES, status=status, q=q,
                mail_on=mail.ready(store.settings()))


@router.get("/leads.csv")
def leads_csv():
    with store.db() as c:
        rows = c.execute("SELECT created_at, status, name, phone, business, type, products, quantity, area, message, note, page, source "
                         "FROM leads ORDER BY id DESC").fetchall()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Date", "Status", "Name", "Mobile", "Business", "Type", "Products", "Quantity", "Area", "Message", "Note", "Page", "Came from"])
    for r in rows:  # a value starting with = + - @ would run as a formula in Excel
        w.writerow(["'" + v if v and v[0] in "=+-@" else v for v in r])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=website-leads.csv", "Cache-Control": "no-store"})


@router.post("/leads/{lead_id}")
async def save_lead(lead_id: int, request: Request):
    form = await request.form()
    with store.db() as c:
        if form.get("delete"):
            c.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
        elif form.get("status") in STATUSES:
            c.execute("UPDATE leads SET status = ?, note = ? WHERE id = ?",
                      (form["status"], str(form.get("note") or "").strip()[:1000], lead_id))
    back = str(form.get("back") or "")
    return go("/admin" + (f"?status={back}" if back in STATUSES else ""), "Lead deleted." if form.get("delete") else "Lead saved.")


# ---- Products, pages, guides, questions -------------------------------------

@router.get("/content/{kind}")
def content_list(kind: str, request: Request):
    if kind not in KINDS:
        return go("/admin")
    return page("list.html", request, tab=kind, kind=kind, rows=store.docs(kind, True))


@router.get("/content/{kind}/{doc_id}")
def content_form(kind: str, doc_id: int, request: Request):
    if kind not in KINDS:
        return go("/admin")
    d = store.doc(doc_id) if doc_id else {"id": 0, "kind": kind, "active": True, "sort": len(store.docs(kind, True)) + 20, "slug": ""}
    if not d or d["kind"] != kind:
        return go(f"/admin/content/{kind}")
    return page("form.html", request, tab=kind, kind=kind, d=d, texts=TEXTS, drawings=DRAWINGS)


def save_image(raw: bytes) -> str:
    """Keeps a photo as WebP, at most 1400 px wide. Saving it again also drops the phone's location data."""
    with Image.open(io.BytesIO(raw)) as im:
        if im.width * im.height > 60_000_000:
            raise ValueError("too large")
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((1400, 1400))
        name = secrets.token_hex(8) + ".webp"
        im.save(os.path.join(store.UPLOADS, name), quality=82)
        return name


@router.post("/content/{kind}/{doc_id}")
async def content_save(kind: str, doc_id: int, request: Request):
    if kind not in KINDS:
        return go("/admin")
    form = await request.form()
    here = f"/admin/content/{kind}/{doc_id}"
    old = store.doc(doc_id) if doc_id else None
    if doc_id and (not old or old["kind"] != kind):
        return go(f"/admin/content/{kind}", "That entry no longer exists.", True)
    if form.get("delete") and old:
        store.delete_doc(doc_id)
        return go(f"/admin/content/{kind}", "Deleted.")
    data = {f: str(form.get(f) or "").replace("\r\n", "\n").strip() for f in KINDS[kind][2]}
    if not data["name"] or not data["body"]:
        return go(here, "Name and text cannot be empty. Nothing was saved.", True)
    if kind != "faq":
        data["title"] = data["title"] or data["name"]
        data["answer"] = data["answer"] or data["summary"]
        data["description"] = data["description"] or data["answer"][:155]
    # The address of a page never changes once made: Google and people have the old link
    if old:
        slug = old["slug"]
    elif kind == "faq":
        slug = "faq-" + secrets.token_hex(4)
    else:
        slug = re.sub(r"[^a-z0-9]+", "-", data["name"].lower()).strip("-")[:70].strip("-") or "page-" + secrets.token_hex(3)
    if kind == "product":
        data["drawing"] = form.get("drawing") if form.get("drawing") in DRAWINGS else "pouch-blue"
        data["image"] = "" if form.get("remove_image") else (old or {}).get("image", "")
        photo = form.get("photo")
        if getattr(photo, "filename", ""):
            try:
                data["image"] = await run_in_threadpool(save_image, await photo.read())
            except Exception:
                return go(here, "That photo could not be read. Use a JPG or PNG. Nothing was saved.", True)
    sort = str(form.get("sort") or "")
    active = bool(form.get("active"))
    try:
        doc_id = store.save_doc(doc_id, kind, slug, data, int(sort) if sort.isdigit() else 0, active)
    except sqlite3.IntegrityError:
        return go(here, "There is already a page with this name. Nothing was saved.", True)
    if kind != "faq" and active:
        tell_search_engines([f"{PATHS[kind]}{slug}/"])
    return go(f"/admin/content/{kind}/{doc_id}", "Saved. The website is updated.")


# ---- Business details -------------------------------------------------------

@router.get("/details")
def details(request: Request):
    return page("details.html", request, tab="details", groups=DETAILS)


@router.post("/details")
async def details_save(request: Request):
    form = await request.form()
    v = {k: str(form.get(k) or "").replace("\r\n", "\n").strip() for _, fields in DETAILS for k, _, _ in fields}
    for k in ("phone", "phone2", "whatsapp"):
        v[k] = ten_digits(v[k])
        if len(v[k]) != 10 and (v[k] or k != "phone2"):
            return go("/admin/details", "Phone numbers must have 10 digits. Nothing was saved.", True)
    for k in ("google_maps", "instagram", "facebook"):
        if v[k] and not v[k].startswith("https://"):
            return go("/admin/details", "Links must start with https://. Nothing was saved.", True)
    if v["ga_id"] and not re.fullmatch(r"G-[A-Z0-9]{4,20}", v["ga_id"]):
        return go("/admin/details", "The Google Analytics ID looks like G-XXXXXXX. Nothing was saved.", True)
    for k in ("google_verification", "bing_verification"):  # people often paste the whole tag; keep the code
        m = re.search(r'content="([^"]+)"', v[k])
        v[k] = m[1] if m else v[k]
    if not v["business_name"] or not v["home_heading"]:
        return go("/admin/details", "Business name and main heading cannot be empty. Nothing was saved.", True)
    store.save_settings(v)
    tell_search_engines(["/"])
    return go("/admin/details", "Saved. The website is updated.")


# ---- Email alerts and password ----------------------------------------------

@router.get("/account")
def account(request: Request):
    return page("account.html", request, tab="account", mail_on=mail.ready(store.settings()))


@router.post("/account/email")
async def email_save(request: Request):
    form = await request.form()
    v = {k: str(form.get(k) or "").strip() for k in ("smtp_host", "smtp_port", "smtp_user", "alert_to")}
    if v["smtp_port"] and not v["smtp_port"].isdigit():
        return go("/admin/account", "The port is a number, usually 465.", True)
    if form.get("smtp_password"):
        v["smtp_password"] = mail.encrypt(str(form["smtp_password"]))
    store.save_settings(v)
    s = store.settings()
    if not mail.ready(s):
        return go("/admin/account", "Saved, but email stays off until all fields are filled.", True)
    sample = dict(name="Sample Name", phone="9000000000", business="Sample Sweets", type="", products="Ghee", quantity="20 kg",
                  area="Pune", message="This is only a test. Real leads look like this.", page="/products/ghee/", source="google.com")
    subject, body = mail.lead_text(sample, "test")
    try:
        await run_in_threadpool(mail.send, s, subject.replace("New lead", "TEST lead"), body)
    except Exception as e:
        return go("/admin/account", f"Saved, but the test email failed: {str(e)[:150]}", True)
    return go("/admin/account", f"Saved. A test email was sent to {s['alert_to']}.")


@router.post("/account/password")
async def password_save(request: Request):
    form, user = await request.form(), request.state.user
    new = str(form.get("new") or "")
    if not auth.check(user, str(form.get("old") or "")):
        return go("/admin/account", "The present password is wrong.", True)
    if len(new) < 10 or new != form.get("again"):
        return go("/admin/account", "The new password needs at least 10 characters, typed the same twice.", True)
    auth.set_password(user, new)
    return signed_in(go("/admin/account", "Password changed. Other devices are signed out."), user)
