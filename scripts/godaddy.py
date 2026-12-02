#!/usr/bin/env python3
"""Minimal GoDaddy API helper. Reads GODADDY_TOKEN and DOMAIN from ../.env.

  python3 scripts/godaddy.py check              # verify the token, show domain status
  python3 scripts/godaddy.py dns                # list current DNS records
  python3 scripts/godaddy.py point-github-pages <user>.github.io   # set apex A + www CNAME
  python3 scripts/godaddy.py point-netlify <site>.netlify.app

Never prints the token. Every write shows the change and asks y/N first.
"""
import json, os, sys, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.godaddy.com"


def env():
    vals = {}
    for line in open(os.path.join(HERE, "..", ".env")):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"')
    return vals


E = env()
TOKEN, DOMAIN = E["GODADDY_TOKEN"], E.get("DOMAIN", "insai.ca")
# GoDaddy personal access tokens use Bearer; classic keys use "sso-key KEY:SECRET".
AUTH = TOKEN if TOKEN.startswith("sso-key ") else f"Bearer {TOKEN}"


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": AUTH, "Accept": "application/json", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, txt


def confirm(msg):
    print(msg)
    return input("Apply? [y/N] ").strip().lower() == "y"


def check():
    s, d = call("GET", f"/v1/domains/{DOMAIN}")
    print("HTTP", s)
    if s == 200:
        print(json.dumps({k: d.get(k) for k in ("domain", "status", "expires", "renewAuto", "nameServers", "locked")}, indent=2))
    else:
        print(d)
        print("\nIf 401/403: the token format or scope is wrong. Classic keys need .env GODADDY_TOKEN='sso-key KEY:SECRET'.")


def dns():
    s, d = call("GET", f"/v1/domains/{DOMAIN}/records")
    print("HTTP", s)
    for r in d if isinstance(d, list) else [d]:
        print(r)


def put_records(rtype, name, records):
    return call("PUT", f"/v1/domains/{DOMAIN}/records/{rtype}/{name}", records)


def point(apex_ips, www_target):
    plan = [("A", "@", [{"data": ip, "ttl": 600} for ip in apex_ips])] if apex_ips else []
    plan.append(("CNAME", "www", [{"data": www_target, "ttl": 600}]))
    if not confirm("Planned DNS changes for " + DOMAIN + ":\n" + "\n".join(f"  {t} {n} -> {[r['data'] for r in rs]}" for t, n, rs in plan)):
        return
    for t, n, rs in plan:
        print(t, n, put_records(t, n, rs))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        check()
    elif cmd == "dns":
        dns()
    elif cmd == "point-github-pages":
        point(["185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153"], sys.argv[2])
    elif cmd == "point-netlify":
        point(["75.2.60.5"], sys.argv[2])
    else:
        print(__doc__)
