# Plan: wehelpforless.com at thousands of services

Status: partially built (`services.json` and `scripts/build_site.py` live for the 3+ stage; 10+ area hubs, 8+ subcategories, 50+ `/services/`, and 1,000+ split sitemaps stay planned). Written Dec 4, 2026 after John's direction: the site will hold thousands of one-page businesses, built slowly. Updated Dec 18, 2026 with John's priority order, official tagline, AEO guards, and subcategory split rules. Nothing here changes the live rules in README.md (a page goes public only under its packet's yes; test pages stay noindex until then).

## Priority order (John, Dec 18, 2026)

Every site, page, taxonomy, and design decision follows this tie-breaker order:

1. **Customer first, less friction to say yes.** Official tagline: "Less time, less effort, less money. Less friction to say yes." Show the price first, what you get, the delivery date, the refund guarantee, and a real sample in plain words with the fewest clicks to say yes. Never add SEO filler or extra category clicks that slow a buyer down.
   - **Site-wide presentation rule (John, Dec 18, 2026): "Show the outcome, state the deal."** Never write a paragraph to explain what a live preview, framed storefront, stat strip, or real sample can show in 2 seconds. Cut explanatory prose aggressively, while keeping exact prices, turnaround dates, hosting/refund terms, and direct Q&As in plain crawlable HTML (never hidden only inside images) so buyers have no "what's the catch?" pause and search/AI engines can quote every offer accurately.
2. **SEO and AEO.** Search engines and AI answer engines must be able to crawl, parse, and quote every live business accurately. Keep flat `/<service>/` URLs, crawlable static HTML hubs and links, unique title/description/canonical, valid JSON-LD (`Organization` with `slogan`, `ItemList`, `Service`, `FAQPage`, `BreadcrumbList`), and plain factual blocks (who it is for, exact price, delivery date, included/excluded, area served, refund rule, where AI is used) that answer engines can cite verbatim. Never hide key offer facts behind heavy JS or decorative minimalism.
3. **Beauty, elegance, and branding.** Clean, calm, trustworthy polish above the non-negotiable floor (`design-standards.md`: WCAG AA contrast, 44px touch targets, 16px+ mobile body, 8px grid, anti-slop). Serves #1 and #2; never trades away buyer clarity or crawlability for aesthetics.

## What stays
- **One folder per service, flat URL:** `/<service>/` (as `/league-desk/`, `/draftdesk/`). Short and stable, never nested under a category, so a service can change category without a redirect. A slug is never reused.
- **Each service owns its page and look.** The parent site owns only the shared chrome: brand bar, footer, terms, about.

## Visual system and product expression (John, Dec 18, 2026)
- **Option B Warm Neighborly Craft (live house palette and type):** Warm Paper `#FAF9F6` ground, Warm Stone `#F2EFE7` alternate bands, Deep Pine Ink `#15201B`, Slate Muted `#4B544E`, Single WHFL Brand Green `#1F5F4A` (keeping Stripe, YouTube, and mark parity), unified `8px` radius, and flat `1px` `#DDD8CC` rules with no resting shadow+border stacking (`design-standards.md`).
- **Free cross-platform typography:** `Plus Jakarta Sans` (SIL Open Font License 1.1; free across Google Fonts, Google Docs, Canva, Figma, and Fourthwall) for display headings and price figures (clean unslashed numerals), paired with `Atkinson Hyperlegible Next` (`18px/1.6`) for body copy, specs, and terms.
- **Quiet House, Expressive Product:** The We Help For Less house shell stays muted and gallery-calm so each business idea's card on `/` and its own PDP pop on their own merit with product-specific stage framing (`data-stage`) and merchandising personality owned by its Hustler.

## 7-Point Studio Craft Gate (John, Dec 19, 2026)

Full cross-category rules, the Stage 0 Moment POV Brief, the "Apparel-Bias Traps Removed" table, and the 4-lens screenshot critique live in [SITE-BUILDER-PLAYBOOK.md](SITE-BUILDER-PLAYBOOK.md). Summary applied alongside `scripts/build_site.py --check`:
1. **Figure-Ground & Border Budget:** Cut box-in-a-box borders; let unified backdrop tone, spacing ratios, and hairlines carry hierarchy (while keeping structural frames where the real artifact needs them, such as a printable SOP sheet or inbox window).
2. **Undertone Harmony (60-30-10):** Every surface and artifact backdrop on a page shares one chromatic temperature native to its category (never default every business to `/custom-shop/`'s warm stone and brass).
3. **4-Step Typographic Architecture:** Tight negative tracking on display headings, wide positive tracking on micro-specs, `tabular-nums` on prices and scores, max 4 canonical font sizes (plus monospace only where software UI warrants it).
4. **Truth to Artifacts:** Default previews show the real finished artifact for that business (garment weave photo, printable 1-page SOP, realistic inbox draft with source grounding, or multi-page league paper), never generic mock decorations.
5. **Editorial Pacing (Squint Test):** Distinct visual acts alternating density and contrast tailored to the category (for example hero -> proof artifact -> dark trust/verification band -> process/FAQ -> closing action).
6. **Progressive Disclosure:** One clear decision at a time (2-tab docks, language switchers, source toggles, swatch dots, or collapsible `<details>` FAQs).
7. **Restrained Kinetic Polish:** `220ms cubic-bezier(0.22, 1, 0.36, 1)` transitions for state changes, tab switches, and subtle hover shifts, respecting `prefers-reduced-motion` and print stylesheets.

## What gets added, in order, as the count grows

| When | Add | Why |
|---|---|---|
| Next service (3+) | `services.json` and `scripts/build_site.py` (**built**): one row per service (`slug`, `name`, `one_line_promise`, `price_line`, `turnaround`, `audience`, `area`, `subarea` [null until split], `area_served`, `tags`, `status` [`draft`/`live`/`retired`], `indexable` [`true`/`false`], `packet_link`). The build script validates pages/schema and writes `sitemap.xml` from `services.json`. | One source of truth; no hand-edited lists drifting apart. |
| 10+ | Level 1 **Area hubs** at `/for/<area>/`, following the mission: `home-and-family`, `friends-and-groups`, `work-and-business`, `health-and-self`, `money-and-paperwork`. Each hub has its own intro copy and lists its live services. Home shows the areas plus a few featured services. | Home cannot list thousands. Hubs give search engines and buyers a way in. |
| 8+ live services in one area hub | Level 2 **Subcategory hubs** at `/for/<area>/<subarea>/`, added only for a cluster with at least 3 live services (never 1 or 2). Service URLs stay flat at `/<service>/`. Maximum 2 hub levels (`/for/<area>/` and `/for/<area>/<subarea>/`); never a 3rd category level. Beyond that, buyers use `/services/` search and in-hub filters. | Keeps each hub scannable while honoring Priority #1 (fewer clicks to say yes). |
| 50+ | `/services/` A to Z index with a static search box that reads `services.json` (no tracking, no backend). | Findability without a server. |
| 1,000+ | Split `sitemap.xml` into a sitemap index by area. The build fails if any live page lacks a unique title, description, canonical, `Service` schema, or required AEO offer facts. | Sitemap limits and quality checks at scale. |

## Categories and subcategories

- **Hubs organize discovery only; services stay flat.** Every business page lives at `/<service>/`. Area hubs (`/for/<area>/`) and subcategory hubs (`/for/<area>/<subarea>/`) only group links and context.
- **When a category splits into subcategories:** An area hub stays one flat list until it holds 8 or more live services. Once it reaches 8+, any distinct group with at least 3 live services gets a subcategory hub at `/for/<area>/<subarea>/`. Clusters of 1 or 2 services stay directly on the parent area hub so there are never thin hubs.
- **Two-level depth cap:** Never create a 3rd category level under a subcategory. At scale, buyers find specific offers via `/services/` search and in-hub filters, not deeper folder trees.
- **Anti-thin-hub rule:** Every indexed hub page must have a unique 2 to 3 sentence buyer intro and at least 3 live services before it is marked `index, follow` and added to `sitemap.xml`.

## Guards (SEO, AEO and trust at scale)
- **No thin or templated pages.** Google treats mass-produced near-duplicate pages as scaled content abuse, which can sink the whole domain. A service is listed and indexable only when its page has real, unique copy, a price, a delivery date and a packet yes. Drafts stay noindex and out of the sitemap and hubs.
- **Plain crawlable HTML offer facts (AEO).** Every live service page states in plain HTML text (never locked inside images): who it is for, exact price, turnaround or delivery date, what is included and excluded, geography or area served, refund guarantee, and where AI is used.
- **Matching JSON-LD schema (AEO/SEO).** Every live service page carries `Service` (with `Offer` and `provider` `#org`) and `BreadcrumbList`; house and hub pages carry `Organization` (with `slogan`), `ItemList`, and `FAQPage` matching the visible copy word for word.
- **Direct Q&A blocks (AEO).** House, hub, and service pages include short 1 to 3 sentence plain-language answers to real buyer questions and objections.
- **Retired services** keep a short page that says it closed and links to its hub (noindex), so old links never hit a bare 404.
- **Shared promises live in one place** (terms). Service pages link to them and never state different ones.
- **Search Console:** add `wehelpforless.com` as a domain property (DNS record in Cloudflare) so sitemaps can be submitted and the Thursday SEO check can cover it.
