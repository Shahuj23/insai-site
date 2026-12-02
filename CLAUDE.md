# insai.ca rebuild

The insai.ca site (INSAI inc.) was a GoDaddy Website Builder site that got deleted. Goal: recover it from the Wayback Machine, rebuild it as a clean static site in `site/`, host it, and point insai.ca at it with the GoDaddy API.

## Rules
- The GoDaddy token lives only in `.env`. Never print it, commit it, or paste it into a file other than `.env`.
- Ask the owner before any DNS change or anything that publishes the site. `scripts/godaddy.py` already prompts y/N.
- No em dashes in site copy.
- Don't invent content, stats, clients or people. Use only what was recovered. Mark gaps with `<!-- TODO: missing in archive -->`.

## Steps
1. **Recover**: `python3 scripts/recover.py`. Writes `recovered/` (raw pages, the custom HTML blocks, page text, images, manifest.json).
2. **Review**: read `recovered/manifest.json`. List pages with missing images (MISS) for the owner.
3. **Build `site/`**: one HTML file per page, same URLs as before (`/careers`, `/team`, ... as `careers/index.html` etc., so old links keep working).
   - `recovered/custom/*.html` are the owner's hand-written blocks. They're the main content of index, carematch, agency-clinic-referral, norma, elba, mona and davi. Reuse them nearly as they are.
   - Shared header with nav (Home, Products dropdown, AI Enabled Digital Worker dropdown, About Us > Careers/Team/Contact) and a shared footer. Base the look on the index custom block: Montserrat, black/white, rounded cards.
   - Pages that were only builder sections (avon, sakoon, careers, team, contact-us, mpay, ace, deacon, digital-*): rebuild from `recovered/content/*.txt`.
   - Copy the images into `site/assets/img/` and rewrite every wsimg.com and postimg.cc URL to local paths.
   - The GoDaddy contact forms are dead. Replace them with a `mailto:` button for now, then ask the owner whether they want Formspree or Netlify Forms.
   - Drop GoDaddy sign-in/account UI, the reCAPTCHA notice, and `digital-queueing-lobby-1` (it was only a login wall).
   - Add `404.html`, `sitemap.xml`, `robots.txt`, `CNAME` (containing `insai.ca`).
4. **Preview**: `python3 -m http.server -d site 8000`. Check every page and nav link.
5. **Host** (ask the owner which):
   - GitHub Pages (default): `gh repo create insai-site --public --source . --push`, enable Pages from `/site` (or a gh-pages branch), set the custom domain to insai.ca.
   - Netlify: `npx netlify-cli deploy --dir site --prod`.
6. **DNS**: `python3 scripts/godaddy.py check`, then `dns` to snapshot the current records (save the output to `recovered/dns-before.txt`), then `point-github-pages <user>.github.io` or `point-netlify <site>.netlify.app`. Keep MX/email records untouched.
7. **Verify**: once DNS has propagated, https://insai.ca and https://www.insai.ca load and HTTPS is enforced.

## Snapshot notes
The newest snapshots of team, digital-health, digital-service, deacon, norma and agency-clinic-referral are from Aug 2026, careers from May 2026, and the rest from Jan to Feb 2026. Very few GoDaddy-hosted images were archived. recover.py tries GoDaddy's image server first in case they're still there.
