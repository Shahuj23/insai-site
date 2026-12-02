#!/usr/bin/env python3
"""Minimal Cloudflare DNS helper for insai.ca (its nameservers are Cloudflare's; GoDaddy is only the registrar).
Reads DOMAIN and either CLOUDFLARE_TOKEN, or CLOUDFLARE_GLOBAL_KEY + CLOUDFLARE_EMAIL, from ../.env.

  python3 scripts/cloudflare.py check                                  # verify the token, find the zone
  python3 scripts/cloudflare.py dns                                    # list current DNS records
  python3 scripts/cloudflare.py point-github-pages <user>.github.io    # apex A x4 + www CNAME, DNS only

Never prints the token. Only touches A/AAAA/CNAME records on the apex and www;
MX, TXT (SPF, verification) and everything else is left alone. Writes ask y/N first.
"""
import json, os, sys, urllib.request, urllib.error, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.cloudflare.com/client/v4"
GITHUB_PAGES_IPS = ["185.199.108.153", "185.199.109.153", "185.199.110.153", "185.199.111.153"]


def env():
    vals = {}
    for line in open(os.path.join(HERE, "..", ".env")):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"')
    return vals


E = env()
DOMAIN = E.get("DOMAIN", "insai.ca")
# A Global API Key needs the account email (X-Auth-Email/X-Auth-Key); a scoped API token uses Bearer.
if E.get("CLOUDFLARE_GLOBAL_KEY") and E.get("CLOUDFLARE_EMAIL"):
    AUTH = {"X-Auth-Email": E["CLOUDFLARE_EMAIL"], "X-Auth-Key": E["CLOUDFLARE_GLOBAL_KEY"]}
else:
    AUTH = {"Authorization": f"Bearer {E['CLOUDFLARE_TOKEN']}"}


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={**AUTH, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, txt


def zone_id():
    s, d = call("GET", "/zones?" + urllib.parse.urlencode({"name": DOMAIN}))
    if s != 200 or not d.get("result"):
        sys.exit(f"HTTP {s}: zone {DOMAIN} not visible to this token: {d.get('errors') if isinstance(d, dict) else d}")
    return d["result"][0]["id"]


def records(zid):
    out, page = [], 1
    while True:
        s, d = call("GET", f"/zones/{zid}/dns_records?per_page=100&page={page}")
        if s != 200:
            sys.exit(f"HTTP {s}: {d}")
        out += d["result"]
        if page >= d["result_info"]["total_pages"]:
            return out
        page += 1


def check():
    if "Authorization" in AUTH:
        s, d = call("GET", "/user/tokens/verify")
        print("token verify: HTTP", s, (d.get("result") or {}).get("status") if isinstance(d, dict) else d)
    else:
        print("auth: global API key + account email")
    s, d = call("GET", "/zones?" + urllib.parse.urlencode({"name": DOMAIN}))
    print("zone lookup: HTTP", s)
    if s == 200 and d.get("result"):
        z = d["result"][0]
        print(json.dumps({k: z.get(k) for k in ("name", "status", "name_servers", "paused")}, indent=2))
    else:
        print(d)


def fmt(r):
    return f"{r['type']:5} {r['name']:28} {r['content']:45} proxied={r.get('proxied')} ttl={r['ttl']}"


def dns():
    for r in sorted(records(zone_id()), key=lambda r: (r["name"], r["type"])):
        print(fmt(r))


def point_github_pages(target):
    zid = zone_id()
    apex, www = DOMAIN, "www." + DOMAIN
    current = records(zid)
    delete = [r for r in current if r["name"] in (apex, www) and r["type"] in ("A", "AAAA", "CNAME")]
    create = [{"type": "A", "name": apex, "content": ip, "ttl": 1, "proxied": False} for ip in GITHUB_PAGES_IPS]
    create.append({"type": "CNAME", "name": www, "content": target, "ttl": 1, "proxied": False})
    print(f"Planned DNS changes for {DOMAIN} (Cloudflare):")
    for r in delete:
        print("  DELETE", fmt(r))
    for r in create:
        print("  CREATE", f"{r['type']:5} {r['name']:28} {r['content']:45} proxied=False ttl=auto")
    kept = [r for r in current if r not in delete]
    print(f"  ({len(kept)} other records unchanged, including MX/TXT)")
    if input("Apply? [y/N] ").strip().lower() != "y":
        print("No changes made.")
        return
    for r in delete:  # a CNAME can't coexist with A records on the same name, so delete first
        s, d = call("DELETE", f"/zones/{zid}/dns_records/{r['id']}")
        print("deleted" if s == 200 else f"DELETE FAILED HTTP {s} {d}", r["type"], r["name"], r["content"])
    for r in create:
        s, d = call("POST", f"/zones/{zid}/dns_records", r)
        print("created" if s == 200 else f"CREATE FAILED HTTP {s} {d}", r["type"], r["name"], r["content"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        check()
    elif cmd == "dns":
        dns()
    elif cmd == "point-github-pages" and len(sys.argv) > 2:
        point_github_pages(sys.argv[2])
    else:
        print(__doc__)
