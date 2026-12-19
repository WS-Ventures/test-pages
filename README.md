# test-pages

One public static site with one folder per venture test business (domain wehelpforless.com, bought on Cloudflare; John, Dec 2, 2026). Served by GitHub Pages from `Main`.

Rules (ventures-lab CLAUDE.md and gtm): a test page goes live only under John's yes on its packet; the brand is the venture's, never John's name or Wyatt Sparks, and Wyatt Sparks Limited is named only as the data holder; static pages may include lightweight inquiry or mockup-request forms posting to shop-api.wehelpforless.com (documented in `/privacy/`); every page counts visits (John, Dec 9, 2026: "we will want to track each page"): it loads `/visits.js`, which sets no cookies, with `<script src="/visits.js" defer></script>` in its head, and a page with its own privacy notice or privacy line says so in the standard words, linked to `/privacy/`; no page says "no tracking" or "collects nothing", and no other third-party call is added without John's yes; every test page stays noindex until the custom domain is live and the page has real, unique content. Each page gets unique copy, a self-referencing canonical once the domain is set, Service schema on the page and Organization schema once on the home page. No payments ever run here.

The parent pages (home, `about/`, `terms/`) are indexable and listed in `sitemap.xml`; venture test pages stay noindex and out of the sitemap until their packet says otherwise.

Official tagline, site hierarchy, and scaling rules live in [PLAN.md](PLAN.md), and the cross-category build and craft process lives in [SITE-BUILDER-PLAYBOOK.md](SITE-BUILDER-PLAYBOOK.md):
- **Tagline:** "Less time, less effort, less money. Less friction to say yes."
- **Priority order (tie-breaker):** 1. Customer first, less friction to say yes. 2. SEO and AEO. 3. Beauty, elegance, and branding.
- **SEO and AEO standard:** Every live page exposes plain crawlable HTML offer facts, short Q&As, and matching JSON-LD schema (`Organization` with `slogan`, `ItemList`, `Service`, `FAQPage`, `BreadcrumbList`).
- **CI check:** GitHub Actions runs `python3 scripts/build_site.py --check` on every pull request and push to `Main` via `.github/workflows/site-check.yml`.
