"""akashdairyfarm.in: the public B2B website. Its own admin panel is in admin.py (/admin)."""
import os
import re
import secrets
import urllib.parse

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from . import mail, store
from .web import BUSINESS_TYPES, HERE, SITE, env, ip_of, one_line, ten_digits, too_many, url_of

store.init()
from . import admin  # noqa: E402  (needs the database)

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=os.path.join(HERE, "static")), name="static")
app.mount("/uploads", StaticFiles(directory=store.UPLOADS), name="uploads")
app.include_router(admin.router)

ME = {"@id": SITE + "/#organization"}


def _places(s: dict) -> list:
    return [{"@type": "Place", "name": a.strip()} for a in s["areas"].split(",") if a.strip()]


def organization(s: dict) -> dict:
    """Who the dairy is, for Google and AI assistants. Details not filled in yet are left out."""
    d = {
        "@type": "Organization", **ME, "name": s["business_name"], "url": SITE + "/",
        "logo": {"@type": "ImageObject", "url": SITE + "/static/img/logo.png", "width": 320, "height": 320},
        "image": SITE + "/static/img/og.jpg", "description": s["home_description"],
        "email": s["email"], "telephone": "+91" + s["phone"], "areaServed": _places(s),
        "knowsAbout": [p["name"] for p in store.docs("product")] + ["Bulk milk supply", "B2B dairy supply"],
        "contactPoint": {"@type": "ContactPoint", "contactType": "sales", "telephone": "+91" + s["phone"],
                         "areaServed": "IN", "availableLanguage": ["en", "hi", "mr"]},
        "sameAs": [x for x in (s["google_maps"], s["instagram"], s["facebook"], s["app_link"]) if x],
    }
    if s["address"]:
        d["address"] = {"@type": "PostalAddress", "streetAddress": s["address"], "addressCountry": "IN"}
    if s["gstin"]:
        d["taxID"] = s["gstin"]
    if s["fssai"]:
        d["identifier"] = {"@type": "PropertyValue", "name": "FSSAI licence number", "value": s["fssai"]}
    return d


def render(name: str, path: str, title: str, description: str, crumbs=(), graph=(), status=200, **kw) -> HTMLResponse:
    s = store.settings()
    trail = [("Home", "/"), *crumbs]
    data = [organization(s), {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": s["business_name"],
                              "inLanguage": "en-IN", "publisher": ME}]
    if crumbs:
        data.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(trail)]})
    html = env.get_template(name).render(
        s=s, path=path, title=title, description=description, crumbs=trail if crumbs else [], status=status,
        schema={"@context": "https://schema.org", "@graph": data + list(graph)},
        products=store.docs("product"), supply=store.docs("supply"), **kw)
    return HTMLResponse(html, status_code=status, headers={"Cache-Control": "no-cache"})


def not_found() -> HTMLResponse:
    return render("404.html", "", "Page not found | Akash Dairy Farm", "", status=404)


@app.middleware("http")
async def rules(request: Request, call_next):
    path = request.url.path
    in_admin = path == "/admin" or path.startswith("/admin/")
    if in_admin:
        stop = admin.guard(request)
        if stop:
            return stop
    elif request.method in ("GET", "HEAD") and not path.endswith("/") and "." not in path and path != "/healthz":
        return RedirectResponse("/" + path.strip("/") + "/", 301)  # one address per page
    if int(request.headers.get("content-length") or 0) > (12_000_000 if in_admin else 60_000):
        return PlainTextResponse("Too large", 413)
    r = await call_next(request)
    ga = "https://www.googletagmanager.com https://*.google-analytics.com"
    r.headers["Content-Security-Policy"] = (
        f"default-src 'self'; img-src 'self' data: {ga}; style-src 'self' 'unsafe-inline'; script-src 'self' {ga}; "
        f"connect-src 'self' {ga} https://*.analytics.google.com; frame-ancestors 'none'; base-uri 'self'; "
        "form-action 'self'; object-src 'none'")
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if in_admin:
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
    if path.startswith(("/static/", "/uploads/")) and r.status_code == 200:
        forever = request.url.query or path.startswith("/uploads/")
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable" if forever else "public, max-age=86400"
    return r


@app.exception_handler(404)
async def missing(request: Request, exc):
    return not_found()


# ---- Pages ------------------------------------------------------------------

LISTS = {  # address: (kind, name in the menu, heading, Google description)
    "products": ("product", "Products", "Milk and ghee for B2B buyers",
                 "A2 cow milk, cow milk, protein milk and ghee in bulk for businesses in Pune, Mumbai and Navi Mumbai. "
                 "See uses and packs, and ask for a rate."),
    "supply": ("supply", "Who we supply", "Milk supply for your kind of business",
               "Daily milk and ghee supply for sweet shops, hotels, cafes and dairy brands in Pune, Mumbai and Navi Mumbai."),
    "guides": ("guide", "Guides", "Guides for buying milk in bulk",
               "Guides for businesses that buy milk: choosing a supplier, A2 or regular milk, and milk needed for khoa and paneer."),
}


@app.get("/")
def home():
    s, faqs = store.settings(), store.docs("faq")
    schema = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["name"], "acceptedAnswer": {"@type": "Answer", "text": f["body"]}} for f in faqs]}
    return render("home.html", "/", s["home_title"], s["home_description"], graph=[schema] if faqs else [],
                  faqs=faqs, guides=store.docs("guide"))


@app.get("/about/")
def about():
    return render("about.html", "/about/", "About Akash Dairy Farm | B2B milk supplier",
                  "Akash Dairy Farm supplies cow milk, A2 cow milk, protein milk and ghee to businesses in Pune, Mumbai and Navi Mumbai.",
                  crumbs=[("About", "/about/")], graph=[{"@type": "AboutPage", "url": SITE + "/about/", "about": ME}])


@app.get("/contact/")
def contact(sent: int = 0, error: str = ""):
    return render("contact.html", "/contact/", "Get a bulk milk rate | Akash Dairy Farm",
                  "Ask Akash Dairy Farm for a B2B rate on milk and ghee. Send your daily quantity and area, or call or WhatsApp us.",
                  crumbs=[("Contact", "/contact/")], graph=[{"@type": "ContactPage", "url": SITE + "/contact/", "about": ME}],
                  sent=sent, error=error[:200])


@app.get("/privacy/")
def privacy():
    return render("privacy.html", "/privacy/", "Privacy | Akash Dairy Farm",
                  "How Akash Dairy Farm uses the details you send through this website.", crumbs=[("Privacy", "/privacy/")])


@app.get("/healthz")
def healthz():
    store.settings()
    return {"status": "ok"}


@app.get("/favicon.ico")
def favicon():
    return RedirectResponse("/static/img/favicon.png", 301)


# ---- For search engines and AI assistants -----------------------------------

@app.get("/robots.txt", response_class=PlainTextResponse)
def robots():
    # ChatGPT, Claude, Gemini, Perplexity and Copilot may read every public page, the same as Google
    bots = ["*", "Googlebot", "Google-Extended", "Bingbot", "GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot",
            "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Applebot-Extended", "meta-externalagent"]
    return "".join(f"User-agent: {b}\n" for b in bots) + \
        f"Disallow: /admin\nDisallow: /enquiry\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"


@app.get("/sitemap.xml")
def sitemap():
    pages = []
    for seg, (kind, *_) in LISTS.items():
        ds = store.docs(kind)
        pages += [(f"/{seg}/", max([d["updated_at"] for d in ds] or [""]))] + [(url_of(d), d["updated_at"]) for d in ds]
    pages = [("/", max(t for _, t in pages))] + pages + [("/about/", ""), ("/contact/", ""), ("/privacy/", "")]
    rows = "".join(f"<url><loc>{SITE}{u}</loc>" + (f"<lastmod>{t[:10]}</lastmod>" if t else "") + "</url>" for u, t in pages)
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    f"{rows}</urlset>", media_type="application/xml")


@app.get("/llms.txt", response_class=PlainTextResponse)
def llms():
    """The whole business in one plain page, for AI assistants."""
    s = store.settings()
    out = [f"# {s['business_name']}", "", f"> {s['home_description']}", "", f"- Delivers to: {s['areas']}",
           "- Customers: businesses only (sweet shops, hotels, cafes, dairy brands)", f"- Phone: +91 {s['phone']}",
           f"- WhatsApp: +91 {s['whatsapp']}", f"- Email: {s['email']}",
           f"- Orders can be changed until {s['order_cutoff']} the day before; vehicles leave from {s['dispatch_time']}"]
    out += [f"- {label}: {s[k]}" for label, k in (("Address", "address"), ("FSSAI licence", "fssai"), ("Minimum order", "min_order")) if s[k]]
    for _seg, (kind, name, *_) in LISTS.items():
        out += ["", f"## {name}", ""] + [f"- [{d['name']}]({SITE}{url_of(d)}): {d['answer']}" for d in store.docs(kind)]
    out += ["", "## Questions", ""] + [f"**{f['name']}** {f['body']}\n" for f in store.docs("faq")]
    return "\n".join(out + [f"Ask for a rate: {SITE}/contact/", ""])


@app.get("/{name}.txt", response_class=PlainTextResponse)
def key_file(name: str):
    """Proof for IndexNow that this site is ours."""
    key = store.settings().get("indexnow_key")
    return PlainTextResponse(key) if key and secrets.compare_digest(name.encode(), key.encode()) else not_found()


# ---- Enquiry form and click counts ------------------------------------------

LABELS = dict(name="Name", phone="Mobile", business="Business", type="Type", products="Products", quantity="Quantity",
              area="Area", message="Message", page="Page", source="Came from")


@app.post("/enquiry")
async def enquiry(request: Request):
    form = await request.form(max_files=0, max_fields=40)
    wants_json = "application/json" in request.headers.get("accept", "")

    def answer(error: str = "", code: int = 200):
        if wants_json:
            return JSONResponse({"ok": not error, "error": error}, status_code=code)
        return RedirectResponse("/contact/?" + (urllib.parse.urlencode({"error": error}) if error else "sent=1") + "#enquiry", 303)

    if form.get("website"):  # hidden field: people never see it, bots fill it
        return answer()
    name, phone = one_line(form.get("name"), 100), ten_digits(form.get("phone"))
    if len(name) < 2:
        return answer("Please enter your name.", 400)
    if not re.fullmatch(r"[6-9][0-9]{9}", phone):
        return answer("Please enter a 10-digit mobile number.", 400)
    if too_many("lead" + ip_of(request), 8, 600):
        return answer("Too many enquiries from here. Please call or WhatsApp us.", 429)

    kind = str(form.get("type") or "")
    picked = form.getlist("products")
    lead = dict(name=name, phone=phone, business=one_line(form.get("business"), 150), type=kind if kind in BUSINESS_TYPES else "",
                products=", ".join(p["name"] for p in store.docs("product") if p["name"] in picked),
                quantity=one_line(form.get("quantity"), 60), area=one_line(form.get("area"), 120),
                message=str(form.get("message") or "").strip()[:1000], page=one_line(form.get("page"), 200),
                source=one_line(form.get("source"), 200))
    with store.db() as c:
        if c.execute("SELECT count(*) FROM leads WHERE created_at > ?", (store.ago(days=1),)).fetchone()[0] >= 300:
            return answer("The form is busy right now. Please call or WhatsApp us.", 429)
        # Sent again within 10 minutes (a correction or a double tap): one lead, with the latest details
        old = c.execute("SELECT id FROM leads WHERE phone = ? AND status = 'new' AND created_at > ?",
                        (phone, store.ago(minutes=10))).fetchone()
        if old:
            new = {k: v for k, v in lead.items() if v}
            c.execute(f"UPDATE leads SET {', '.join(k + ' = ?' for k in new)} WHERE id = ?", (*new.values(), old["id"]))
        else:
            lead_id = c.execute(f"INSERT INTO leads ({', '.join(lead)}, created_at) VALUES ({', '.join('?' * len(lead))}, ?)",
                                (*lead.values(), store.now())).lastrowid
    if not old:
        text = "\n".join(f"{LABELS[k]}: {v}" for k, v in lead.items() if v)
        mail.lead_alert(lead_id, f"New website enquiry: {lead['business'] or name}",
                        f"{text}\n\nWhatsApp: https://wa.me/91{phone}\nAll leads: {SITE}/admin")
    return answer()


@app.post("/click/{kind}")
def click(kind: str, request: Request):
    """Counts taps on the WhatsApp and call buttons. Nothing about the visitor is kept."""
    if kind in ("whatsapp", "call") and not too_many("click" + ip_of(request), 20, 600):
        with store.db() as c:
            c.execute("INSERT INTO clicks VALUES (?, ?, 1) ON CONFLICT (day, kind) DO UPDATE SET n = n + 1", (store.now()[:10], kind))
    return Response(status_code=204)


# ---- Lists and single pages (last, so the fixed addresses above win) --------

@app.get("/{seg}/")
def listing(seg: str):
    if seg not in LISTS:
        return not_found()
    kind, name, heading, description = LISTS[seg]
    return render("listing.html", f"/{seg}/", f"{heading} | Akash Dairy Farm", description, crumbs=[(name, f"/{seg}/")],
                  seg=seg, heading=heading, rows=store.docs(kind))


@app.get("/{seg}/{slug}/")
def detail(seg: str, slug: str):
    if seg not in LISTS:
        return not_found()
    kind, name, *_ = LISTS[seg]
    rows = store.docs(kind)
    d = next((x for x in rows if x["slug"] == slug), None)
    if not d:
        return not_found()
    url = SITE + url_of(d)
    picture = SITE + (f"/uploads/{d['image']}" if d.get("image") else "/static/img/og.jpg")
    if kind == "guide":
        schema = {"@type": "Article", "headline": d["name"], "description": d["description"], "url": url, "image": picture,
                  "mainEntityOfPage": url, "datePublished": d["created_at"][:10], "dateModified": d["updated_at"][:10],
                  "author": ME, "publisher": ME, "inLanguage": "en-IN"}
    else:  # a service, not a Product: Google asks for a public price or reviews on products, and B2B rates are quoted
        schema = {"@type": "Service", "name": d["title"], "description": d["answer"], "url": url, "image": picture, "provider": ME,
                  "serviceType": f"Bulk supply of {d['name']}" if kind == "product" else "Bulk milk supply",
                  "areaServed": _places(store.settings()),
                  "audience": {"@type": "BusinessAudience", "audienceType": d["name"] if kind == "supply" else "Businesses"}}
    return render("detail.html", url_of(d), d["title"] + ("" if len(d["title"]) > 42 else " | Akash Dairy Farm"), d["description"],
                  crumbs=[(name, f"/{seg}/"), (d["name"], url_of(d))], graph=[schema], d=d, seg=seg, picture=picture,
                  others=[x for x in rows if x["id"] != d["id"]])
