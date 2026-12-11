#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scripted cross-tenant isolation test (Stage-4 security evidence).

Proves, against a RUNNING SaaS server (host dbfilter, list_db=False):

  1. Tenant A's host serves A's login page.
  2. Tenant B's credentials do NOT log in on A's host — not even with
     an explicit ``?db=B`` selector in the URL.
  3. An ``X-Odoo-Database: B`` header does not smuggle B's database
     into a request on A's host (JSON-RPC authenticate must fail).
  4. A's own credentials DO log in on A's host (positive control).
  5. An unknown subdomain gets no database (no login form).
  6. /web/database/manager and /web/database/selector expose no
     database names on a tenant host (the production proxy
     additionally hard-blocks these paths with a 404).

Usage:
  isolation_test.py --base-domain odooesy.test --port 8091 \
      --tenant-a alpha --tenant-b beta \
      --a-login admin --a-password ... --b-login admin --b-password ...

Exit code 0 = every check passed.
"""
import argparse
import http.cookiejar
import json
import sys
import urllib.request
import urllib.error

# --- local proof support -------------------------------------------------
import os as _os
if _os.environ.get("ESY_LOCAL_DNS") == "1":
    import socket as _socket
    _orig_gai = _socket.getaddrinfo
    def _gai(host, port, family=0, type=0, proto=0, flags=0):
        if isinstance(host, str) and host.endswith(".odooesy.test"):
            host = "127.0.0.1"
        return _orig_gai(host, port, family, type, proto, flags)
    _socket.getaddrinfo = _gai
# -------------------------------------------------------------------------



class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, follow_redirects=True):
        self.cj = http.cookiejar.CookieJar()
        handlers = [urllib.request.HTTPCookieProcessor(self.cj),
                    # Never route tenant hosts through an ambient
                    # http_proxy from the environment.
                    urllib.request.ProxyHandler({})]
        if not follow_redirects:
            handlers.append(_NoRedirect())
        self.opener = urllib.request.build_opener(*handlers)

    def request(self, url, data=None, headers=None, method=None):
        req = urllib.request.Request(
            url, data=data, headers=headers or {}, method=method)
        try:
            with self.opener.open(req, timeout=30) as resp:
                return resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode("utf-8", "replace")

    def session_auth(self, base, login, password, db=None, db_param=None,
                     extra_headers=None):
        """POST /web/session/authenticate. Odoo 19's endpoint REQUIRES
        the ``db`` param (the login form renders it from the dbfilter
        result); omitting it is a TypeError, so every call passes the
        host's own tenant db unless ``db`` overrides it — which is
        exactly the cross-tenant attempt check 2c performs."""
        url = base + "/web/session/authenticate"
        if db_param:
            url += "?db=%s" % db_param
        if db is None:
            db = base.split("://", 1)[1].split(".", 1)[0]
        payload = json.dumps({
            "jsonrpc": "2.0", "method": "call",
            "params": {"db": db, "login": login, "password": password},
        }).encode()
        headers = {"Content-Type": "application/json"}
        headers.update(extra_headers or {})
        status, body = self.request(url, data=payload, headers=headers)
        try:
            parsed = json.loads(body)
            uid = (parsed.get("result") or {}).get("uid")
        except ValueError:
            uid = None
        return status, uid, body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scheme", default="http")
    parser.add_argument("--base-domain", required=True)
    parser.add_argument("--port", type=int, default=443)
    parser.add_argument("--tenant-a", required=True)
    parser.add_argument("--tenant-b", required=True)
    parser.add_argument("--a-login", default="admin")
    parser.add_argument("--a-password", required=True)
    parser.add_argument("--b-login", default="admin")
    parser.add_argument("--b-password", required=True)
    args = parser.parse_args()

    def base_for(tenant):
        return "%s://%s.%s:%s" % (
            args.scheme, tenant, args.base_domain, args.port)

    base_a, base_b = base_for(args.tenant_a), base_for(args.tenant_b)
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok, detail))
        print("%s %-52s %s" % ("PASS" if ok else "FAIL", name, detail))

    # 1. A's host serves a login page.
    status, body = Client().request(base_a + "/web/login")
    check("A host serves login page",
          status == 200 and "login" in body.lower(), "HTTP %s" % status)

    # 2a. B's credentials on A's host (plain) must fail.
    _, uid, _ = Client().session_auth(
        base_a, args.b_login, args.b_password)
    check("B credentials rejected on A host", not uid, "uid=%r" % uid)

    # 2b. Same, with ?db=B selector — dbfilter must bound it.
    _, uid, _ = Client().session_auth(
        base_a, args.b_login, args.b_password, db_param=args.tenant_b)
    check("B credentials + ?db=B rejected on A host", not uid,
          "uid=%r" % uid)

    # 2c. Explicitly naming B's database in the auth call on A's host:
    # Odoo must answer "Database not found" (dbfilter), not authenticate.
    _, uid, _ = Client().session_auth(
        base_a, args.b_login, args.b_password, db=args.tenant_b)
    check("Explicit db=B rejected on A host", not uid, "uid=%r" % uid)

    # 3. X-Odoo-Database header smuggling must fail.
    _, uid, _ = Client().session_auth(
        base_a, args.b_login, args.b_password,
        extra_headers={"X-Odoo-Database": args.tenant_b})
    check("X-Odoo-Database: B rejected on A host", not uid,
          "uid=%r" % uid)

    # 4. Positive control: A's credentials on A's host succeed.
    _, uid, _ = Client().session_auth(
        base_a, args.a_login, args.a_password)
    check("A credentials accepted on A host (control)", bool(uid),
          "uid=%r" % uid)

    # 5. Unknown subdomain: /web/login must NOT serve a login form —
    # with host dbfilter it redirects to the (empty) selector instead.
    status, body = Client(follow_redirects=False).request(
        base_for("no-such-tenant") + "/web/login")
    has_form = 'name="login"' in body or "oe_login_form" in body
    check("Unknown subdomain gets no database",
          status in (301, 302, 303, 307, 308, 404) or not has_form,
          "HTTP %s form=%s" % (status, has_form))

    # 6. Database manager / selector: behind the production proxy these
    # paths are hard-blocked (404). Directly against Odoo, list_db=False
    # renders an empty shell — the security property checked here is
    # that NO database name is exposed on either page.
    known_dbs = [args.tenant_a, args.tenant_b, "control"]
    for path in ("/web/database/manager", "/web/database/selector"):
        status, body = Client().request(base_a + path)
        leaked = [d for d in known_dbs
                  if ("db=%s" % d) in body or ('value="%s"' % d) in body]
        check("%s exposes no databases" % path,
              status == 404 or not leaked,
              "HTTP %s leaked=%s" % (status, leaked))

    failed = [r for r in results if not r[1]]
    print("\n%d/%d checks passed" % (len(results) - len(failed),
                                     len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
