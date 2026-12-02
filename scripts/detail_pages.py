"""Render the detailed product / company pages from scripts/content/<slug>.json.

Used by build_site.py. Each JSON file is plain data (see scripts/content/README.md for the schema);
this module only turns it into HTML with the shared dp-* components in site/assets/css/site.css.
"""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(HERE, "content")

# Named on the old site's "Our Clients and Partners" logo wall; confirmed by the owner for public use.
CLIENTS = ["SJTCC", "Sherbourne Health", "HATP", "TNO", "ETHP", "Trades Connect", "St. James"]

API_NOTE = ("Illustrative example: endpoint and field names show the integration pattern. "
            "The API reference, sandbox and credentials are provided during onboarding.")


def esc(s):
    return html.escape(str(s), quote=True)


def load(slug):
    p = os.path.join(CONTENT, slug + ".json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


# ------------------------------------------------------------------ syntax highlighting
PY_TOKENS = re.compile(r"""(?P<c>\#[^\n]*)|(?P<s>[rfb]?(?:\"\"\"[\s\S]*?\"\"\"|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"))|(?P<k>\b(?:import|from|def|return|for|in|if|elif|else|with|as|class|None|True|False|try|except|raise|while|not|and|or|lambda|yield|async|await|pass|is)\b)|(?P<n>\b\d+(?:\.\d+)?\b)|(?P<f>\b[A-Za-z_][A-Za-z0-9_]*(?=\())""")
JSON_TOKENS = re.compile(r"""(?P<f>"(?:\\.|[^"\\])*"(?=\s*:))|(?P<s>"(?:\\.|[^"\\])*")|(?P<k>\b(?:true|false|null)\b)|(?P<n>-?\b\d+(?:\.\d+)?\b)""")
SH_TOKENS = re.compile(r"""(?P<c>\#[^\n]*)|(?P<s>'[^']*'|"(?:\\.|[^"\\])*")|(?P<k>\bcurl\b)|(?P<f>(?<=\s)-{1,2}[A-Za-z-]+)""")
CLS = {"c": "tok-c", "s": "tok-s", "k": "tok-k", "n": "tok-n", "f": "tok-f"}


def highlight(code, rx):
    out, pos = [], 0
    for m in rx.finditer(code):
        out.append(esc(code[pos:m.start()]))
        out.append(f'<span class="{CLS[m.lastgroup]}">{esc(m.group(0))}</span>')
        pos = m.end()
    out.append(esc(code[pos:]))
    return "".join(out)


# ------------------------------------------------------------------ components
def head(kicker, title, intro=""):
    i = f"\n      <p>{esc(intro)}</p>" if intro else ""
    return f"""    <div class="dp-head">
      <p class="dp-kicker">{esc(kicker)}</p>
      <h2>{esc(title)}</h2>{i}
    </div>"""


def section(id_, kicker, title, intro, body, band):
    cls = "dp-band" if band else ""
    return f"""<div class="{cls}">
  <section class="dp-section" id="{id_}" aria-labelledby="{id_}-h">
{head(kicker, title, intro).replace('<h2>', f'<h2 id="{id_}-h">', 1)}
{body}
  </section>
</div>"""


def cards(items, numbered=False, tag_key=None):
    out = []
    for i, it in enumerate(items, 1):
        num = f'<span class="dp-num" aria-hidden="true">{i:02d}</span>' if numbered else ""
        tag = f'<span class="dp-tag">{esc(it[tag_key])}</span>' if tag_key and it.get(tag_key) else ""
        pts = ""
        if it.get("points"):
            pts = "\n        <ul>" + "".join(f"<li>{esc(p)}</li>" for p in it["points"]) + "</ul>"
        out.append(f"""      <article class="dp-card">{num}{tag}
        <h3>{esc(it['name'])}</h3>
        <p>{esc(it['text'])}</p>{pts}
      </article>""")
    return "\n".join(out)


def integration_cards(items):
    return "\n".join(f'      <article class="dp-card dp-int"><span class="dp-int-mark" aria-hidden="true">{esc(it["name"][:1])}</span>'
                     f'<div><h3>{esc(it["name"])}</h3><p>{esc(it["text"])}</p></div></article>' for it in items)


def json_ld(c, h):
    crumbs = [{"@type": "ListItem", "position": 1, "name": "Home", "item": h.BASE + "/"},
              {"@type": "ListItem", "position": 2, "name": c.get("product", c["h1"]), "item": f"{h.BASE}/{c['slug']}/"}]
    data = [{"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs}]
    if not c.get("kind"):
        data.append({"@context": "https://schema.org", "@type": "SoftwareApplication", "name": c.get("product", c["h1"]),
                     "applicationCategory": "BusinessApplication", "operatingSystem": "Web",
                     "description": c["meta_description"], "url": f"{h.BASE}/{c['slug']}/",
                     "publisher": {"@type": "Organization", "name": "INSAI inc.", "url": h.BASE + "/"}})
    if c.get("faq"):
        data.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in c["faq"]]})
    return "".join(f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False).replace("</", "<\\/")}</script>' for d in data)


def hero(c, h):
    chips = "".join(f"<li>{esc(x)}</li>" for x in c.get("highlights", []))
    spec = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in c.get("spec", []))
    return f"""<section class="dp-hero" aria-labelledby="page-h">
  <div class="dp-hero-inner">
    <div>
      <span class="dp-pill">{esc(c['eyebrow'])}</span>
      <h1 id="page-h">{esc(c['h1'])}</h1>
      <p class="dp-lead">{esc(c['lead'])}</p>
      <ul class="dp-chips" aria-label="Highlights">{chips}</ul>
      <div class="btn-row">{cta_buttons(c, h)}</div>
    </div>
    <aside class="dp-spec" aria-label="At a glance">
      <h2>At a glance</h2>
      <dl>{spec}</dl>
    </aside>
  </div>
</section>"""


def cta_buttons(c, h):
    product = c.get("product", c["h1"])
    if c.get("kind") == "careers":
        return (f'<a class="btn" href="#roles">See open roles</a>'
                f'<a class="btn btn-ghost" href="{esc(h.mailto(h.EMAIL, "Job application", "Position:" + chr(10) + "Name:" + chr(10) + "Phone:" + chr(10) + chr(10) + "(Please attach your resume.)" + chr(10)))}">Apply by email</a>')
    if c.get("kind") == "contact":
        return (f'<a class="btn" href="{esc(h.mailto(h.EMAIL, "Website enquiry", "Name:" + chr(10) + "Organization:" + chr(10) + "What is your deadline?" + chr(10)))}">Email us</a>'
                f'<a class="btn btn-ghost" href="tel:{h.PHONE_TEL}">Call {h.PHONE}</a>')
    api = '<a class="btn btn-ghost" href="#api">View the API</a>' if c.get("api") else '<a class="btn btn-ghost" href="/contact-us/">Contact us</a>'
    return f'<a class="btn" href="#get-started">Request a demo</a>{api}'


def trust():
    names = "".join(f"<li>{esc(n)}</li>" for n in CLIENTS)
    return f"""<section class="dp-trust" aria-label="Clients and partners">
  <div class="dp-trust-inner">
    <p>Our clients and partners</p>
    <ul>{names}</ul>
  </div>
</section>"""


def subnav(items):
    links = "".join(f'<li><a href="#{i}">{esc(label)}</a></li>' for i, label in items)
    return f'<nav class="dp-subnav" aria-label="On this page"><ul>{links}</ul></nav>'


def api_block(a, slug):
    rows = "".join(
        f'<tr><td><span class="dp-method {esc(e["method"].lower())}">{esc(e["method"])}</span></td>'
        f'<td><code>{esc(e["path"])}</code><br><span>{esc(e["text"])}</span></td></tr>' for e in a["endpoints"])
    tabs, panes = [], []
    samples = [("python", "Python", a.get("python"), PY_TOKENS), ("curl", "cURL", a.get("curl"), SH_TOKENS),
               ("webhook", "Webhook", a.get("webhook"), JSON_TOKENS)]
    first = True
    for key, label, code, rx in samples:
        if not code:
            continue
        pid = f"code-{slug}-{key}"
        tabs.append(f'<button type="button" role="tab" id="{pid}-tab" aria-controls="{pid}" aria-selected="{str(first).lower()}" tabindex="{0 if first else -1}">{label}</button>')
        hidden = "" if first else " hidden"
        panes.append(f'<pre id="{pid}" role="tabpanel" aria-labelledby="{pid}-tab" tabindex="0"{hidden}><code>{highlight(code.rstrip(), rx)}</code></pre>')
        first = False
    return f"""    <div class="dp-api">
      <div>
        <table class="dp-endpoints">
          <caption class="visually-hidden">Example API endpoints</caption>
          <thead><tr><th scope="col">Method</th><th scope="col">Endpoint</th></tr></thead>
          <tbody>{rows}</tbody>
        </table>
        <p class="dp-note">{esc(a.get('note', API_NOTE))}</p>
      </div>
      <div class="dp-code">
        <div class="dp-tabs" role="tablist" aria-label="Code samples">{''.join(tabs)}</div>
        {''.join(panes)}
      </div>
    </div>"""


def gallery(media, h):
    figs = []
    for m in media:
        figs.append(f"<figure>{h.img_tag(m['url'], m['alt'])}<figcaption>{esc(m['caption'])}</figcaption></figure>")
    return '    <div class="dp-gallery">' + "".join(figs) + "</div>"


def missing_media_note(media, h):
    """Screens that were not archived: leave a TODO for the owner instead of a row of placeholders."""
    names = ", ".join(m["url"].rsplit("/", 1)[-1].replace("%20", " ") for m in media if not h.img_path(m["url"]))
    return f"<!-- TODO: missing image(s) not recovered from the archive, add when available: {esc(names)} -->" if names else ""


def related(slugs, h):
    labels = dict(h.PRODUCTS + h.WORKERS + h.ABOUT)
    out = []
    for s in slugs:
        c = load(s) or {}
        out.append(f'<a href="/{s}/">{esc(labels.get(s, s))}<span>{esc(c.get("tagline", ""))}</span></a>')
    return '    <div class="dp-related">' + "".join(out) + "</div>"


def people(h):
    out = []
    for name, role, email, li in h.TEAM:
        initials = "".join(w[0] for w in name.split()[:2])
        r = f"<p>{esc(role)}</p>" if role else ""
        out.append(f"""      <li class="dp-person">
        <div class="team-avatar" aria-hidden="true">{initials}</div>
        <h3>{esc(name)}</h3>{r}
        <a href="mailto:{email}">{email}</a><a href="{esc(li)}" rel="noopener" target="_blank">LinkedIn<span class="visually-hidden"> profile of {esc(name)} (opens in a new tab)</span></a>
      </li>""")
    return '    <ul class="dp-people" role="list">\n' + "\n".join(out) + "\n    </ul>"


def roles(items, h):
    out = []
    for r in items:
        href = h.mailto(h.EMAIL, f"Application: {r['name']}", "Name:\nPhone:\nLinkedIn:\n\n(Please attach your resume.)\n")
        pts = "".join(f"<li>{esc(p)}</li>" for p in r.get("points", []))
        out.append(f"""      <article class="dp-card">
        <span class="dp-tag">{esc(r['location'])}</span>
        <h3>{esc(r['name'])}</h3>
        <p>{esc(r['text'])}</p>
        <ul>{pts}</ul>
        <p style="margin-top:1.1rem"><a class="btn" href="{esc(href)}">Apply for this role</a></p>
      </article>""")
    return '    <div class="dp-grid dp-grid-2">\n' + "\n".join(out) + "\n    </div>"


def routes(items, h):
    out = []
    for r in items:
        href = h.mailto(r.get("email", h.EMAIL), r["subject"], r.get("body", "Name:\nOrganization:\n"))
        out.append(f"""      <article class="dp-card">
        <h3>{esc(r['name'])}</h3>
        <p>{esc(r['text'])}</p>
        <p style="margin-top:1.1rem"><a class="btn btn-ghost" href="{esc(href)}">{esc(r['label'])}</a></p>
      </article>""")
    offices = "".join(f"<li>{esc(o)}</li>" for o in h.OFFICES)
    out.append(f"""      <article class="dp-card">
        <h3>Offices</h3>
        <ul>{offices}</ul>
        <p style="margin-top:1rem">Phone: <a href="tel:{h.PHONE_TEL}">{h.PHONE}</a><br>Email: <a href="mailto:{h.EMAIL}">{h.EMAIL}</a></p>
      </article>""")
    return '    <div class="dp-grid">\n' + "\n".join(out) + "\n    </div>"


def cta_band(c, h):
    t = c.get("cta", {})
    title = t.get("title", "See it with your own workflows")
    text = t.get("text", "Book a working session with the INSAI team. Bring a real process and we will map it with you.")
    product = c.get("product", c["h1"])
    kind = c.get("kind")
    if kind in ("careers", "contact", "team"):
        return f"""<section class="dp-cta" id="get-started" aria-label="Get started">
  <div class="dp-cta-inner">
    <div><h2>{esc(title)}</h2><p>{esc(text)}</p></div>
    <div class="btn-row">{cta_buttons(c, h)}</div>
  </div>
</section>"""
    perks = "".join(f"<li>{esc(x)}</li>" for x in t.get("perks", [
        "A walkthrough built around your process, not a generic demo",
        "Answers on integrations, data and rollout from the team that builds it",
        "A recommended pilot scope you can take to your stakeholders"]))
    sid = f"gs-{c['slug']}"
    return f"""<section class="dp-cta" id="get-started" aria-labelledby="{sid}-h">
  <div class="dp-cta-inner dp-cta-form">
    <div>
      <p class="dp-kicker" style="color:#a3a3a3">Get started</p>
      <h2 id="{sid}-h">{esc(title)}</h2>
      <p>{esc(text)}</p>
      <ul class="dp-perks">{perks}</ul>
    </div>
    <form class="dp-form" data-mailto="{esc(h.EMAIL)}" data-product="{esc(product)}" novalidate>
      <div class="dp-field"><label for="{sid}-name">Full name</label><input id="{sid}-name" name="name" autocomplete="name" required></div>
      <div class="dp-field"><label for="{sid}-email">Work email</label><input id="{sid}-email" name="email" type="email" autocomplete="email" required></div>
      <div class="dp-field"><label for="{sid}-org">Organization</label><input id="{sid}-org" name="organization" autocomplete="organization" required></div>
      <div class="dp-field"><label for="{sid}-role">Role <span>(optional)</span></label><input id="{sid}-role" name="role" autocomplete="organization-title"></div>
      <div class="dp-field dp-field-wide"><label for="{sid}-msg">What would you like to see? <span>(optional)</span></label><textarea id="{sid}-msg" name="message" rows="3"></textarea></div>
      <button class="btn" type="submit">Request a demo of {esc(product)}</button>
      <p class="dp-form-note" role="status" aria-live="polite">Opens your email app with your details filled in, addressed to {esc(h.EMAIL)}.</p>
    </form>
  </div>
</section>
<div class="dp-sticky" hidden>
  <span>{esc(product)}</span>
  <a class="btn" href="#get-started">Request a demo</a>
</div>"""


# ------------------------------------------------------------------ page body
def render(c, h, with_hero=True):
    slug = c["slug"]
    parts, nav = [], []
    if with_hero:
        parts.append(hero(c, h))
    parts.append(trust())

    blocks = []  # (id, nav label, kicker, title, intro, body)
    if c.get("people"):
        blocks.append(("people", "People", "Team", c["people"]["title"], c["people"].get("intro", ""), people(h)))
    if c.get("problem"):
        p = c["problem"]
        body = (f'    <div class="dp-compare"><div><h3>{esc(p.get("before_label", "Today"))}</h3><ul>'
                + "".join(f"<li>{esc(x)}</li>" for x in p["before"])
                + f'</ul></div><div><h3>{esc(p.get("after_label", "With " + c.get("product", "INSAI")))}</h3><ul>'
                + "".join(f"<li>{esc(x)}</li>" for x in p["after"]) + "</ul></div></div>")
        blocks.append(("why", "Why", "The problem", p["title"], p.get("intro", ""), body))
    if c.get("benefits"):
        b = c["benefits"]
        items = "".join(f'<article class="dp-benefit"><h3>{esc(x["name"])}</h3><p>{esc(x["text"])}</p></article>' for x in b["items"])
        blocks.append(("benefits", "Benefits", "Benefits", b["title"], b.get("intro", ""), f'    <div class="dp-benefits">{items}</div>'))
    if c.get("audiences"):
        a = c["audiences"]
        blocks.append(("who", "Who it's for", "Industries and buyers", a["title"], a.get("intro", ""),
                       '    <div class="dp-grid">\n' + cards(a["items"], tag_key="tag") + "\n    </div>"))
    if c.get("roles"):
        r = c["roles"]
        blocks.append(("roles", "Open roles", "Careers", r["title"], r.get("intro", ""), roles(r["items"], h)))
    if c.get("routes"):
        r = c["routes"]
        blocks.append(("reach", "Reach us", "Contact", r["title"], r.get("intro", ""), routes(r["items"], h)))
    if c.get("features"):
        f = c["features"]
        inline = ""
        if not c.get("kind"):
            inline = (f'\n    <div class="dp-inline-cta"><p><strong>See these features on your own workflow.</strong> '
                      f'Bring a real process and the team will walk through it with you.</p>'
                      f'<a class="btn" href="#get-started">Request a demo</a></div>')
        blocks.append(("features", "Features", "Capabilities", f["title"], f.get("intro", ""),
                       '    <div class="dp-grid dp-grid-2">\n' + cards(f["items"]) + "\n    </div>" + inline))
    if c.get("workflow"):
        w = c["workflow"]
        steps = "".join(f"<li><h3>{esc(s['name'])}</h3><p>{esc(s['text'])}</p></li>" for s in w["steps"])
        blocks.append(("how", "How it works", "Workflow", w["title"], w.get("intro", ""), f'    <ol class="dp-steps">{steps}</ol>'))
    if c.get("integrations"):
        i = c["integrations"]
        blocks.append(("integrations", "Integrations", "Connects to", i["title"], i.get("intro", ""),
                       '    <div class="dp-grid">\n' + integration_cards(i["items"]) + "\n    </div>"))
    if c.get("api"):
        a = c["api"]
        blocks.append(("api", "API", "Integrations and API", a["title"], a.get("intro", ""), api_block(a, slug)))
    if c.get("security"):
        s = c["security"]
        blocks.append(("security", "Security", "Data and security", s["title"], s.get("intro", ""),
                       '    <div class="dp-grid">\n' + cards(s["items"]) + "\n    </div>"))
    todo = ""
    if c.get("media"):
        m = c["media"]
        have = [x for x in m["items"] if h.img_path(x["url"])]
        todo = missing_media_note(m["items"], h)
        if have:
            blocks.append(("screens", "Screens", "Product", m["title"], m.get("intro", ""), gallery(have, h)))
    if c.get("rollout"):
        r = c["rollout"]
        blocks.append(("rollout", "Rollout", "Go to market", r["title"], r.get("intro", ""),
                       '    <div class="dp-grid">\n' + cards(r["phases"], numbered=True) + "\n    </div>"))
    if c.get("faq"):
        q = "".join(f"<details><summary>{esc(x['q'])}</summary><p>{esc(x['a'])}</p></details>" for x in c["faq"])
        blocks.append(("faq", "FAQ", "FAQ", c.get("faq_title", "Questions buyers ask"), "", f'    <div class="dp-faq">{q}</div>'))
    if c.get("related"):
        blocks.append(("related", "Related", "Explore", c.get("related_title", "Related products"), "", related(c["related"], h)))

    nav = [(b[0], b[1]) for b in blocks if b[0] != "related"]
    parts.append(subnav(nav))
    if todo:
        parts.append(todo)
    for i, (id_, _, kicker, title, intro, body) in enumerate(blocks):
        parts.append(section(id_, kicker, title, intro, body, band=(i % 2 == 0)))
    parts.append(cta_band(c, h))
    parts.append(json_ld(c, h))
    return "\n".join(parts)
