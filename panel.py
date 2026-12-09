#!/usr/bin/env python3
"""Tunnelify Panel — free, open-source VLESS panel for 3x-ui servers.

Self-hosted web panel (Persian RTL first, English toggle) that manages
VLESS users on 3x-ui servers, with a clean-IP scanner. Stdlib only —
no pip packages, no external CDN/fonts (offline-first).

IMPORTANT: this is the free open-source panel. It is NOT Mori's
@tunnelifybot shop bot — same brand family, different product. The shop
bot sells subscriptions; this panel is a free tool anyone can self-host.

Modes:
  * Demo mode (default): fake servers + fake users, nothing touches the
    network. Safe to explore, and the default for tests.
  * Real mode: point config.json at your 3x-ui panels (host, panel URL,
    user, password/pass_file, inbound_id) and set "demo_mode": false.

Usage:
  python3 panel.py [--config config.json] [--port 8080] [--demo]
"""

import argparse
import hashlib
import http.cookiejar
import http.server
import json
import os
import re
import secrets
import socketserver
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid as uuidlib

import scanner

VERSION = "0.1.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
USERS_FILE = os.path.join(BASE_DIR, "users.json")

DEFAULT_CONFIG = {
    "demo_mode": True,
    "host": "127.0.0.1",
    "port": 8080,
    "servers": [],
    "admin_pass": {"salt": "", "hash": ""},
}

# Demo servers (never touch the network).
DEMO_SERVERS = [
    {"id": "sg", "name": "🇸🇬 سنگاپور (دمو)", "host": "sg.demo.tunnelify",
     "panel": "", "inbound_id": 1, "ready": True, "demo": True},
    {"id": "nl", "name": "🇳🇱 هلند (دمو)", "host": "nl.demo.tunnelify",
     "panel": "", "inbound_id": 1, "ready": True, "demo": True},
]

DEMO_REALITY = {
    "serverNames": ["www.google.com"],
    "publicKey": "k6Y_mfiCQYrvH_L4B1RBK8wQBOj4o0HBkeF8rkUXjDc",
    "shortIds": ["ee5cdd87"],
}
DEMO_PORTS = {"sg": 26881, "nl": 25979}

EMAIL_RE = re.compile(r"^[A-Za-z0-9._@-]{3,64}$")
TOKENS = set()
SCAN_CACHE = {"ts": 0, "results": []}
SCAN_CACHE_TTL = 60


# ---------------- config ----------------

def load_config(path):
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))  # deep copy
    if os.path.exists(path):
        with open(path) as f:
            user = json.load(f)
        if isinstance(user, dict):
            cfg.update({k: v for k, v in user.items()})
    return cfg


def save_config(path, cfg):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def hash_password(password, salt):
    return hashlib.sha256(f"{salt}:{password}".encode()).hexdigest()


def ensure_admin_password(cfg, cfg_path):
    """Real mode only: if no admin hash is set, generate a random admin
    password, print it ONCE, and save its salted hash to config.json."""
    if cfg.get("demo_mode"):
        return None
    ap = cfg.get("admin_pass") or {}
    if ap.get("hash"):
        return None
    password = secrets.token_urlsafe(12)
    salt = secrets.token_hex(8)
    cfg["admin_pass"] = {"salt": salt,
                         "hash": hash_password(password, salt)}
    save_config(cfg_path, cfg)
    print("=" * 60)
    print("Tunnelify Panel — admin password (shown ONCE, save it now):")
    print(f"    {password}")
    print("=" * 60, flush=True)
    return password


def check_admin_password(cfg, password):
    ap = cfg.get("admin_pass") or {}
    salt, want = ap.get("salt", ""), ap.get("hash", "")
    if not want:
        return False
    return secrets.compare_digest(hash_password(password, salt), want)


# ---------------- validation ----------------

def validate_user_input(email, gb, days):
    if not isinstance(email, str) or not EMAIL_RE.match(email):
        return "email must be 3-64 chars: letters, digits, . _ @ -"
    try:
        gb = int(gb)
    except (TypeError, ValueError):
        return "gb must be an integer (0 = unlimited)"
    if gb < 0 or gb > 10000:
        return "gb must be 0-10000"
    try:
        days = int(days)
    except (TypeError, ValueError):
        return "days must be an integer"
    if days < 1 or days > 3650:
        return "days must be 1-3650"
    return None


# ---------------- VLESS link ----------------

def reality_from_inbound(inbound):
    stream = inbound.get("streamSettings") or {}
    if isinstance(stream, str):
        try:
            stream = json.loads(stream)
        except ValueError:
            stream = {}
    return stream.get("realitySettings") or {}


def build_vless_link(client_uuid, host, port, reality, name):
    sni = (reality.get("serverNames") or ["www.microsoft.com"])[0]
    pbk = ((reality.get("settings") or {}).get("publicKey")
           or reality.get("publicKey") or "")
    sid = (reality.get("shortIds") or [""])[0]
    q = urllib.parse.urlencode([
        ("encryption", "none"),
        ("security", "reality"),
        ("sni", sni),
        ("fp", "chrome"),
        ("pbk", pbk),
        ("sid", sid),
        ("type", "tcp"),
        ("flow", "xtls-rprx-vision"),
    ])
    return (f"vless://{client_uuid}@{host}:{port}?{q}"
            f"#{urllib.parse.quote(name, safe='')}")


# ---------------- 3x-ui client ----------------

class XUIError(Exception):
    pass


class XUIClient:
    """Minimal 3x-ui v3.11 client (session + CSRF, /panel/api/*)."""

    def __init__(self, server):
        self.server = server
        self.base = server["panel"].rstrip("/")
        cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cj))
        self.csrf = None
        self.logged_in = False

    def _password(self):
        pf = self.server.get("pass_file")
        if pf:
            try:
                return open(pf).read().strip()
            except OSError:
                pass
        return self.server.get("password") or ""

    def login(self):
        with self.opener.open(f"{self.base}/", timeout=15) as r:
            page = r.read().decode("utf-8", "replace")
        m = re.search(r'<meta name="csrf-token" content="([^"]+)"', page)
        if not m:
            raise XUIError("csrf token not found on panel page")
        self.csrf = m.group(1)
        data = urllib.parse.urlencode({
            "username": self.server.get("user", ""),
            "password": self._password()}).encode()
        req = urllib.request.Request(f"{self.base}/login", data=data,
                                     method="POST")
        req.add_header("X-CSRF-Token", self.csrf)
        with self.opener.open(req, timeout=15) as r:
            res = json.loads(r.read())
        self.logged_in = bool(res.get("success"))
        if not self.logged_in:
            raise XUIError("panel login failed")
        return True

    def req(self, method, path, payload=None, _retry=True):
        if not self.logged_in:
            self.login()
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
        if self.csrf:
            headers["X-CSRF-Token"] = self.csrf
        req = urllib.request.Request(
            f"{self.base}/panel/api{path}", data=data, method=method,
            headers=headers)
        try:
            with self.opener.open(req, timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404) and _retry:
                self.logged_in = False
                return self.req(method, path, payload, _retry=False)
            raise XUIError(f"panel {method} {path} failed: HTTP {e.code}")

    def list_inbounds(self):
        res = self.req("GET", "/inbounds/list")
        return res.get("obj") or []

    def get_inbound(self):
        objs = self.list_inbounds()
        want = int(self.server.get("inbound_id") or 0)
        if want:
            for ib in objs:
                if ib.get("id") == want:
                    return ib
        for ib in objs:
            if ib.get("protocol") == "vless":
                return ib
        return objs[0] if objs else None

    def list_users(self):
        """Users of the VLESS inbound, merged with traffic stats."""
        ib = self.get_inbound()
        if not ib:
            return [], None
        settings = ib.get("settings") or {}
        if isinstance(settings, str):
            try:
                settings = json.loads(settings)
            except ValueError:
                settings = {}
        if not isinstance(settings, dict):
            settings = {}
        stats = {}
        for st in ib.get("clientStats") or []:
            stats[st.get("email")] = st
        users = []
        for c in settings.get("clients") or []:
            st = stats.get(c.get("email"), {})
            users.append({
                "email": c.get("email"),
                "uuid": c.get("id"),
                "enable": bool(c.get("enable", True)),
                "totalGB": int(c.get("totalGB") or 0),
                "up": int(st.get("up") or 0),
                "down": int(st.get("down") or 0),
                "expiryTime": int(c.get("expiryTime") or 0),
                "subId": c.get("subId") or "",
            })
        return users, ib

    def add_client(self, email, gb_bytes, days):
        ib = self.get_inbound()
        if not ib:
            raise XUIError("no VLESS inbound found")
        sub_id = uuidlib.uuid4().hex[:16]
        client = {
            "email": email, "enable": True,
            "totalGB": int(gb_bytes),
            "expiryTime": int((time.time() + days * 86400) * 1000),
            "flow": "xtls-rprx-vision", "limitIp": 1, "limitHwid": 0,
            "tgId": 0, "subId": sub_id,
        }
        res = self.req("POST", "/clients/add",
                       {"client": client, "inboundIds": [ib["id"]]})
        if not res.get("success"):
            raise XUIError(res.get("msg") or "clients/add failed")
        got = self.req("GET", f"/clients/get/{urllib.parse.quote(email)}")
        obj = got.get("obj") or {}
        client_uuid = (obj.get("client") or {}).get("uuid") or obj.get("uuid")
        if not client_uuid:
            raise XUIError("client created but uuid not returned")
        return client_uuid, sub_id

    def get_client(self, email):
        res = self.req("GET", f"/clients/get/{urllib.parse.quote(email)}")
        obj = res.get("obj") or {}
        return obj.get("client") or {}

    def update_client(self, inbound_id, client):
        """POST /clients/update with the COMPLETE client object —
        a partial body zeroes the other fields."""
        res = self.req("POST", "/clients/update",
                       {"client": client, "inboundIds": [inbound_id]})
        if not res.get("success"):
            raise XUIError(res.get("msg") or "clients/update failed")
        return True

    def delete_client(self, email):
        self.req("POST", f"/clients/del/{urllib.parse.quote(email)}", {})
        return True

    def reset_traffic(self, email):
        ib = self.get_inbound()
        if not ib:
            raise XUIError("no VLESS inbound found")
        try:
            self.req("POST",
                     f"/inbounds/{ib['id']}/resetClientTraffic/"
                     f"{urllib.parse.quote(email)}", {})
        except XUIError:
            # Older 3x-ui builds expose the unscoped path.
            self.req("POST",
                     f"/inbounds/resetClientTraffic/"
                     f"{urllib.parse.quote(email)}", {})
        return True


# ---------------- demo store ----------------

def _demo_uuid(email):
    return str(uuidlib.uuid5(uuidlib.NAMESPACE_DNS, f"tunnelify.{email}"))


def seed_demo_users():
    now_ms = int(time.time() * 1000)
    day = 86400 * 1000
    gb = 1024 ** 3
    return [
        {"email": "mori-demo", "uuid": _demo_uuid("mori-demo"),
         "server": "sg", "enable": True, "totalGB": 10 * gb,
         "up": 312 * 1024 ** 2, "down": 1840 * 1024 ** 2,
         "expiryTime": now_ms + 24 * day, "subId": "a1b2c3d4e5f60718"},
        {"email": "test-1", "uuid": _demo_uuid("test-1"),
         "server": "sg", "enable": True, "totalGB": 5 * gb,
         "up": 88 * 1024 ** 2, "down": 402 * 1024 ** 2,
         "expiryTime": now_ms + 12 * day, "subId": "b2c3d4e5f6071829"},
        {"email": "trial-x", "uuid": _demo_uuid("trial-x"),
         "server": "sg", "enable": True, "totalGB": 1 * gb,
         "up": 41 * 1024 ** 2, "down": 120 * 1024 ** 2,
         "expiryTime": now_ms + 2 * day, "subId": "c3d4e5f60718293a"},
        {"email": "family-1", "uuid": _demo_uuid("family-1"),
         "server": "nl", "enable": True, "totalGB": 20 * gb,
         "up": 900 * 1024 ** 2, "down": 5200 * 1024 ** 2,
         "expiryTime": now_ms + 58 * day, "subId": "d4e5f60718293a4b"},
        {"email": "vip-99", "uuid": _demo_uuid("vip-99"),
         "server": "nl", "enable": True, "totalGB": 0,
         "up": 2100 * 1024 ** 2, "down": 9800 * 1024 ** 2,
         "expiryTime": now_ms + 300 * day, "subId": "e5f60718293a4b5c"},
        {"email": "guest-7", "uuid": _demo_uuid("guest-7"),
         "server": "nl", "enable": False, "totalGB": 2 * gb,
         "up": 0, "down": 0,
         "expiryTime": now_ms - 3 * day, "subId": "f60718293a4b5c6d"},
    ]


def load_demo_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE) as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    return seed_demo_users()


def save_demo_users(users):
    tmp = USERS_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)
    os.replace(tmp, USERS_FILE)


# ---------------- panel state ----------------

class Panel:
    def __init__(self, cfg):
        self.cfg = cfg
        self.demo = bool(cfg.get("demo_mode"))
        self.clients = {}  # server id -> XUIClient (real mode)
        self.demo_users = load_demo_users() if self.demo else []

    def servers(self):
        if self.demo:
            return [dict(s) for s in DEMO_SERVERS]
        out = []
        for s in self.cfg.get("servers") or []:
            out.append({"id": s.get("id"), "name": s.get("name"),
                        "host": s.get("host"), "panel": s.get("panel"),
                        "user": s.get("user", ""),
                        "pass_file": s.get("pass_file", ""),
                        "password": s.get("password", ""),
                        "inbound_id": int(s.get("inbound_id") or 0),
                        "ready": bool(s.get("ready", True))})
        return out

    def find_server(self, sid):
        for s in self.servers():
            if s.get("id") == sid:
                return s
        return None

    def _client(self, server):
        c = self.clients.get(server["id"])
        if c is None:
            c = XUIClient(server)
            self.clients[server["id"]] = c
        return c

    def _demo_link(self, user):
        srv = user["server"]
        return build_vless_link(
            user["uuid"], next(s["host"] for s in DEMO_SERVERS
                               if s["id"] == srv),
            DEMO_PORTS.get(srv, 26881), DEMO_REALITY, user["email"])

    def list_users(self, server):
        if self.demo:
            users = [dict(u) for u in self.demo_users
                     if u["server"] == server["id"]]
            for u in users:
                u["link"] = self._demo_link(u)
            return users, None
        client = self._client(server)
        users, ib = client.list_users()
        reality = reality_from_inbound(ib) if ib else {}
        for u in users:
            u["server"] = server["id"]
            u["link"] = build_vless_link(
                u["uuid"], server["host"], ib.get("port", 0),
                reality, u["email"]) if u.get("uuid") else ""
        return users, ib

    def create_user(self, server, email, gb, days):
        if self.demo:
            if any(u["email"] == email and u["server"] == server["id"]
                   for u in self.demo_users):
                raise ValueError("user already exists")
            user = {
                "email": email, "uuid": _demo_uuid(email),
                "server": server["id"], "enable": True,
                "totalGB": int(gb) * 1024 ** 3,
                "up": 0, "down": 0,
                "expiryTime": int((time.time() + days * 86400) * 1000),
                "subId": uuidlib.uuid4().hex[:16],
            }
            self.demo_users.append(user)
            save_demo_users(self.demo_users)
            user = dict(user)
            user["link"] = self._demo_link(user)
            return user
        client = self._client(server)
        client_uuid, sub_id = client.add_client(
            email, int(gb) * 1024 ** 3, days)
        ib = client.get_inbound()
        reality = reality_from_inbound(ib) if ib else {}
        user = {"email": email, "uuid": client_uuid,
                "server": server["id"], "enable": True,
                "totalGB": int(gb) * 1024 ** 3, "up": 0, "down": 0,
                "expiryTime": int((time.time() + days * 86400) * 1000),
                "subId": sub_id}
        user["link"] = build_vless_link(
            client_uuid, server["host"], ib.get("port", 0),
            reality, email) if ib else ""
        return user

    def _demo_find(self, server_id, email):
        for u in self.demo_users:
            if u["email"] == email and u["server"] == server_id:
                return u
        return None

    def toggle_user(self, server, email):
        if self.demo:
            u = self._demo_find(server["id"], email)
            if not u:
                raise ValueError("user not found")
            u["enable"] = not u["enable"]
            save_demo_users(self.demo_users)
            u = dict(u)
            u["link"] = self._demo_link(u)
            return u
        client = self._client(server)
        ib = client.get_inbound()
        cur = client.get_client(email)
        if not cur:
            raise ValueError("user not found")
        cur["enable"] = not bool(cur.get("enable", True))
        client.update_client(ib["id"], cur)
        users, _ = self.list_users(server)
        for u in users:
            if u["email"] == email:
                return u
        raise ValueError("user not found")

    def extend_user(self, server, email, days):
        if self.demo:
            u = self._demo_find(server["id"], email)
            if not u:
                raise ValueError("user not found")
            base = max(int(u["expiryTime"] or 0), int(time.time() * 1000))
            u["expiryTime"] = base + int(days) * 86400 * 1000
            save_demo_users(self.demo_users)
            u = dict(u)
            u["link"] = self._demo_link(u)
            return u
        client = self._client(server)
        ib = client.get_inbound()
        cur = client.get_client(email)
        if not cur:
            raise ValueError("user not found")
        base = max(int(cur.get("expiryTime") or 0),
                   int(time.time() * 1000))
        cur["expiryTime"] = base + int(days) * 86400 * 1000
        client.update_client(ib["id"], cur)
        users, _ = self.list_users(server)
        for u in users:
            if u["email"] == email:
                return u
        raise ValueError("user not found")

    def delete_user(self, server, email):
        if self.demo:
            before = len(self.demo_users)
            self.demo_users = [
                u for u in self.demo_users
                if not (u["email"] == email
                        and u["server"] == server["id"])]
            if len(self.demo_users) == before:
                raise ValueError("user not found")
            save_demo_users(self.demo_users)
            return True
        return self._client(server).delete_client(email)

    def reset_user(self, server, email):
        if self.demo:
            u = self._demo_find(server["id"], email)
            if not u:
                raise ValueError("user not found")
            u["up"] = 0
            u["down"] = 0
            save_demo_users(self.demo_users)
            u = dict(u)
            u["link"] = self._demo_link(u)
            return u
        client = self._client(server)
        client.reset_traffic(email)
        users, _ = self.list_users(server)
        for u in users:
            if u["email"] == email:
                return u
        raise ValueError("user not found")

    def status(self):
        servers_out = []
        tot_users = tot_up = tot_down = 0
        for s in self.servers():
            entry = {"id": s["id"], "name": s["name"], "host": s["host"],
                     "ready": s.get("ready", True), "users": 0,
                     "up": 0, "down": 0}
            try:
                users, _ = self.list_users(s)
                entry["users"] = len(users)
                entry["up"] = sum(u.get("up", 0) for u in users)
                entry["down"] = sum(u.get("down", 0) for u in users)
            except Exception as e:  # panel unreachable etc.
                entry["ready"] = False
                entry["error"] = str(e)
            tot_users += entry["users"]
            tot_up += entry["up"]
            tot_down += entry["down"]
            servers_out.append(entry)
        return {"demo": self.demo, "version": VERSION,
                "servers": servers_out,
                "totals": {"users": tot_users, "up": tot_up,
                           "down": tot_down}}

    def public_config(self):
        return {
            "version": VERSION,
            "demo": self.demo,
            "auth_required": (not self.demo
                              and bool((self.cfg.get("admin_pass") or {})
                                       .get("hash"))),
            "servers": [{"id": s["id"], "name": s["name"],
                         "host": s["host"], "ready": s.get("ready", True)}
                        for s in self.servers()],
        }

    def add_server(self, data):
        name = (data.get("name") or "").strip()
        host = (data.get("host") or "").strip()
        panel_url = (data.get("panel") or "").strip()
        if not name or not host or not panel_url:
            raise ValueError("name, host and panel are required")
        sid = re.sub(r"[^a-z0-9-]", "-",
                     name.lower().replace(" ", "-"))[:32] or "srv"
        base_id, n = sid, 2
        existing = {s.get("id") for s in self.cfg.get("servers") or []}
        while sid in existing:
            sid = f"{base_id}-{n}"
            n += 1
        server = {
            "id": sid, "name": name, "host": host, "panel": panel_url,
            "user": data.get("user", ""), "password": "",
            "pass_file": data.get("pass_file", ""),
            "inbound_id": int(data.get("inbound_id") or 0),
            "ready": False,
        }
        if data.get("password"):
            server["password"] = data["password"]
        self.cfg.setdefault("servers", []).append(server)
        return server


# ---------------- HTTP server ----------------

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}


class Handler(http.server.BaseHTTPRequestHandler):
    panel = None       # set by make_server()
    cfg_path = "config.json"

    def log_message(self, fmt, *args):  # quiet
        pass

    # -- helpers --
    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw)
        except ValueError:
            raise ValueError("invalid JSON body")
        return data if isinstance(data, dict) else {}

    def auth_ok(self):
        if self.panel.demo:
            return True
        token = self.headers.get("X-Admin-Token", "")
        if token and token in TOKENS:
            return True
        cookie = self.headers.get("Cookie", "")
        m = re.search(r"tp_token=([A-Za-z0-9_-]+)", cookie)
        return bool(m and m.group(1) in TOKENS)

    def serve_static(self, rel):
        rel = rel.lstrip("/")
        if not rel:
            rel = "index.html"
        path = os.path.normpath(os.path.join(STATIC_DIR, rel))
        if not path.startswith(STATIC_DIR) or not os.path.isfile(path):
            self.send_json(404, {"error": "not found"})
            return
        ext = os.path.splitext(path)[1].lower()
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type",
                         CONTENT_TYPES.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # -- routing --
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if path == "/" or path.startswith("/static/"):
                if path == "/":
                    rel = "index.html"
                else:
                    rel = path[len("/static/"):]
                self.serve_static(rel)
            elif path == "/api/config":
                self.send_json(200, self.panel.public_config())
            elif path == "/api/status":
                if not self.auth_ok():
                    self.send_json(401, {"error": "login required"})
                    return
                self.send_json(200, self.panel.status())
            elif path == "/api/users":
                if not self.auth_ok():
                    self.send_json(401, {"error": "login required"})
                    return
                sid = (query.get("server") or [""])[0]
                server = self.panel.find_server(sid)
                if not server:
                    self.send_json(400, {"error": "unknown server"})
                    return
                users, _ = self.panel.list_users(server)
                self.send_json(200, {"server": sid, "users": users})
            elif path == "/api/scan":
                if not self.auth_ok():
                    self.send_json(401, {"error": "login required"})
                    return
                now = time.time()
                if now - SCAN_CACHE["ts"] < SCAN_CACHE_TTL:
                    self.send_json(200, {"results": SCAN_CACHE["results"],
                                         "cached": True})
                    return
                results = scanner.scan()
                SCAN_CACHE.update({"ts": now, "results": results})
                self.send_json(200, {"results": results, "cached": False})
            else:
                self.send_json(404, {"error": "not found"})
        except ValueError as e:
            self.send_json(400, {"error": str(e)})
        except Exception as e:
            self.send_json(500, {"error": str(e)})

    def _user_action(self, path, body, action):
        # path: /api/users/{email}/{action}
        parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
        if len(parts) != 4 or parts[0] != "api" or parts[1] != "users":
            return None
        email, act = parts[2], parts[3]
        if act != action:
            return None
        server = self.panel.find_server(body.get("server") or "")
        if not server:
            self.send_json(400, {"error": "unknown server"})
            return True
        try:
            if action == "toggle":
                user = self.panel.toggle_user(server, email)
            elif action == "extend":
                days = int(body.get("days") or 0)
                if days < 1 or days > 3650:
                    self.send_json(400, {"error": "days must be 1-3650"})
                    return True
                user = self.panel.extend_user(server, email, days)
            elif action == "reset":
                user = self.panel.reset_user(server, email)
            else:
                return None
        except ValueError as e:
            self.send_json(400, {"error": str(e)})
            return True
        except Exception as e:
            self.send_json(500, {"error": str(e)})
            return True
        self.send_json(200, {"user": user})
        return True

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self.read_json()
        except ValueError as e:
            self.send_json(400, {"error": str(e)})
            return
        try:
            if path == "/api/login":
                if self.panel.demo:
                    self.send_json(200, {"token": "demo", "demo": True})
                    return
                if check_admin_password(self.panel.cfg,
                                        body.get("password") or ""):
                    token = secrets.token_urlsafe(32)
                    TOKENS.add(token)
                    self.send_response(200)
                    self.send_header(
                        "Set-Cookie",
                        f"tp_token={token}; HttpOnly; Path=/; SameSite=Lax")
                    self.send_header("Content-Type",
                                     "application/json; charset=utf-8")
                    payload = json.dumps({"token": token}).encode()
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                else:
                    self.send_json(401, {"error": "wrong password"})
                return
            if not self.auth_ok():
                self.send_json(401, {"error": "login required"})
                return
            if path == "/api/users":
                err = validate_user_input(body.get("email"),
                                          body.get("gb", 0),
                                          body.get("days", 30))
                if err:
                    self.send_json(400, {"error": err})
                    return
                server = self.panel.find_server(body.get("server") or "")
                if not server:
                    self.send_json(400, {"error": "unknown server"})
                    return
                try:
                    user = self.panel.create_user(
                        server, body["email"],
                        int(body.get("gb", 0)), int(body.get("days", 30)))
                except ValueError as e:
                    self.send_json(400, {"error": str(e)})
                    return
                except Exception as e:
                    self.send_json(500, {"error": str(e)})
                    return
                self.send_json(201, {"user": user})
                return
            if path == "/api/servers":
                try:
                    server = self.panel.add_server(body)
                except ValueError as e:
                    self.send_json(400, {"error": str(e)})
                    return
                save_config(self.cfg_path, self.panel.cfg)
                out = {k: v for k, v in server.items()
                       if k != "password"}
                self.send_json(201, {"server": out,
                                     "note": "server saved; switch off "
                                             "demo mode and restart to "
                                             "connect it"})
                return
            for action in ("toggle", "extend", "reset"):
                if self._user_action(path, body, action):
                    return
            self.send_json(404, {"error": "not found"})
        except Exception as e:
            self.send_json(500, {"error": str(e)})

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        try:
            if not self.auth_ok():
                self.send_json(401, {"error": "login required"})
                return
            parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
            if len(parts) == 3 and parts[0] == "api" and parts[1] == "users":
                email = parts[2]
                sid = (query.get("server") or [""])[0]
                server = self.panel.find_server(sid)
                if not server:
                    self.send_json(400, {"error": "unknown server"})
                    return
                try:
                    self.panel.delete_user(server, email)
                except ValueError as e:
                    self.send_json(400, {"error": str(e)})
                    return
                except Exception as e:
                    self.send_json(500, {"error": str(e)})
                    return
                self.send_json(200, {"ok": True})
                return
            self.send_json(404, {"error": "not found"})
        except Exception as e:
            self.send_json(500, {"error": str(e)})


def make_server(cfg, cfg_path, host, port):
    panel = Panel(cfg)
    handler_cls = type("BoundHandler", (Handler,), {})
    handler_cls.panel = panel
    handler_cls.cfg_path = cfg_path
    httpd = socketserver.ThreadingTCPServer((host, port), handler_cls)
    httpd.daemon_threads = True
    return httpd, panel


def main(argv=None):
    ap = argparse.ArgumentParser(description="Tunnelify Panel")
    ap.add_argument("--config", default=os.path.join(BASE_DIR, "config.json"))
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--host", default=None)
    ap.add_argument("--demo", action="store_true",
                    help="force demo mode (fake data, no network)")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    if args.demo:
        cfg["demo_mode"] = True
    if args.port:
        cfg["port"] = args.port
    if args.host:
        cfg["host"] = args.host
    ensure_admin_password(cfg, args.config)

    httpd, panel = make_server(cfg, args.config,
                               cfg.get("host", "127.0.0.1"),
                               int(cfg.get("port", 8080)))
    print(f"Tunnelify Panel v{VERSION} — "
          f"{'DEMO mode (fake data)' if panel.demo else 'REAL mode'}")
    print(f"Open http://{cfg.get('host')}:{cfg.get('port')} "
          f"in your browser", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nTunnelify Panel stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
