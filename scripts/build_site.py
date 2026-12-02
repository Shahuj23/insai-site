#!/usr/bin/env python3
"""Generate the static site in site/ from recovered/ (one-time scaffold).

The output is plain HTML/CSS/JS with no build step. After the first build, edit
site/ directly; rerunning this overwrites the pages (not assets/css or assets/js).

  python3 scripts/build_site.py
"""
import html, json, os, re, shutil, subprocess, sys, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detail_pages  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
REC = os.path.join(ROOT, "recovered")
SITE = os.path.join(ROOT, "site")
IMG_DIR = os.path.join(SITE, "assets", "img")
BASE = "https://insai.ca"
TODAY = "2026-12-02"

# Contact details, as recovered from the contact page.
EMAIL = "byou@insai.ca"            # "Email:" on the contact page and home page
SALES_EMAIL = "jshah@insai.ca"     # target of the old "Learn More" / "Find out more" links
PHONE, PHONE_TEL = "647 919 8539", "+16479198539"
OFFICES = [
    "4310 Sherwoodtowne Boulevard, Mississauga, Ontario L4Z 4C4, Canada",
    "Level 23, Boulevard Plaza Tower - 2 Sheikh Mohammed bin Rashid Blvd - Dubai - United Arab Emirates",
]
COPYRIGHT = "Copyright &copy; 2024 INSAI INC. - All Rights Reserved."
PLACEHOLDER = "/assets/img/placeholder.svg"
TODO_IMG = "<!-- TODO: missing image -->"

PRODUCTS = [
    ("digital-service-platform", "Digital Service Platform"),
    ("ace-lumber-minerals", "ACE Lumber/Minerals"),
    ("carematch", "CareMatch"),
    ("mpay-treat-now-paylater", "MPay - Treat Now PayLater"),
    ("deacon-scoring", "Deacon Scoring"),
    ("digital-health-platform", "Digital Health Platform"),
    ("agency-clinic-referral", "Agency/Clinic Referral"),
]
WORKERS = [
    ("norma-ai-legal-admin", "Norma.AI - Legal Admin"),
    ("avon-ai-biz-analyst", "Avon.AI - Biz Analyst"),
    ("elba-ai-finance-analyst", "Elba.AI - Finance Analyst"),
    ("mona-ai-project-manager", "Mona.AI - Project Manager"),
    ("davi-ai-product-manager", "DaVi.AI - Product Manager"),
    ("sakoon-ai-digiinsurance", "Sakoon AI - DigiInsurance"),
]
ABOUT = [("careers", "Careers"), ("team", "Team"), ("contact-us", "Contact Us")]

TEAM = [("Shah Javed", "", "jshah@insai.ca", "https://www.linkedin.com/in/shahusamajaved/"),
        ("Bill You", "", "byou@insai.ca", "https://www.linkedin.com/in/bill-you-b6992474/?originalSubdomain=ca"),
        ("Steven Yu", "Advisor", "syu@insai.ca", "https://ca.linkedin.com/in/steven-tsz-on-yu"),
        ("Yunlong Lin", "", "hlin@insai.ca", "https://www.linkedin.com/in/yunlonglin")]

WS = "https://img1.wsimg.com/isteam/ip/1b139a94-645f-4079-879a-6e273a787188/"
LOGO_URL = WS + "Untitled%20(1).jpeg"
FAVICON_URL = WS + "favicon/ff657b02-c381-4c44-b700-f85203ba36d2.jpeg"


def esc(s):
    return html.escape(s, quote=True)


def mailto(addr, subject, body=""):
    q = {"subject": subject}
    if body:
        q["body"] = body
    return "mailto:" + addr + "?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)


# ---------------------------------------------------------------- images
MANIFEST = json.load(open(os.path.join(REC, "manifest.json")))
IMAGES = {}  # url without scheme -> local site path (None if missing)


def local_name(url):
    base = urllib.parse.unquote(url.rstrip("/").split("/")[-1])
    stem, ext = os.path.splitext(base)
    stem = re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-") or "image"
    return stem + (ext.lower() or ".png")


def load_images():
    os.makedirs(IMG_DIR, exist_ok=True)
    for url, info in MANIFEST["images"].items():
        if "&quot" in url:
            continue
        key = url.split("://", 1)[1]
        if info["status"] == "MISS" or not info.get("file"):
            IMAGES.setdefault(key, None)
            continue
        src = os.path.join(REC, info["file"])
        name = local_name(url)
        if os.path.splitext(name)[1] != os.path.splitext(src)[1].lower():
            name = os.path.splitext(name)[0] + os.path.splitext(src)[1].lower()
        shutil.copyfile(src, os.path.join(IMG_DIR, name))
        IMAGES[key] = "/assets/img/" + name


def img_path(url):
    """Local path for an archived image URL, or None if it was not recovered."""
    key = url.split("://", 1)[-1].lstrip("/")
    key = re.sub(r"/:/.*$", "", key)
    return IMAGES.get(key)


def img_tag(url, alt, cls="", extra=""):
    p = img_path(url) if url else None
    c = f' class="{cls}"' if cls else ""
    if p:
        return f'<img src="{p}" alt="{esc(alt)}"{c} loading="lazy" decoding="async"{extra}>'
    cls2 = (cls + " ph").strip()
    return f'<img src="{PLACEHOLDER}" alt="{esc(alt)} (image unavailable)" class="{cls2}" loading="lazy"{extra}> {TODO_IMG}'


MISS = "__MISSING_IMAGE__"
URL_RE = re.compile(r"""(?:https?:)?//(?:img1\.wsimg\.com/isteam/[^"'\s]+?(?:/:/[^"'\s)]*)?(?=["'\s]|\)(?:["'\s;,]|$))|i\.postimg\.cc/[^"'\s)]+)""")


def rewrite_images(text):
    """Point every archived image URL at its local copy; missing ones get the placeholder + TODO."""
    def sub(m):
        p = img_path(m.group(0))
        return p if p else MISS + PLACEHOLDER
    text = URL_RE.sub(sub, text)
    # The owner's blocks used /api/placeholder/... stand-ins that never resolved.
    text = re.sub(r"/api/placeholder/[0-9/]+", MISS + PLACEHOLDER, text)
    # <img> tags: comment beside the tag
    text = re.sub(r"(<img\b[^>]*?)" + MISS + r"([^>]*>)", r"\1\2 " + TODO_IMG, text)
    # CSS / JS lines: trailing comment
    out = []
    for line in text.split("\n"):
        if MISS in line:
            line = line.replace(MISS, "") + " /* TODO: missing image */"
        out.append(line)
    return "\n".join(out)


# ---------------------------------------------------------------- css scoping
def scope_selector(sel, scope):
    out = []
    for s in sel.split(","):
        s = s.strip()
        if s in ("html", "body", ":root"):
            out.append(scope)
        elif s.startswith(("html ", "body ")):
            out.append(scope + " " + s.split(" ", 1)[1])
        elif s == "*":
            out.append(f"{scope}, {scope} *")
        else:
            out.append(f"{scope} {s}")
    return ", ".join(out)


def scope_css(css, scope=".cb"):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

    def parse(s):
        res, i, n = [], 0, len(s)
        while i < n:
            j = s.find("{", i)
            if j < 0:
                break
            sel = s[i:j].strip()
            depth, k = 1, j + 1
            while depth and k < n:
                depth += {"{": 1, "}": -1}.get(s[k], 0)
                k += 1
            body = s[j + 1:k - 1]
            if sel.startswith(("@media", "@supports")):
                res.append(f"{sel} {{\n{parse(body)}\n}}")
            elif sel.startswith("@"):
                res.append(f"{sel} {{{body}}}")
            elif sel:
                res.append(f"{scope_selector(sel, scope)} {{{body.rstrip()}\n}}")
            i = k
        return "\n".join(res)

    return parse(css)


# ---------------------------------------------------------------- custom blocks
def load_block(name):
    t = open(os.path.join(REC, "custom", name + ".html")).read()
    head = t.split("<body", 1)[0]
    m = re.search(r"<body[^>]*>(.*)</body>", t, re.S)
    body = m.group(1).strip() if m else t
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", head, re.S))
    links = re.findall(r'<link[^>]+href="([^"]+)"', head)
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', head)
    title = re.search(r"<title>(.*?)</title>", head, re.S)
    return {"css": css, "body": body, "links": links, "scripts": scripts, "title": title.group(1).strip() if title else ""}


def head_assets(block):
    out = []
    for href in block["links"]:
        if "Montserrat" in href:
            continue  # already loaded site-wide
        out.append(f'<link rel="stylesheet" href="{href}">')
    for src in block["scripts"]:
        out.append(f'<script src="{src}" defer></script>')
    return "\n".join(out)


def fix_block_body(name, body):
    body = rewrite_images(body)
    # AOS loads from a CDN; don't let a blocked CDN break the page script.
    body = body.replace("AOS.init({", "if (window.AOS) AOS.init({")
    # Lazy-load every image but the first (the hero).
    count = [0]

    def lazy(m):
        count[0] += 1
        tag = m.group(0)
        if count[0] == 1 or "loading=" in tag:
            return tag
        return tag[:4] + ' loading="lazy" decoding="async"' + tag[4:]
    body = re.sub(r"<img\b[^>]*>", lazy, body)
    if name in ("carematch", "agency-clinic-referral"):
        # The animation loop queued a new journey on every frame for 1s; queue it once.
        body = body.replace("let currentJourney = 0;", "let currentJourney = 0;\n            let journeyQueued = false;", 1)
        body = re.sub(r"if \(allComplete && connections\.length > 0\) \{\s*setTimeout\(startNewJourney, 1000\);",
                      "if (allComplete && connections.length > 0 && !journeyQueued) {\n"
                      "                    journeyQueued = true;\n"
                      "                    setTimeout(function () { journeyQueued = false; startNewJourney(); }, 1000);", body, count=1)
    if name == "davi-ai-product-manager":
        # Stray </section> after the feature grid.
        body = re.sub(r"(</div>\s*)</section>(\s*<section class=\"integrations\">)", r"\1\2", body, count=1)
    if name == "index":
        body = body.replace('link: "/the-hub-case-management"', 'link: "/carematch/"')
        body = re.sub(r'link: "/([a-z0-9-]+)"', r'link: "/\1/"', body)
        body = body.replace('<a href="${product.link}" target="_blank" class="card-button">', '<a href="${product.link}" class="card-button">')
    return body


EXTRA_BLOCK_CSS = {
    # Mona and DaVi heroes use inline flex styles with no mobile fallback.
    "mona-ai-project-manager": "@media (max-width: 768px) { .cb .container > section:first-child { flex-direction: column; text-align: center; } .cb .container > section:first-child > div { padding-right: 0 !important; } .cb .container > section:first-child > img { max-width: 100% !important; margin-top: 1rem; } }",
    "davi-ai-product-manager": "@media (max-width: 768px) { .cb .container > section:first-child { flex-direction: column; text-align: center; } .cb .container > section:first-child > div { padding-right: 0 !important; } .cb .container > section:first-child > img { max-width: 100% !important; margin-top: 1rem; } }",
}


# ---------------------------------------------------------------- layout
def nav_html(current):
    def sub(id_, label, items):
        is_cur = any(s == current for s, _ in items)
        lis = "\n".join(
            f'          <li><a href="/{s}/"{" aria-current=\"page\"" if s == current else ""}>{esc(l)}</a></li>' for s, l in items)
        return (f'      <li class="has-sub">\n'
                f'        <button class="site-sub-toggle{" is-current" if is_cur else ""}" type="button" aria-expanded="false" aria-controls="sub-{id_}">{esc(label)}</button>\n'
                f'        <ul class="site-sub" id="sub-{id_}">\n{lis}\n        </ul>\n      </li>')
    home_cur = ' aria-current="page"' if current == "" else ""
    return f"""    <ul class="site-nav-list">
      <li><a href="/"{home_cur}>Home</a></li>
{sub("products", "Products", PRODUCTS)}
{sub("workers", "AI Enabled Digital Worker", WORKERS)}
{sub("about", "About Us", ABOUT)}
    </ul>"""


def header(current):
    logo = img_path(LOGO_URL)
    logo_html = (f'<img src="{logo}" alt="" width="57" height="48"><span>INSAI inc.</span>' if logo
                 else f'<span>INSAI inc.</span> {TODO_IMG}')
    return f"""<a class="skip-link" href="#main">Skip to main content</a>
<div class="site-banner"><a href="/norma-ai-legal-admin/">Norma.AI (Beta Now Live)</a></div>
<header class="site-header">
  <div class="site-wrap site-header-inner">
    <a class="site-logo" href="/" aria-label="INSAI inc. home">{logo_html}</a>
    <button class="site-menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    <nav class="site-nav" id="site-nav" aria-label="Main">
{nav_html(current)}
    </nav>
  </div>
</header>"""


def footer():
    offices = "\n".join(f"          <li>{esc(o)}</li>" for o in OFFICES)
    quick = [("", "Home")] + WORKERS[:5] + ABOUT  # same links as the old footer
    links = "\n".join(f'          <li><a href="/{s + "/" if s else ""}">{esc(l)}</a></li>' for s, l in quick)
    return f"""<footer class="site-footer">
  <div class="site-wrap">
    <div class="site-footer-grid">
      <div>
        <h2>INSAI inc.</h2>
        <address>
          <ul class="office-list">
{offices}
          </ul>
          Phone: <a href="tel:{PHONE_TEL}">{PHONE}</a><br>
          Email: <a href="mailto:{EMAIL}">{EMAIL}</a>
        </address>
      </div>
      <div>
        <h2>Explore</h2>
        <ul class="site-footer-links">
{links}
        </ul>
      </div>
      <div>
        <h2>Products</h2>
        <ul class="site-footer-links">
{chr(10).join(f'          <li><a href="/{s}/">{esc(l)}</a></li>' for s, l in PRODUCTS)}
        </ul>
      </div>
    </div>
    <p class="site-copy">{COPYRIGHT}</p>
  </div>
</footer>"""


def page(slug, title, desc, main, extra_head="", scoped_css="", noindex=False):
    path = f"/{slug}/" if slug else "/"
    og_img = img_path(LOGO_URL)
    style = f"\n<style>\n{scoped_css}\n</style>" if scoped_css else ""
    robots = '\n<meta name="robots" content="noindex">' if noindex else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">{robots}
<link rel="canonical" href="{BASE}{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="INSAI inc.">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE}{path}">{f'{chr(10)}<meta property="og:image" content="{BASE}{og_img}">' if og_img else ""}
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/assets/img/favicon.png" type="image/png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&amp;display=swap">
{extra_head}
<link rel="stylesheet" href="/assets/css/site.css">{style}
<script src="/assets/js/site.js" defer></script>
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Organization","name":"INSAI inc.","url":"{BASE}/","logo":"{BASE}{og_img or ""}","email":"{EMAIL}","telephone":"{PHONE_TEL}","address":[{{"@type":"PostalAddress","streetAddress":"4310 Sherwoodtowne Boulevard","addressLocality":"Mississauga","addressRegion":"ON","postalCode":"L4Z 4C4","addressCountry":"CA"}},{{"@type":"PostalAddress","streetAddress":"Level 23, Boulevard Plaza Tower 2, Sheikh Mohammed bin Rashid Blvd","addressLocality":"Dubai","addressCountry":"AE"}}],"sameAs":[]}}</script>
</head>
<body>
{header(slug)}
<main id="main">
{main}
</main>
{footer()}
</body>
</html>
"""


def write(rel, content):
    dest = os.path.join(SITE, rel)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "w").write(content)


# ---------------------------------------------------------------- shared fragments
def cta(heading, text, label, href, note=""):
    p = f"\n    <p>{text}</p>" if text else ""
    n = f'\n    <p class="pg-note">{note}</p>' if note else ""
    return f"""  <section class="pg-cta pg-section" aria-labelledby="cta-h">
    <h2 id="cta-h">{heading}</h2>{p}
    <div class="btn-row"><a class="btn" href="{esc(href)}">{label}</a></div>{n}
  </section>"""


def demo_cta(product):
    return cta("Request A Demo", "Contact us today to schedule a Demo", "Request A Demo",
               mailto(EMAIL, f"Demo request: {product}", "Name:\nOrganization Name:\n"),
               "Opens your email app.")


def contact_cta(product, heading="Contact Us", text="Drop us a line!"):
    return cta(heading, text, "Contact Us", mailto(EMAIL, f"Enquiry: {product}", "Name:\n"), "Opens your email app.")


def lst(items):
    return '<ul class="pg-list">\n' + "\n".join(f"      <li>{i}</li>" for i in items) + "\n    </ul>"


def hero(eyebrow, h1, lead_html, media_html=""):
    cls = "pg-hero" if media_html else "pg-hero no-media"
    media = f'\n    <div class="pg-media">{media_html}</div>' if media_html else ""
    return f"""  <section class="{cls}">
    <div>
      <p class="pg-eyebrow">{eyebrow}</p>
      <h1>{h1}</h1>
      {lead_html}
    </div>{media}
  </section>"""


# ---------------------------------------------------------------- pages
CUSTOM_META = {
    "index": ("INSAI inc. | Enterprise-Grade AI Employees",
              "Deploy autonomous AI agents trained on private LLMs for your enterprise. Since 2019, the INSAI team has worked with clients across many verticals on digitization, operational efficiency and customer experience."),
    "carematch": ("CareMatch | INSAI inc.",
                  "CareMatch: transform community social services with a comprehensive care management platform. Connect services, track outcomes, and improve lives together."),
    "agency-clinic-referral": ("Agency/Clinic Referral | INSAI inc.",
                               "ReferSimple: enable automated referrals and faster referral completion through a secure portal between all agencies and clinics."),
    "norma-ai-legal-admin": ("Norma.AI - Legal Admin | INSAI inc.",
                             "Norma.AI, your AI legal assistant: AI-powered contract review, compliance management, and real-time legal assistance."),
    "elba-ai-finance-analyst": ("Elba.AI - Finance Analyst | INSAI inc.",
                                "Elba.AI, the AI financial analytics hub: AI-powered insights, revenue modeling, and headcount planning."),
    "mona-ai-project-manager": ("Mona.AI - Project Manager | INSAI inc.",
                                "Mona.ai, your autonomous AI project manager. Streamline your projects with intelligent automation and real-time insights."),
    "davi-ai-product-manager": ("DaVi.AI - Product Manager | INSAI inc.",
                                "DaVi.AI, your autonomous AI product manager, integrated with Microsoft Teams, Google Meet, Outlook, Gmail, Jira, and Confluence."),
}

CLIENT_LOGOS = ["HATP%20Logo%20-%20New_1.jpg", "TNO%20LOgo.png", "SJTCC-Logo-Final_a.png", "Stjames.png",
                "sherbourne-health-logo.png", "stjames.jpeg", "logo.png", "S4eWzL9i_400x400.jpg",
                "Screen%20Shot%202022-03-03%20at%202.41.02%20AM.png", "ETHP-Logo.png", "Tradesconnect.png"]


def custom_extra(name):
    """Builder sections that sat around the custom block on the old page."""
    if name == "index":
        logos = "\n".join(f"      <li>{img_tag(WS + f, 'Client or partner logo')}</li>" for f in CLIENT_LOGOS)
        return f"""<div class="pg">
  <section class="pg-section pg-card" aria-labelledby="about-h">
    <h2 id="about-h">About INSAI</h2>
    <p class="pg-lead">Since 2019, the INSAI team have worked with our clients across many verticals to address key digitization, operational efficiency, and customer experience challenges through discovery, fast prototyping and deployment of purpose built software.</p>
  </section>
  <section class="pg-section" aria-labelledby="clients-h">
    <h2 id="clients-h">Our Clients and Partners</h2>
    <ul class="logo-grid" role="list" style="list-style:none;padding:0;margin:0">
{logos}
    </ul>
  </section>
{contact_cta("INSAI inc.")}
</div>"""
    if name == "agency-clinic-referral":
        return f"""<div class="pg">
  <section class="pg-section pg-card" aria-labelledby="engine-h">
    <h2 id="engine-h">Agency/Clinic Collaboration Engine</h2>
    <p class="pg-lead">Enable automated referrals and faster referral completion through API marketplace between all agencies and clinics.</p>
    {lst(["Access for all partners to collaborate on client journeys",
          "Collaborate on client and patient needs on a single platform.",
          "Initiate MFA authentication for users at partner agencies and clinics",
          "Collaborate on client needs, documents and other client journeys",
          "Build custom referral journeys between multiple agencies"])}
    <p>Integrated with Digital service platform, Telus PS, Alayacare and other EMRs</p>
    <a class="btn" href="{mailto(SALES_EMAIL, 'Agency/Clinic Referral')}">Learn More</a>
  </section>
</div>"""
    if name == "carematch":
        return f'<div class="pg">\n{contact_cta("CareMatch", text="Contact Us to learn more")}\n</div>'
    product = {"norma-ai-legal-admin": "Norma.AI", "elba-ai-finance-analyst": "Elba.AI",
               "mona-ai-project-manager": "Mona.AI", "davi-ai-product-manager": "DaVi.AI"}[name]
    return f'<div class="pg">\n{demo_cta(product)}\n</div>'


def build_custom(name):
    b = load_block(name)
    slug = "" if name == "index" else name
    title, desc = CUSTOM_META[name]
    css = scope_css(rewrite_images(b["css"]))
    if name in EXTRA_BLOCK_CSS:
        css += "\n" + EXTRA_BLOCK_CSS[name]
    c = detail_pages.load(name) if name != "index" else None
    extra = detail_pages.render(c, sys.modules[__name__], with_hero=False) if c else custom_extra(name)
    if c:
        title, desc = c["title"], c["meta_description"]
    main = f'<div class="cb">\n{fix_block_body(name, b["body"])}\n</div>\n{extra}'
    write("index.html" if name == "index" else f"{name}/index.html",
          page(slug, title, desc, main, head_assets(b), css))


def gallery(urls, alt):
    figs = "\n".join(f"      <figure>{img_tag(u, f'{alt} screenshot {i + 1}')}</figure>" for i, u in enumerate(urls))
    return f'<div class="pg-gallery">\n{figs}\n    </div>'


def build_builder_pages():
    P = {}
    P["digital-service-platform"] = ("Digital Service Platform | INSAI inc.",
        "Digital Platform for Service Providers from INSAI inc.",
        f"""<div class="pg">
{hero("Products", "Digital Service Platform", '<p class="pg-lead">Digital Platform - Service Providers</p>')}
  <!-- TODO: missing in archive: the old page only had the heading above -->
{contact_cta("Digital Service Platform", text="Contact Us to learn more")}
</div>""")

    ace = [WS + f for f in ("Screenshot%202022-10-27%20220807.png", "Screenshot%202022-10-27%20221647.png",
                            "Screenshot%202022-10-27%20222808.png", "Screenshot%202022-10-27%20230045.png")]
    P["ace-lumber-minerals"] = ("ACE - Lumber/Minerals | INSAI inc.",
        "ACE is an industry-specific, cloud-based ERP lumber inventory software for lumberyards, building materials dealers, and minerals dealers.",
        f"""<div class="pg">
  <!-- TODO: the old page's tagline was cut off in the archive: "An inventory management system for lumberyards, minerals imp" -->
{hero("Products", "ACE - Lumber/Minerals", '<p class="pg-lead">ACE is an industry-specific, cloud-based ERP lumber inventory software for lumberyards, building materials dealers, and minerals dealers.</p>', img_tag(ace[0], "ACE screenshot"))}
  <section class="pg-section pg-card">
    {lst(["Allowing firms to securely Trade, Track and Settle Inventory digitally.",
          "Firms relying on costly and inefficient manual processes can transact on platform with Verified Counterparties",
          "Buyers also can Access New Markets and Lower Operational Risks with no additional fixed costs, reduced transaction and execution costs",
          "Access Certified Appraisal Documents from accredited third parties",
          "Access Certified Credit Documents like Letters of Credit and other financial instruments"])}
  </section>
  <section class="pg-section" aria-labelledby="details-h">
    <h2 id="details-h">Details</h2>
    {gallery(ace[1:], "ACE")}
  </section>
{contact_cta("ACE - Lumber/Minerals", text="Contact Us to learn more")}
</div>""")

    P["mpay-treat-now-paylater"] = ("MPay - Treat Now PayLater | INSAI inc.",
        "Enabling digital lending and scheduled payment for care providers, clinics and private practice.",
        f"""<div class="pg">
{hero("Healthcare Payments Innovation", "MPay - Treat Now PayLater", '<p class="pg-lead">Enabling digital lending and scheduled payment for care providers, clinics and private practice.</p>', img_tag(WS + "Screenshot%202022-10-12%20232549.png", "MPay screenshot"))}
  <section class="pg-section pg-grid">
    <div class="pg-card">
      <h2>Additional Information</h2>
      <p>Integrated with credit bureaus, EMRs/EHRs, benefits providers and lenders to provide risk adjudication, advanced decisioning and expanded funds disbursement.</p>
      <p>Additional features include authentication, fraud analysis, income verification, AI based document analysis and more</p>
    </div>
    <div class="pg-card">
      <h2>Revolutionary healthcare payment platform that simplifies patient payments.</h2>
      {lst(["Flexible patient payment plans", "Integrated healthcare provider dashboard",
            "Automated payment processing", "Real-time eligibility verification"])}
    </div>
  </section>
  <section class="pg-section pg-card">
    <p>Integrated with Equifax, Telus PS, Alayacare and multiple insurance/payment rails networks</p>
    <a class="btn" href="{mailto(SALES_EMAIL, 'MPay - Treat Now PayLater')}">Learn More</a>
  </section>
</div>""")

    deacon = [WS + f for f in ("Screen%20Shot%202022-11-14%20at%2011.30.05%20PM.png",
                               "Screen%20Shot%202022-11-14%20at%2011.19.35%20PM.png",
                               "Screen%20Shot%202022-11-14%20at%2011.23.17%20PM.png")]
    P["deacon-scoring"] = ("Deacon Scoring | INSAI inc.",
        "DEACON: adjudicate traditional and digital assets (BETA).",
        f"""<div class="pg">
{hero("Products", "DEACON - Adjudicate traditional and digital assets (BETA)", '''<!-- TODO: dates below are from the old site and are in the past; update or remove -->
      <p class="pg-lead">Whitepaper available Jan 2023</p>
      <p class="pg-lead">Go Live in Feb 2023</p>''', img_tag(deacon[0], "Deacon screenshot"))}
  <section class="pg-section">
    {gallery(deacon[1:], "Deacon")}
  </section>
  {cta("Find out more", "", "Find out more", mailto(SALES_EMAIL, "Deacon Scoring"))}
</div>""")

    P["digital-health-platform"] = ("Digital Health Platform | INSAI inc.",
        "CareHub: integrated healthcare management platform for digital transformation.",
        f"""<div class="pg">
{hero("Digital Health Solution", "Digital Health", '<p class="pg-lead">CareHub - Digital Health Solution. Integrated healthcare management platform for digital transformation.</p>')}
  <section class="pg-section pg-card">
    {lst(["Patient engagement tools", "Clinical workflow automation", "Healthcare data analytics", "Compliance and security features"])}
  </section>
{contact_cta("Digital Health Platform")}
</div>""")

    P["avon-ai-biz-analyst"] = ("Avon.AI - Biz Analyst | INSAI inc.",
        "Avon is your AI-powered business systems analyst, designed to optimize your business operations and drive efficiency.",
        f"""<div class="pg">
{hero("AI Enabled Digital Worker", "Avon: Your AI Business Systems Analyst", '''<p class="pg-lead">Optimize your business operations with Avon.AI</p>
      <p>Avon is your AI-powered business systems analyst, designed to optimize your business operations and drive efficiency. By customizing to your business, Avon helps you identify improvement areas, streamline workflows, and make data-driven decisions.</p>''')}
  <section class="pg-section" aria-labelledby="features-h">
    <h2 id="features-h">Key Features:</h2>
    <div class="pg-grid">
      <div class="pg-card"><h3>Process Mapping and Optimization</h3><p>Map business processes to eliminate bottlenecks and improve efficiency.</p></div>
      <div class="pg-card"><h3>Requirement Gathering and Documentation</h3><p>Efficiently capture and document business requirements for system development or enhancements.</p></div>
      <div class="pg-card"><h3>System Integration</h3><p>Analyze system compatibility and recommend integration solutions to improve data flow and collaboration.</p></div>
      <div class="pg-card"><h3>Root Cause Analysis</h3><p>Identify underlying causes of operational issues and recommend corrective actions.</p></div>
    </div>
  </section>
  <section class="pg-section pg-card">
    <p>Avon is your customized AI powered business analyst driving operational excellence.</p>
    <p><strong>Optimize your business operations. Try Avon today.</strong></p>
  </section>
  {cta("Ready to get started?", "Contact us today to schedule a Demo", "Request A Demo",
       mailto(EMAIL, "Demo request: Avon.AI", "Name:\nOrganization Name:\n"), "Opens your email app.")}
</div>""")

    P["sakoon-ai-digiinsurance"] = ("Sakoon AI - DigiInsurance | INSAI inc.",
        "Sakoon AI: AI Powered Insurance Marketplace for Brokers, MGAs, Carriers and more.",
        f"""<div class="pg">
{hero("AI Enabled Digital Worker", "Sakoon AI - DigiInsurance", '<p class="pg-lead">AI Powered Insurance Marketplace for Brokers, MGAs, Carriers and more.</p>', img_tag(WS + "blob-17e40fd.png", "Sakoon AI"))}
{contact_cta("Sakoon AI - DigiInsurance")}
</div>""")

    P["careers"] = ("Careers | INSAI inc.",
        "We're hiring! Join the INSAI team: open positions and how to apply.",
        f"""<div class="pg">
{hero("Careers", "We're Hiring!", '<p class="pg-lead">Join Our Team</p>')}
  <!-- TODO: openings below are from the May 2026 snapshot; confirm they are still open -->
  <section class="pg-section pg-card" aria-labelledby="jobs-h">
    <h2 id="jobs-h">We're hiring</h2>
    {lst(["Business Analyst (Singapore).", "Implementation specialist (Healthcare) (Canada)",
          "QA Analyst (Remote)", "Head of Sales (North America)"])}
  </section>
  {cta("Apply Now", "If you're interested in one of our open positions, start by applying here and attaching your resume.",
       "Apply Now", mailto(EMAIL, "Job application", "Position:\nName:\nPhone:\n\n(Please attach your resume.)\n"),
       "Opens your email app. Please attach your resume.")}
</div>""")

    team = TEAM
    cards = "\n".join(f"""      <li class="pg-card team-card">
        <div class="team-avatar" aria-hidden="true">{"".join(w[0] for w in n.split()[:2])}</div>
        <h2 style="font-size:1.25rem;margin:0">{esc(n)}</h2>{f'{chr(10)}        <p class="pg-note" style="margin:.25rem 0 0">{r}</p>' if r else ""}
        <p style="margin:.75rem 0 0"><a href="mailto:{e}">{e}</a><a href="{esc(li)}" rel="noopener" target="_blank">LinkedIn<span class="visually-hidden"> profile of {esc(n)} (opens in a new tab)</span></a></p>
      </li>""" for n, r, e, li in team)
    P["team"] = ("Team | INSAI inc.", "Meet the INSAI inc. team.",
        f"""<div class="pg">
{hero("Team", "About Us", "")}
  <ul class="team-grid" role="list">
{cards}
  </ul>
</div>""")

    maps = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote_plus(OFFICES[0])
    offices = "\n".join(f"        <li>{esc(o)}</li>" for o in OFFICES)
    P["contact-us"] = ("Contact Us | INSAI inc.",
        "Questions or comments? Tell us more about your project. INSAI inc. offices in Mississauga, Ontario and Dubai.",
        f"""<div class="pg">
{hero("Contact Us", "Questions or Comments?", '<p class="pg-lead">We know that our clients have unique needs and circumstances. Tell us more about your project, and we will get back to you soon with some ideas of how we can address those circumstances while creating the most stable software possible.</p>')}
  <section class="pg-section pg-grid">
    <div class="pg-card">
      <h2>INSAI inc.</h2>
      <ul class="office-list">
{offices}
      </ul>
      <p>Phone: <a href="tel:{PHONE_TEL}">{PHONE}</a><br>Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
      <a class="btn btn-ghost" href="{esc(maps)}" rel="noopener" target="_blank">Get directions</a>
    </div>
    <div class="pg-card">
      <h2>Contact Us</h2>
      <p>Send us your name and what your deadline is, and we will get back to you soon.</p>
      <a class="btn" href="{esc(mailto(EMAIL, 'Website enquiry', 'Name:' + chr(10) + 'What is your deadline?' + chr(10)))}">Contact Us</a>
      <p class="pg-note">Opens your email app.</p>
    </div>
  </section>
</div>""")

    for slug, (title, desc, main) in P.items():
        c = detail_pages.load(slug)
        if c:
            title, desc = c["title"], c["meta_description"]
            main = detail_pages.render(c, sys.modules[__name__], with_hero=True)
        write(f"{slug}/index.html", page(slug, title, desc, main))


# ---------------------------------------------------------------- extras
OLD_PATHS = {  # old or encoded URLs -> new page
    "/ace-lumber/minerals": "/ace-lumber-minerals/",
    "/agency/clinic-referral": "/agency-clinic-referral/",
    "/the-hub-case-management": "/carematch/",
    "/digital-queueing-lobby-1": "/",
    "/m/account": "/",
}


def redirect_page(target):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Redirecting</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{BASE}{target}">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}" + location.search + location.hash);</script>
</head>
<body><p>This page has moved to <a href="{target}">{BASE}{target}</a>.</p></body>
</html>
"""


def build_extras():
    # Redirects for the old encoded paths (ace-lumber%2Fminerals, agency%2Fclinic-referral):
    # servers that decode %2F look in ace-lumber/minerals/, others look for the literal name.
    for old, new in OLD_PATHS.items():
        if old in ("/digital-queueing-lobby-1", "/m/account"):
            continue
        write(old.lstrip("/") + "/index.html", redirect_page(new))
        if "/" in old.strip("/"):
            write(old.strip("/").replace("/", "%2F") + "/index.html", redirect_page(new))

    js_map = json.dumps(OLD_PATHS)
    main = f"""<div class="pg">
{hero("404", "Page not found", '<p class="pg-lead">The page you are looking for is not here. Try the menu above, or go back to the home page.</p>')}
  <div class="btn-row" style="justify-content:flex-start"><a class="btn" href="/">Home</a><a class="btn btn-ghost" href="/contact-us/">Contact Us</a></div>
</div>
<script>
(function () {{
  var map = {js_map};
  var p = location.pathname;
  try {{ p = decodeURIComponent(p); }} catch (e) {{}}
  p = p.replace(/\\/+$/, "").toLowerCase();
  if (map[p]) location.replace(map[p]);
}})();
</script>"""
    write("404.html", page("404", "Page not found | INSAI inc.", "The page you are looking for could not be found.", main, noindex=True)
          .replace(f'<link rel="canonical" href="{BASE}/404/">\n', ""))

    slugs = [""] + [s for s, _ in PRODUCTS + WORKERS + ABOUT]
    urls = "\n".join(f"  <url><loc>{BASE}/{s + '/' if s else ''}</loc><lastmod>{TODAY}</lastmod></url>" for s in slugs)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    write("CNAME", "insai.ca\n")
    write(".nojekyll", "")

    write("assets/img/placeholder.svg", """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 100" role="img" aria-label="Image unavailable">
<rect width="160" height="100" rx="8" fill="#eeeeee"/>
<g fill="none" stroke="#b5b5b5" stroke-width="3" stroke-linejoin="round"><rect x="58" y="32" width="44" height="36" rx="4"/><path d="M62 64l12-14 9 10 6-6 9 10"/></g>
<circle cx="90" cy="42" r="4" fill="#b5b5b5"/>
</svg>
""")

    fav = img_path(FAVICON_URL)
    png = os.path.join(IMG_DIR, "favicon.png")
    if fav:
        subprocess.run(["sips", "-s", "format", "png", "-z", "64", "64", os.path.join(SITE, fav.lstrip("/")), "--out", png],
                       check=True, capture_output=True)
    else:
        print("favicon missing from archive: writing a plain one")
        write("assets/img/favicon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#000"/><text x="32" y="44" font-family="Montserrat,Arial,sans-serif" font-size="34" font-weight="700" fill="#fff" text-anchor="middle">i</text></svg>\n')
        subprocess.run(["sips", "-s", "format", "png", os.path.join(IMG_DIR, "favicon.svg"), "--out", png], check=True, capture_output=True)
    r = subprocess.run(["sips", "-s", "format", "ico", png, "--out", os.path.join(SITE, "favicon.ico")], capture_output=True)
    if r.returncode != 0:
        shutil.copyfile(png, os.path.join(SITE, "favicon.ico"))


def main():
    load_images()
    for name in ("index", "carematch", "agency-clinic-referral", "norma-ai-legal-admin",
                 "elba-ai-finance-analyst", "mona-ai-project-manager", "davi-ai-product-manager"):
        build_custom(name)
    build_builder_pages()
    build_extras()
    # Guard rails: no remote archive images, no GoDaddy leftovers, no em dashes.
    bad = []
    for dp, _, fs in os.walk(SITE):
        for f in fs:
            if f.endswith((".html", ".css", ".js", ".xml", ".txt")):
                t = open(os.path.join(dp, f), encoding="utf-8").read()
                for pat in ("wsimg.com", "postimg.cc", "godaddy", "recaptcha", "—", "/api/placeholder"):
                    if pat in t.lower():
                        bad.append((os.path.relpath(os.path.join(dp, f), SITE), pat))
    print("leftovers:", bad or "none")


if __name__ == "__main__":
    main()
