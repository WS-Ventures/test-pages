# Plan: wehelpforless.com at thousands of services

Status: plan, not built. Written Dec 4, 2026 after John's direction: the site will hold thousands of one-page businesses, built slowly. Nothing here changes the live rules in README.md (a page goes public only under its packet's yes; test pages stay noindex until then).

## What stays
- **One folder per service, flat URL:** `/<service>/` (as `/league-desk/`, `/draftdesk/`). Short and stable, never nested under a category, so a service can change category without a redirect. A slug is never reused.
- **Each service owns its page and look.** The parent site owns only the shared chrome: brand bar, footer, terms, about.

## What gets added, in order, as the count grows

| When | Add | Why |
|---|---|---|
| Next service (3+) | `services.json`: one row per service (slug, name, one-line promise, price line, audience, area, status draft/live/retired, indexable yes/no, packet link). A build script writes the home list, the ItemList schema and `sitemap.xml` from it. | One source of truth; no hand-edited lists drifting apart. |
| 10+ | Area hubs at `/for/<area>/`, following the mission: home and family, friends and groups, work and business, health and self, money and paperwork. Each hub has its own intro copy and lists its live services. Home shows the areas plus a few featured services. | Home cannot list thousands. Hubs give search engines and buyers a way in. |
| 50+ | `/services/` A to Z index with a static search box that reads `services.json` (no tracking, no backend). | Findability without a server. |
| 1,000+ | Split `sitemap.xml` into a sitemap index by area. The build fails if any live page lacks a unique title, description, canonical or Service schema. | Sitemap limits and quality checks at scale. |

## Guards (SEO and trust at scale)
- **No thin or templated pages.** Google treats mass-produced near-duplicate pages as scaled content abuse, which can sink the whole domain. A service is listed and indexable only when its page has real, unique copy, a price, a delivery date and a packet yes. Drafts stay noindex and out of the sitemap and hubs.
- **Retired services** keep a short page that says it closed and links to its hub (noindex), so old links never hit a bare 404.
- **Shared promises live in one place** (terms). Service pages link to them and never state different ones.
- **Search Console:** add `wehelpforless.com` as a domain property (DNS record in Cloudflare) so sitemaps can be submitted and the Thursday SEO check can cover it.
