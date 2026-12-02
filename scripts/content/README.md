# Page content files

Each `<slug>.json` here drives one detailed page. `scripts/build_site.py` renders them with
`scripts/detail_pages.py`. `carematch.json` is the reference example: match its depth and tone.

## Schema (all strings plain text, no HTML)

| Key | Shape | Notes |
|---|---|---|
| slug, product | string | product = short name used in buttons and email subjects |
| title | string | `<title>`, ends with ` \| INSAI inc.`, under ~70 chars ideally |
| meta_description | string | 140 to 160 characters |
| tagline | string | one line, shown on "Related products" cards |
| eyebrow, h1, lead | string | hero (not shown on pages that open with the owner's custom block) |
| highlights | 3 to 5 short strings | hero chips |
| spec | list of [label, value] | 4 rows, "At a glance" card |
| problem | {title, intro, before_label, before[5], after_label, after[5]} | before/after compare |
| audiences | {title, intro, items[4]: {tag, name, text}} | industries and buyers |
| features | {title, intro, items[6-8]: {name, text, points[3]}} | the dense part |
| workflow | {title, intro, steps[4-5]: {name, text}} | |
| api | {title, intro, endpoints[5-7]: {method, path, text}, python, curl, webhook} | method: GET/POST/PATCH/DELETE/WEBHOOK; webhook is a JSON payload string |
| integrations | optional {title, intro, items: {name, text}} | only systems named in the original copy |
| security | {title, intro, items[4]: {name, text}} | |
| media | optional {title, intro, items: {url, alt, caption}} | original image URLs only |
| rollout | {title, intro, phases[4]: {name, text, points[3]}} | Discovery, Prototype, Pilot, Scale |
| faq | list of 5 {q, a} | |
| related | 3 slugs | |
| cta | {title, text} | |

## Content rules

- Keep every sentence of the page's original copy (from `recovered/content/<slug>.txt` or the owner's custom block) somewhere on the page, word for word.
- No invented numbers: no percentages, multipliers, counts of customers, time savings, prices, or durations. Dates and numbers inside code samples are fine.
- No customer, partner or employee names. The client strip is added by the renderer.
- Name third-party systems only if they appear in the original copy or the README of the product's facts.
- No compliance or certification claims (SOC 2, ISO 27001, HIPAA/PHIPA "compliant", etc.). Describing an industry's regulations as context is fine.
- API samples are illustrative (the renderer labels them). Base URL `https://api.insai.ca/v1`, key from `INSAI_API_KEY`, Python uses `requests`.
- No em dashes or en dashes. Use commas, colons or periods. Canadian/US neutral spelling.
- Plain, specific language. No "revolutionary", "cutting-edge", "seamless", "unlock", "empower" in new copy.
