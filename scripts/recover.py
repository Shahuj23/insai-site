#!/usr/bin/env python3
"""Recover insai.ca from the Wayback Machine.

Outputs:
  recovered/raw/<page>.html        full archived GoDaddy page
  recovered/custom/<page>.html     the hand-written custom HTML blocks (the real site code)
  recovered/content/<page>.txt     visible text of the GoDaddy-builder parts
  recovered/images/                every image we can still get (live CDN first, then archive)
  recovered/manifest.json          what was found, from which snapshot
Standard library only.
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from html.parser import HTMLParser

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "recovered")
UA = {"User-Agent": "Mozilla/5.0 (insai.ca owner recovery)"}

# Newest good snapshot per page (checked 2026-12-01). digital-queueing-lobby-1 was a members-only login page.
PAGES = {
    "index": ("", "20260118043545"),
    "digital-service-platform": ("digital-service-platform", "20260811203151"),
    "ace-lumber-minerals": ("ace-lumber%2Fminerals", "20260214233501"),
    "carematch": ("carematch", "20260118043216"),
    "digital-queueing-lobby-1": ("digital-queueing-lobby-1", "20250731083009"),
    "mpay-treat-now-paylater": ("mpay-treat-now-paylater", "20260118044012"),
    "deacon-scoring": ("deacon-scoring", "20260811195208"),
    "digital-health-platform": ("digital-health-platform", "20260811200856"),
    "agency-clinic-referral": ("agency%2Fclinic-referral", "20260811194028"),
    "norma-ai-legal-admin": ("norma-ai-legal-admin", "20260811204048"),
    "avon-ai-biz-analyst": ("avon-ai-biz-analyst", "20260118035919"),
    "elba-ai-finance-analyst": ("elba-ai-finance-analyst", "20260118043107"),
    "mona-ai-project-manager": ("mona-ai-project-manager", "20260214225708"),
    "davi-ai-product-manager": ("davi-ai-product-manager", "20260118033625"),
    "sakoon-ai-digiinsurance": ("sakoon-ai-digiinsurance", "20260118044828"),
    "careers": ("careers", "20260508115826"),
    "team": ("team", "20260811203932"),
    "contact-us": ("contact-us", "20260118050850"),
}


def get(url, tries=4, timeout=60):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read(), r.headers.get("content-type", "")
        except Exception as e:  # archive is flaky; back off
            last = e
            time.sleep(3 * (i + 1))
    raise last


class Grab(HTMLParser):
    """Collect iframe srcdoc blocks and visible text."""
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.srcdocs, self.text, self.depth = [], [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "iframe" and a.get("srcdoc") and len(a["srcdoc"]) > 200:
            self.srcdocs.append(a["srcdoc"])
        if tag in self.SKIP:
            self.depth += 1
        if tag in ("p", "h1", "h2", "h3", "h4", "li", "br", "div"):
            self.text.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth:
            self.depth -= 1

    def handle_data(self, d):
        if not self.depth and d.strip():
            self.text.append(d.strip() + " ")


def clean_srcdoc(s):
    # GoDaddy wraps custom code with an iframe-height script + <body style='margin:0'>
    s = re.sub(r"^<script>window\.onmessage.*?</script>", "", s, flags=re.S)
    s = re.sub(r"^<body style='margin: 0'>", "", s.strip())
    s = re.sub(r"</body>\s*$", "", s.strip()) if s.count("</body>") > 1 else s
    return s.strip()


# A ")" ends a URL only when it closes url(...); filenames like "download (6).jpeg" contain parentheses.
# "&" stops srcdoc-escaped URLs (…png&quot;) from swallowing the entity.
IMG_RE = re.compile(r"""(?:https?:)?//(?:img1\.wsimg\.com/isteam/(?!ip/static/)[^"'\s\\&]+?(?=/:/|["'\s\\&]|\)(?:["'\s;,]|$))|i\.postimg\.cc/[^"'\s\\)&]+)""")


def archived_variants(images):
    """Ask the Wayback CDX index which wsimg images it holds. Returns {url-without-scheme-and-resize: (ts, best url)},
    keeping the largest capture of each image (GoDaddy URLs carry /:/rs=... resize suffixes). None if CDX is down."""
    prefixes = sorted({m.group(0) for u in images for m in [re.search(r"img1\.wsimg\.com/isteam/ip/[^/]+/", u)] if m})
    best = {}
    for pre in prefixes:
        q = urllib.parse.urlencode({"url": pre, "matchType": "prefix", "filter": "statuscode:200",
                                    "fl": "timestamp,original,length", "limit": "5000"})
        try:
            body, _ = get("https://web.archive.org/cdx/search/cdx?" + q, tries=3)
        except Exception as e:
            print("cdx unavailable:", e)
            return None
        rows = [l.split() for l in body.decode("utf-8", "replace").splitlines()]
        if not rows or not all(len(r) == 3 and r[0].isdigit() for r in rows):
            print("cdx unavailable: unexpected response")
            return None
        for ts, orig, length in rows:
            key = re.sub(r"/:/.*$", "", orig.split("://", 1)[1])
            size = int(length) if length.isdigit() else 0
            if size > best.get(key, ("", "", -1))[2]:
                best[key] = (ts, orig, size)
    print(f"cdx: {len(best)} archived wsimg images")
    return {k: v[:2] for k, v in best.items()}


def main():
    for d in ("raw", "custom", "content", "images"):
        os.makedirs(os.path.join(ROOT, d), exist_ok=True)
    manifest, images = {"pages": {}, "images": {}}, set()
    for name, (path, ts) in PAGES.items():
        url = f"https://web.archive.org/web/{ts}id_/https://insai.ca/{path}"
        print("page", name, flush=True)
        cached = os.path.join(ROOT, "raw", name + ".html")
        if os.path.exists(cached) and os.path.getsize(cached) > 1000:  # reruns skip pages already fetched
            t = open(cached).read()
        else:
            try:
                body, _ = get(url)
            except Exception as e:
                manifest["pages"][name] = {"error": str(e)}
                continue
            t = body.decode("utf-8", "replace")
        open(os.path.join(ROOT, "raw", name + ".html"), "w").write(t)
        g = Grab(); g.feed(t)
        blocks = [clean_srcdoc(s) for s in g.srcdocs]
        for i, b in enumerate(blocks):
            fn = name + (f"-{i+1}" if i else "") + ".html"
            open(os.path.join(ROOT, "custom", fn), "w").write(b)
        txt = re.sub(r"\n\s*\n+", "\n\n", "".join(g.text)).strip()
        open(os.path.join(ROOT, "content", name + ".txt"), "w").write(txt)
        unesc = t.replace("\\u002F", "/").replace("\\/", "/")
        for m in IMG_RE.finditer(unesc + "\n".join(blocks)):
            u = m.group(0)
            images.add("https:" + u if u.startswith("//") else u)
        manifest["pages"][name] = {"snapshot": ts, "custom_blocks": len(blocks), "text_chars": len(txt)}

    archived = archived_variants(images)
    for u in sorted(images):
        rel = urllib.parse.unquote(u.split("://", 1)[1]).replace("img1.wsimg.com/isteam/ip/", "").replace("i.postimg.cc/", "postimg/")
        rel = re.sub(r"[^\w.\-/() ]", "_", rel)
        dest = os.path.join(ROOT, "images", rel)
        status = "MISS"
        done = [f for f in (dest, dest + ".png", dest + ".jpg") if os.path.exists(f)]
        if done:  # reruns skip images already downloaded
            dest, status = done[0], "cached"
        key = re.sub(r"/:/.*$", "", u.split("://", 1)[1])
        if done:
            sources = []
        elif archived is not None and "wsimg.com" in u:
            # The CDX index says exactly what the archive holds; GoDaddy's live CDN no longer serves deleted sites.
            sources = [u] + ([f"https://web.archive.org/web/{archived[key][0]}im_/{archived[key][1]}"] if key in archived else [])
        else:
            sources = [u, f"https://web.archive.org/web/2026im_/{u}", f"https://web.archive.org/web/2025im_/{u}"]
        for src in sources:
            try:
                data, ct = get(src, tries=1 if src == u else 2, timeout=10 if src == u else 30)
                if len(data) > 300 and "html" not in ct:
                    if not os.path.splitext(dest)[1]:
                        dest += ".png" if "png" in ct else ".jpg"
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    open(dest, "wb").write(data)
                    status = "live" if src == u else "archive"
                    break
            except Exception:
                pass
        manifest["images"][u] = {"status": status, "file": os.path.relpath(dest, ROOT) if status != "MISS" else None}
        print("img", status, u, flush=True)

    json.dump(manifest, open(os.path.join(ROOT, "manifest.json"), "w"), indent=2)
    got = sum(1 for v in manifest["images"].values() if v["status"] != "MISS")
    print(f"\nDONE pages={len(manifest['pages'])} images={got}/{len(images)}")


if __name__ == "__main__":
    sys.exit(main())
