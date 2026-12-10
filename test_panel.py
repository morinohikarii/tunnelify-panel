#!/usr/bin/env python3
"""Unit tests for Tunnelify Panel. Stdlib only, no network to real servers.

Run:  python3 test_panel.py
"""

import http.server
import json
import os
import socket
import socketserver
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import panel
import scanner
from panel import (Panel, XUIClient, build_vless_link, load_config,
                   reality_from_inbound, validate_user_input)


def http_get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.status, r.read()


def http_json(url, method="GET", data=None, headers=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method,
                                 headers=headers or {})
    if body:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status, json.loads(r.read())


class TestVlessLink(unittest.TestCase):
    def test_exact_uri(self):
        reality = {
            "serverNames": ["www.google.com"],
            "publicKey": "k6Y_mfiCQYrvH_L4B1RBK8wQBOj4o0HBkeF8rkUXjDc",
            "shortIds": ["ee5cdd87"],
        }
        link = build_vless_link(
            "11111111-2222-4333-8444-555555555555",
            "sg.example.com", 26881, reality, "mori-1")
        self.assertEqual(
            link,
            "vless://11111111-2222-4333-8444-555555555555@sg.example.com:26881"
            "?encryption=none&security=reality&sni=www.google.com"
            "&fp=chrome&pbk=k6Y_mfiCQYrvH_L4B1RBK8wQBOj4o0HBkeF8rkUXjDc"
            "&sid=ee5cdd87&type=tcp&flow=xtls-rprx-vision#mori-1")

    def test_name_quoted(self):
        link = build_vless_link("aaaaaaaa-1111-4222-8333-444444444444",
                                "h", 1, {}, "my user@x")
        self.assertTrue(link.endswith("#my%20user%40x"))

    def test_reality_defaults(self):
        link = build_vless_link("aaaaaaaa-1111-4222-8333-444444444444",
                                "h", 443, {}, "u")
        self.assertIn("sni=www.microsoft.com", link)
        self.assertIn("pbk=&sid=", link)

    def test_reality_from_json_string(self):
        inbound = {"streamSettings": json.dumps({
            "realitySettings": {"serverNames": ["example.com"],
                                "publicKey": "pk",
                                "shortIds": ["s1"]}})}
        self.assertEqual(reality_from_inbound(inbound)["publicKey"], "pk")


class TestValidation(unittest.TestCase):
    def test_good(self):
        self.assertIsNone(validate_user_input("mori-1", 10, 30))
        self.assertIsNone(validate_user_input("a@b.c", 0, 3650))

    def test_bad_email(self):
        for bad in ("a", "bad email!", "x" * 65, "", None, "a/b"):
            self.assertIsNotNone(validate_user_input(bad, 10, 30), bad)

    def test_bad_gb(self):
        for bad in (-1, 10001, "abc", None):
            self.assertIsNotNone(validate_user_input("ok-1", bad, 30), bad)

    def test_bad_days(self):
        for bad in (0, 3651, "x", None):
            self.assertIsNotNone(validate_user_input("ok-1", 10, bad), bad)


class TestConfig(unittest.TestCase):
    def test_defaults_missing_file(self):
        cfg = load_config("/tmp/does-not-exist-tp-config.json")
        self.assertTrue(cfg["demo_mode"])
        self.assertEqual(cfg["port"], 8080)
        self.assertEqual(cfg["host"], "127.0.0.1")
        self.assertEqual(cfg["servers"], [])

    def test_overrides(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json",
                                        delete=False) as f:
            json.dump({"port": 9999, "demo_mode": False}, f)
            path = f.name
        try:
            cfg = load_config(path)
            self.assertEqual(cfg["port"], 9999)
            self.assertFalse(cfg["demo_mode"])
            self.assertEqual(cfg["host"], "127.0.0.1")  # default kept
        finally:
            os.remove(path)


class TestScanner(unittest.TestCase):
    def test_measure_ok(self):
        class FakeSock:
            def __enter__(self): return self
            def __exit__(self, *a): pass
        with mock.patch.object(socket, "create_connection",
                               return_value=FakeSock()):
            ms = scanner.measure("1.2.3.4")
        self.assertIsInstance(ms, float)
        self.assertGreaterEqual(ms, 0)

    def test_measure_fail(self):
        with mock.patch.object(socket, "create_connection",
                               side_effect=OSError("no route")):
            self.assertIsNone(scanner.measure("1.2.3.4"))

    def test_scan_sorting_and_limit(self):
        lat = {"1.1.1.1": 120.0, "2.2.2.2": 15.5, "3.3.3.3": None,
               "4.4.4.4": 90.0, "5.5.5.5": 5.0}
        with mock.patch.object(scanner, "measure",
                               side_effect=lambda ip, *a, **k: lat[ip]):
            out = scanner.scan(list(lat), limit=3)
        self.assertEqual([r["ip"] for r in out],
                         ["5.5.5.5", "2.2.2.2", "4.4.4.4"])
        self.assertEqual(out[0]["ms"], 5.0)


# ---------------- stub 3x-ui server ----------------

class StubXUIHandler(http.server.BaseHTTPRequestHandler):
    csrf_seen = False
    added = []

    def log_message(self, fmt, *args):
        pass

    def _json(self, code, obj, cookie=None):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_csrf(self):
        if self.headers.get("X-CSRF-Token") == "stub-csrf":
            StubXUIHandler.csrf_seen = True

    def do_GET(self):
        if self.path == "/":
            body = ('<html><head><meta name="csrf-token" '
                    'content="stub-csrf"></head></html>').encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self._check_csrf()
        if self.path == "/panel/api/inbounds/list":
            inbound = {
                "id": 1, "protocol": "vless", "port": 26881,
                "settings": json.dumps({"clients": [
                    {"email": "stub-user",
                     "id": "aaaaaaaa-1111-4222-8333-444444444444",
                     "enable": True, "totalGB": 10737418240,
                     "expiryTime": 1796846400000, "subId": "0123456789abcdef",
                     "flow": "xtls-rprx-vision", "limitIp": 1,
                     "tgId": 0}]}),
                "streamSettings": json.dumps({"realitySettings": {
                    "serverNames": ["www.google.com"],
                    "publicKey": "stubpubkey", "shortIds": ["ee5cdd87"]}}),
                "clientStats": [
                    {"email": "stub-user", "up": 1000, "down": 2000}],
            }
            self._json(200, {"success": True, "obj": [inbound]})
            return
        if self.path.startswith("/panel/api/clients/get/"):
            email = urllib.parse.unquote(self.path.rsplit("/", 1)[-1])
            self._json(200, {"success": True, "obj": {"client": {
                "email": email,
                "uuid": "aaaaaaaa-1111-4222-8333-444444444444",
                "enable": True, "totalGB": 10737418240,
                "expiryTime": 1796846400000, "subId": "0123456789abcdef",
                "flow": "xtls-rprx-vision", "limitIp": 1, "tgId": 0}}})
            return
        self._json(404, {"success": False, "msg": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        if self.path == "/login":
            self._json(200, {"success": True},
                       cookie="session=stub; Path=/")
            return
        self._check_csrf()
        if self.path == "/panel/api/clients/add":
            body = json.loads(raw)
            StubXUIHandler.added.append(body["client"])
            self._json(200, {"success": True})
            return
        if self.path == "/panel/api/clients/update":
            body = json.loads(raw)
            if "client" not in body or "email" not in body["client"]:
                self._json(400, {"success": False,
                                 "msg": "bad client object"})
                return
            self._json(200, {"success": True})
            return
        if self.path.startswith("/panel/api/clients/del/"):
            self._json(200, {"success": True})
            return
        if "/resetClientTraffic/" in self.path:
            self._json(200, {"success": True})
            return
        self._json(404, {"success": False, "msg": "not found"})


class TestXUIClient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = socketserver.ThreadingTCPServer(
            ("127.0.0.1", 0), StubXUIHandler)
        cls.httpd.daemon_threads = True
        cls.thread = threading.Thread(target=cls.httpd.serve_forever,
                                      daemon=True)
        cls.thread.start()
        cls.port = cls.httpd.server_address[1]
        cls.server = {"id": "stub", "name": "Stub", "host": "stub.example.com",
                      "panel": f"http://127.0.0.1:{cls.port}",
                      "user": "admin", "password": "secret",
                      "inbound_id": 1}

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def test_login_csrf_and_list(self):
        StubXUIHandler.csrf_seen = False
        c = XUIClient(self.server)
        users, ib = c.list_users()
        self.assertTrue(StubXUIHandler.csrf_seen)  # CSRF header was sent
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["email"], "stub-user")
        self.assertEqual(users[0]["up"], 1000)
        self.assertEqual(users[0]["down"], 2000)
        self.assertEqual(ib["port"], 26881)

    def test_list_users_dict_settings(self):
        # Regression: real 3x-ui 3.11 returns inbound "settings" as a
        # dict, not a JSON string (live SG panel, 9 Dec 2026).
        import panel as panel_mod
        ib = {"id": 1, "protocol": "vless", "port": 26881,
              "settings": {"clients": [
                  {"email": "a@test", "id": "uuid-1", "enable": True,
                   "totalGB": 0, "expiryTime": 0, "subId": "abc"}]},
              "streamSettings": {"realitySettings": {}},
              "clientStats": [{"email": "a@test", "up": 10, "down": 20}]}
        c = panel_mod.XUIClient({"panel": "http://127.0.0.1:1",
                                 "user": "u", "password": "p"})
        c.get_inbound = lambda: ib
        users, got = c.list_users()
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["email"], "a@test")
        self.assertEqual(users[0]["up"], 10)
        self.assertEqual(users[0]["down"], 20)

    def test_add_client(self):
        c = XUIClient(self.server)
        client_uuid, sub_id = c.add_client("new-user", 5 * 1024 ** 3, 30)
        self.assertEqual(client_uuid,
                         "aaaaaaaa-1111-4222-8333-444444444444")
        self.assertEqual(len(sub_id), 16)
        posted = StubXUIHandler.added[-1]
        self.assertEqual(posted["email"], "new-user")
        self.assertEqual(posted["totalGB"], 5 * 1024 ** 3)
        self.assertEqual(posted["flow"], "xtls-rprx-vision")
        self.assertEqual(posted["limitIp"], 1)

    def test_update_delete_reset(self):
        c = XUIClient(self.server)
        ib = c.get_inbound()
        cur = c.get_client("stub-user")
        cur["enable"] = False
        self.assertTrue(c.update_client(ib["id"], cur))
        self.assertTrue(c.delete_client("stub-user"))
        self.assertTrue(c.reset_traffic("stub-user"))


# ---------------- demo-mode HTTP smoke test ----------------

class TestDemoServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.orig_users_file = panel.USERS_FILE
        panel.USERS_FILE = os.path.join(cls.tmp.name, "users.json")
        cfg = {"demo_mode": True, "host": "127.0.0.1", "port": 0,
               "servers": [], "admin_pass": {"salt": "", "hash": ""}}
        cls.httpd, cls.panel_obj = panel.make_server(
            cfg, os.path.join(cls.tmp.name, "config.json"),
            "127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever,
                                      daemon=True)
        cls.thread.start()
        cls.port = cls.httpd.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        panel.USERS_FILE = cls.orig_users_file
        cls.tmp.cleanup()

    def test_status(self):
        code, data = http_json(self.base + "/api/status")
        self.assertEqual(code, 200)
        self.assertTrue(data["demo"])
        self.assertEqual(len(data["servers"]), 2)
        self.assertGreaterEqual(data["totals"]["users"], 6)

    def test_users_list(self):
        code, data = http_json(self.base + "/api/users?server=sg")
        self.assertEqual(code, 200)
        self.assertEqual(len(data["users"]), 3)
        u = data["users"][0]
        self.assertTrue(u["link"].startswith("vless://"))
        self.assertIn("sg.demo.tunnelify", u["link"])

    def test_create_toggle_delete(self):
        code, data = http_json(
            self.base + "/api/users", method="POST",
            data={"server": "sg", "email": "smoke-1", "gb": 2, "days": 7})
        self.assertEqual(code, 201)
        self.assertTrue(data["user"]["link"].startswith("vless://"))
        code, data = http_json(
            self.base + "/api/users/smoke-1/toggle", method="POST",
            data={"server": "sg"})
        self.assertEqual(code, 200)
        self.assertFalse(data["user"]["enable"])
        code, data = http_json(
            self.base + "/api/users/smoke-1/extend", method="POST",
            data={"server": "sg", "days": 5})
        self.assertEqual(code, 200)
        code, data = http_json(
            self.base + "/api/users/smoke-1/reset", method="POST",
            data={"server": "sg"})
        self.assertEqual(code, 200)
        self.assertEqual(data["user"]["up"], 0)
        req = urllib.request.Request(
            self.base + "/api/users/smoke-1?server=sg", method="DELETE")
        with urllib.request.urlopen(req, timeout=10) as r:
            self.assertEqual(r.status, 200)
            self.assertTrue(json.loads(r.read())["ok"])

    def test_create_validation(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            http_json(self.base + "/api/users", method="POST",
                      data={"server": "sg", "email": "bad email!",
                            "gb": 1, "days": 7})
        self.assertEqual(ctx.exception.code, 400)

    def test_ui_loads(self):
        code, body = http_get(self.base + "/")
        self.assertEqual(code, 200)
        text = body.decode("utf-8")
        self.assertIn("پنل تانلیفای", text)
        self.assertIn("Tunnelify Panel", text)
        code, body = http_get(self.base + "/static/app.js")
        self.assertEqual(code, 200)
        code, body = http_get(self.base + "/static/qrcodegen.js")
        self.assertEqual(code, 200)
        self.assertIn(b"QrCode", body)

    def test_config_public(self):
        code, data = http_json(self.base + "/api/config")
        self.assertEqual(code, 200)
        self.assertTrue(data["demo"])
        self.assertFalse(data["auth_required"])

    def test_scanner_radar(self):
        # The clean-IP scanner must show a radar sweep while scanning.
        code, body = http_get(self.base + "/")
        self.assertEqual(code, 200)
        text = body.decode("utf-8")
        self.assertIn('id="radarBox"', text)
        self.assertIn('id="radarBox" class="hidden"', text,
                      "radar starts hidden")
        self.assertIn('class="radar"', text)
        code, css = http_get(self.base + "/static/style.css")
        self.assertEqual(code, 200)
        css_text = css.decode("utf-8")
        self.assertIn(".radar", css_text)
        self.assertIn("conic-gradient", css_text)
        self.assertIn("@keyframes radar-spin", css_text)
        code, js = http_get(self.base + "/static/app.js")
        self.assertEqual(code, 200)
        js_text = js.decode("utf-8")
        self.assertIn("function showRadar", js_text)
        self.assertIn('showRadar(true)', js_text)
        self.assertIn('showRadar(false)', js_text)
        # copy must have a textarea fallback with visible feedback
        self.assertIn("execCommand", js_text)
        self.assertIn("copied", js_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
