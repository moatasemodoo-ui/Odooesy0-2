#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Operator CLI for one tenant, over XML-RPC as the provider account.

This is the scriptable twin of the esy_saas_manager console actions
(same parameters, same effects) for cron jobs, support scripts and
the Stage-4 live proof. The tenant URL must be the tenant's own
subdomain URL so the SaaS dbfilter selects its database.

Examples:
  tenant_ops.py --url http://alpha.odooesy.test:8091 --db alpha \
      --password SECRET status
  tenant_ops.py --url ... --db alpha --password SECRET renew --days 30
  tenant_ops.py --url ... --db alpha --password SECRET set-expiry 2026-01-01
"""
import argparse
import json
import sys
import xmlrpc.client
from datetime import date, timedelta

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



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="tenant base URL")
    parser.add_argument("--db", required=True)
    parser.add_argument("--login", default="esy-admin")
    parser.add_argument("--password", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    p = sub.add_parser("set-expiry"); p.add_argument("date")
    p = sub.add_parser("renew"); p.add_argument("--days", type=int, default=30)
    sub.add_parser("suspend")
    sub.add_parser("reactivate")
    p = sub.add_parser("set-state"); p.add_argument("state")
    p = sub.add_parser("set-max-users"); p.add_argument("count", type=int)
    args = parser.parse_args()

    common = xmlrpc.client.ServerProxy(args.url + "/xmlrpc/2/common")
    uid = common.authenticate(args.db, args.login, args.password, {})
    if not uid:
        print(json.dumps({"ok": False, "error": "authentication failed"}))
        return 1
    models = xmlrpc.client.ServerProxy(args.url + "/xmlrpc/2/object")

    def exec_kw(model, method, a=None, kw=None):
        return models.execute_kw(
            args.db, uid, args.password, model, method, a or [], kw or {})

    def get_params():
        rows = exec_kw("ir.config_parameter", "search_read",
                       [[("key", "like", "esy_saas.")]],
                       {"fields": ["key", "value"]})
        return {r["key"]: r["value"] for r in rows}

    def set_param(key, value):
        return exec_kw("ir.config_parameter", "set_param", [key, value])

    out = {"ok": True, "db": args.db, "command": args.command}
    if args.command == "status":
        out["params"] = get_params()
        out["users"] = exec_kw(
            "res.users", "search_count",
            [[("share", "=", False), ("active", "=", True)]])
    elif args.command == "set-expiry":
        set_param("esy_saas.expiry_date", args.date)
        set_param("esy_saas.warn_stage", "")
        out["expiry_date"] = args.date
    elif args.command == "renew":
        params = get_params()
        today = date.today()
        current = params.get("esy_saas.expiry_date")
        base = today
        if current:
            try:
                parsed = date.fromisoformat(current)
                base = max(today, parsed)
            except ValueError:
                pass
        new_expiry = base + timedelta(days=args.days)
        set_param("esy_saas.expiry_date", new_expiry.isoformat())
        set_param("esy_saas.state", "active")
        set_param("esy_saas.warn_stage", "")
        out["expiry_date"] = new_expiry.isoformat()
        out["state"] = "active"
    elif args.command == "suspend":
        set_param("esy_saas.state", "suspended")
        out["state"] = "suspended"
    elif args.command == "reactivate":
        set_param("esy_saas.state", "active")
        out["state"] = "active"
    elif args.command == "set-state":
        set_param("esy_saas.state", args.state)
        out["state"] = args.state
    elif args.command == "set-max-users":
        set_param("esy_saas.max_users", str(args.count))
        out["max_users"] = args.count
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
