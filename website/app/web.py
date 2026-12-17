"""Things shared by the public pages and the admin panel."""
import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.parse
import urllib.request

import markdown
from fastapi import Request
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from . import store

HERE = os.path.dirname(__file__)
SITE = os.environ.get("WEBSITE_URL", "https://akashdairyfarm.in").rstrip("/")
SECURE = SITE.startswith("https")
PATHS = {"product": "/products/", "supply": "/supply/", "guide": "/guides/"}
BUSINESS_TYPES = ["Sweet shop / mithai", "Hotel / restaurant", "Cafe / tea shop", "Dairy brand / home delivery",
                  "Grocery / organic store", "Caterer / canteen", "Gym / health food", "Distributor", "Other"]


def url_of(d: dict) -> str:
    return f"{PATHS[d['kind']]}{d['slug']}/"


def static(name: str) -> str:
    """Address of a static file; changes when the file changes, so browsers can keep it for a year."""
    with open(os.path.join(HERE, "static", name), "rb") as f:
        return f"/static/{name}?v={hashlib.md5(f.read()).hexdigest()[:8]}"


def _pairs(text: str) -> list:
    """'500 ml pouch | Cafes' per line -> [('500 ml pouch', 'Cafes')]"""
    return [tuple(x.strip() for x in (line + "|").split("|")[:2]) for line in (text or "").splitlines() if line.strip()]


def _md(text: str) -> Markup:
    html = markdown.markdown(text or "", extensions=["tables", "sane_lists"])
    return Markup(html.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>"))


env = Environment(loader=FileSystemLoader(os.path.join(HERE, "templates")),
                  autoescape=select_autoescape(["html", "svg"]), trim_blocks=True, lstrip_blocks=True)
env.filters.update(
    md=_md, pairs=_pairs,
    jsonld=lambda d: Markup(json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")),
    lines=lambda t: [x.strip() for x in (t or "").splitlines() if x.strip()],
    phone=lambda p: f"{p[:5]} {p[5:]}" if len(p or "") == 10 else p,
    day=lambda t: time.strftime("%d %b %Y", time.strptime(t[:10], "%Y-%m-%d")).lstrip("0"))
env.globals.update(SITE=SITE, static=static, url_of=url_of, BUSINESS_TYPES=BUSINESS_TYPES)


# ---- Visitors ---------------------------------------------------------------

_hits = {}


def ip_of(request: Request) -> str:
    # Nginx sets X-Real-IP itself, so a visitor cannot fake it
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "")


def too_many(key: str, limit: int, seconds: int) -> bool:
    now = time.time()
    if len(_hits) > 5000:
        _hits.clear()
    _hits[key] = [t for t in _hits.get(key, []) if now - t < seconds] + [now]
    return len(_hits[key]) > limit


def one_line(value, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


def ten_digits(value) -> str:
    """Mobile number without spaces, 0 or +91 in front."""
    return re.sub(r"^(0|91|0091)(?=[0-9]{10}$)", "", re.sub(r"[^0-9]", "", str(value or "")))


# ---- IndexNow: tells Bing (which Copilot and others use) that a page changed ----

def indexnow_key() -> str:
    key = store.settings().get("indexnow_key")
    if not key:
        key = secrets.token_hex(16)
        store.save_settings({"indexnow_key": key})
    return key


def tell_search_engines(paths: list) -> None:
    if os.environ.get("WEBSITE_INDEXNOW") != "1":
        return
    key = indexnow_key()
    body = json.dumps({"host": urllib.parse.urlsplit(SITE).netloc, "key": key, "keyLocation": f"{SITE}/{key}.txt",
                       "urlList": [SITE + p for p in paths]}).encode()

    def run():
        try:
            urllib.request.urlopen(urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={
                "Content-Type": "application/json; charset=utf-8"}), timeout=15).close()
        except Exception:
            pass  # only a hint to search engines; the sitemap still lists the page

    threading.Thread(target=run, daemon=True).start()
