"""Login of the website admin panel. Separate from the ERP logins."""
import hashlib
import hmac
import os
import secrets
import time

from . import store

COOKIE = "website_admin"
MAX_AGE = 14 * 24 * 3600
_fails = {}


def secret() -> bytes:
    """WEBSITE_SECRET, or a random key kept next to the database."""
    if os.environ.get("WEBSITE_SECRET"):
        return os.environ["WEBSITE_SECRET"].encode()
    path = os.path.join(store.DATA_DIR, ".secret_key")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
        os.chmod(path, 0o600)
    with open(path) as f:
        return f.read().strip().encode()


def hash_password(password: str, salt: bytes = b"") -> str:
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + "$" + hashlib.scrypt(password.encode(), salt=salt, n=2 ** 14, r=8, p=1).hex()


def set_password(username: str, password: str) -> None:
    """Create or change a login. Raising the version signs out every open session."""
    with store.db() as c:
        c.execute("INSERT INTO admins (username, password) VALUES (?, ?) ON CONFLICT (username) "
                  "DO UPDATE SET password = excluded.password, version = version + 1", (username, hash_password(password)))


def _admin(username: str):
    with store.db() as c:
        return c.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()


def check(username: str, password: str) -> bool:
    row = _admin(username)
    saved = row["password"] if row else hash_password("x")  # same work for unknown names
    ok = hmac.compare_digest(hash_password(password, bytes.fromhex(saved.split("$")[0])), saved)
    return bool(row) and ok


def locked(ip: str) -> bool:
    _fails[ip] = [t for t in _fails.get(ip, []) if time.time() - t < 900]
    return len(_fails[ip]) >= 8


def failed(ip: str) -> None:
    if len(_fails) > 5000:
        _fails.clear()
    _fails.setdefault(ip, []).append(time.time())


def _sign(text: str) -> str:
    return hmac.new(secret(), text.encode(), hashlib.sha256).hexdigest()


def make_cookie(username: str) -> str:
    text = f"{username.encode().hex()}.{_admin(username)['version']}.{int(time.time()) + MAX_AGE}"
    return f"{text}.{_sign(text)}"


def user_of(cookie: str):
    try:
        name, version, until, sig = (cookie or "").split(".")
        if not hmac.compare_digest(sig, _sign(f"{name}.{version}.{until}")) or int(until) < time.time():
            return None
        username = bytes.fromhex(name).decode()
    except ValueError:
        return None
    row = _admin(username)
    return username if row and row["version"] == int(version) else None
