# Site Builder Playbook

Written Dec 19, 2026 after stress-testing the 7 Studio Craft Principles and Moment POV Brief across four different business categories in `WS-Ventures/test-pages`: physical apparel (`/custom-shop/`), B2B done-for-you service (`/procedures/`), B2B software waitlist (`/draftdesk/`), and consumer sports print (`/league-desk/`).

This playbook is the single operational guide for building or upgrading any service page on `wehelpforless.com`. Scaling, URL, and hub rules stay in [PLAN.md](PLAN.md). Site rules and visit counting rules stay in [README.md](README.md).

## Priority order (tie-breaker)

When two decisions conflict, follow this order every time:

1. **Customer first, less friction to say yes.** Tagline: "Less time, less effort, less money. Less friction to say yes." Follow "Show the outcome, state the deal." Lead with the real proof artifact, exact price, turnaround date, refund or waitlist terms, and one clear next action.
2. **SEO and AEO.** Flat `/<service>/` URLs, plain crawlable HTML facts (never locked only inside images), unique `<title>`, meta description, canonical, and valid JSON-LD (`Organization`, `ItemList`, `Service`, `FAQPage`, `BreadcrumbList`) matching visible copy word for word.
3. **Beauty, elegance, and branding.** Clean, category-native craft above the accessibility floor. Aesthetics serve #1 and #2 and never hide prices, dates, or honest disclosures.

## Universal rules (never changes)

Every page on `wehelpforless.com`, regardless of category or launch stage, keeps these rules:

- **Parent-brand trust floor:** Plain sentences, no em dashes, no invented facts, prices, turnaround times, or testimonials. Clear disclosure of AI use and of made-up samples.
- **Legal and privacy parity:** Wyatt Sparks Limited is named only as the data holder. Every page loads `<script src="/visits.js" defer></script>`. No page says "no tracking" or "collects nothing". Privacy lines link to `/privacy/` (or the service's own `privacy/` page).
- **Indexing discipline:** `services.json` is the single source of truth for `status` and `indexable`. Draft and retired pages stay `noindex, nofollow` and out of `sitemap.xml`. Retired pages explain they are closed and link back to live services.
- **Accessibility floor:** WCAG AA contrast (4.5:1 body, 3:1 large text), minimum 44px touch targets, 16px+ mobile body text, skip-to-content link, visible focus rings, semantic headings, no horizontal scroll on 390px mobile, and `prefers-reduced-motion: reduce`.
- **Performance floor:** Static HTML with payload budget under 500 KB (HTML + shared CSS + `/visits.js`) and no unnecessary third-party scripts or fonts.

## Category-native expression (must differentiate)

The house shell stays quiet and warm so each business can look unmistakably native to its own buyers. Never copy one category's palette, layout rhythm, or artifact widget onto another.

| Business type | Live page | Palette temperature (60-30-10) | Primary proof artifact | Primary conversion action |
|---|---|---|---|---|
| **Physical apparel (ecommerce)** | `/custom-shop/` | Warm architectural stone (`#f8f6f1`), stone panel (`#edeae2`), obsidian (`#141517`), warm brass (`#7a5120`) | Multi-garment photo stage with live logo placement preview | Upload or pull logo to preview, then request mockup or order |
| **B2B done-for-you service** | `/procedures/` | Cool drafting white (`#f7fafd`), ice slate (`#edf3f9`), field navy (`#0f1f33`), clean cobalt (`#0b5cad`) | Printable 1-sided US Letter field SOP in EN/ES/PT + voice-to-sheet quote pairs | `Email to start ($249)` (`mailto:` with prefilled subject) |
| **B2B software waitlist** | `/draftdesk/` | Calm alabaster-sage (`#f6f8f7`), white workbench (`#ffffff`), mist (`#ebf0ee`), slate-pine (`#132220`), slate-teal (`#145952`), semantic amber draft badge | Interactive Gmail / Microsoft 365 draft workbench with source-grounding toggle | `Join waitlist by email` (`mailto:` with prefilled waitlist text; $0 charged) |
| **Consumer sports print (retired)** | `/league-desk/` | Dark broadcast navy (`#0b0f1a`), layered slate (`#131b2e`), gold (`#f5b731`), turf green (`#10e59b`), `Barlow Condensed` display | Championship poster, bracket road bars, lost-finals chart, issue magazine cards | Read sample league archive; link back to open services on `/` |

## Apparel-bias traps removed

After testing the original `/custom-shop/` studio rules on service, software, and print pages, these seven adjustments strip out ecommerce and apparel bias while keeping the flagship craft bar.

| Principle | Apparel-bias trap removed | Ecommerce (`/custom-shop/`) | B2B Service (`/procedures/`) | B2B Software (`/draftdesk/`) | Consumer Print (`/league-desk/`) |
|---|---|---|---|---|---|
| **1. Border budget** | Assuming every card can lose all borders on stone tiles. | Borderless product stages on warm stone; quiet hairlines below. | Hairline deal ledger outside; keep a clean single outer sheet frame and `4px` crimson bar inside the printable SOP so safety rules pop. | One calm outer window for the inbox workbench; borderless step rails and dark trust grid outside. | Soft translucent borders (`rgba(148,163,184,.18)`) separating dark broadcast layers; left-bar pull quote instead of 4-sided boxes. |
| **2. Undertone harmony (60-30-10)** | Defaulting every page to warm stone + brass + obsidian. | Warm stone + brass + obsidian inside `main`. | Cool drafting white + ice slate + field navy + cobalt; stops warm house cream from clashing with operational blue. | Calm daylight sage-alabaster + slate-pine + slate-teal; semantic amber reserved solely for unsent `DRAFT` state. | Deep stadium navy + gold + turf green broadcast palette scoped to the retired sports product. |
| **3. 4-step type architecture** | Assuming only tight editorial headings and SKU price cards work. | `Plus Jakarta Sans` tight display (`-0.03em`), micro-specs (`+0.09em`), `tabular-nums` prices. | Same 4-step scale applied to `$249` deal ledger, `30 min` time pill, and numbered verification steps. | Same 4-step scale plus system monospace strictly for inbox folder paths and source-grounding tags. | Keeps condensed `Barlow Condensed` broadcast voice with `-0.01em` display tracking, `+0.08em` kickers, and `tabular-nums` on scores. |
| **4. Truth to materials -> Truth to artifacts** | Framing proof only as stitched fabric, matte ink, or ceramic shine. | Real garment weave lighting, curved seam placement, specular ceramic highlights. | Real printable 1-sided letter SOP with room-loop SVG map, rag color key, sign-off line, and working `@media print` stylesheet. | Realistic Gmail and Microsoft 365 draft folder UI highlighting where `$186` and `2 p.m.` originate from the customer's price list and FAQ. | Real multi-page league paper driven from one season dataset, complete with box scores, SVG charts, and bracket history. |
| **5. Editorial pacing (squint test)** | Forcing a gallery -> lookbook -> dark band sequence on non-retail pages. | Hero -> 4-col gallery -> asymmetric storefront showcase -> dark team band. | Split hero + deal ledger -> voice-to-sheet proof -> printable artifact -> dark gap-check authority band -> process/FAQ -> closing deal strip. | Split hero + inbox workbench -> 3-step workflow rail -> dark security/control band -> FAQ + closing waitlist bar. | Hero poster + feature lead -> bracket vs paper comparison -> 2-col issue archive grid -> retired status close. |
| **6. Progressive disclosure** | Defaulting to swatch dots and size-pill PDP modals. | 2-tab logo dock, circular color dots with 44px hit targets, size pills inside PDP modal. | Non-jumping EN / ES / PT language switcher inside the sheet header (with CSS `:target` fallback), optional `Print 1-page sample` button, `<details>` FAQ. | 2-tab inbox switcher (`Gmail Drafts` / `Microsoft 365`), `Show sources` toggle, preview-only `Edit`/`Send` buttons with live-region note, `<details>` FAQ. | Top navigation to sub-issues (league, preview, recap, editor) and quiet return link to open WHFL services. |
| **7. Restrained kinetic polish** | Describing transitions only as swatch cross-fades and product hover zooms. | `220ms cubic-bezier(.22,1,.36,1)` on swatch fades, active rings, subtle hover scale. | Same easing on buttons, language tabs, and links; zero animation inside `@media print` or `prefers-reduced-motion`. | Same easing on inbox tabs, source-highlight reveal, and button states; respects `prefers-reduced-motion`. | Same easing on issue card lift, nav underlines, and back links; respects `prefers-reduced-motion`. |

## Stage 0: Moment POV and conversion brief

Write this short brief before touching HTML or CSS for any new or rebuilt service page.

1. **Audience and moment:** Who lands here, what job they are trying to finish, and what makes them skeptical in the first five seconds.
2. **Facts tagged `[Verified]` vs `[Assumed]`:** List every price, turnaround date, refund rule, limit, and guarantee as `[Verified]` (citing `services.json`, packet, or John) or `[Assumed]` (cannot be published as fact).
3. **2 to 3 real category benchmarks:** Name real, well-known peers in the same category (not another WHFL business) and note what visual tone and trust signals buyers expect there.
4. **One primary conversion action + post-click path + message match:** State the single primary button or action, what happens the second the visitor clicks it (`mailto:` prefill, form post, checkout link, or sample view), and confirm the page headline matches the outreach email, ad, or home card promise word for word.
5. **Real proof artifact vs decoration:** Pick the single concrete artifact that proves the outcome in two seconds (photo mockup, printable SOP, realistic draft reply, sample issue). Cut any decorative hero art or paragraph that does not carry real proof.

## Stage 1: Operational floor

Before any visual polish counts as ready:

- Register or update the row in `services.json` (`slug`, `name`, `url`, `one_line_promise`, `price_line`, `audience`, `area`, `subarea`, `area_served`, `tags`, `status`, `indexable`, `lastmod`, `packet_link`).
- Run `python3 scripts/build_site.py --check` locally and confirm `ALL CHECKS PASSED`.
  - Checks: em dashes in HTML and core docs, `<title>`, meta description, canonical, `/visits.js`, `robots` parity with `services.json`, JSON-LD validity (`Service` on live services, `Organization` slogan + `ItemList` on `/`), 500 KB payload budget, internal `#anchor` integrity on all checked HTML pages, forbidden `"no tracking"` / `"collects nothing"` copy, `robots.txt`, and `sitemap.xml` sync.
- GitHub Actions runs `.github/workflows/site-check.yml` (`python3 scripts/build_site.py --check`) on every PR and every push to `Main`.

## Stage 2: 7-Point Studio Craft Gate and multi-persona screenshot critique

Render every changed page at **desktop (`1440x900`)** and **mobile (`390x844`)**, plus key interactive states (tabs, language switchers, modals, or toggles). Check for zero horizontal overflow, zero broken images, and zero console errors. Inspect the actual screenshots through four lenses:

1. **Impatient buyer:** Can a stranger state what is sold, the exact price, the turnaround or waitlist status, and the next click in five seconds without scrolling?
2. **Category specialist:** Does the page look native to its industry and clearly distinct from `/custom-shop/` and the other WHFL services?
3. **Trust auditor:** Are made-up samples, AI involvement, refund terms, data-holder name, and privacy links plain and impossible to miss? Are zero facts invented?
4. **Accessibility and mobile checker:** Are touch targets 44px+, text contrast AA, mobile body text 16px+, keyboard focus visible, skip link working, and zero clipped labels or cramped columns at 390px?

## Stage 3: Bounded 2 to 3 round loop

- Run at most **2 to 3 build-and-screenshot critique rounds** per page. Fix concrete defects each round; do not chase endless subjective tweaks.
- If a page still fails the Great bar (unclear offer, broken artifact, category confusion, or unresolved trade-off) after round 3, stop and escalate to John on the Desk (`/desk`) with the screenshots and the single open decision.
- **Data overrides aesthetics:** After launch under John's packet yes, `/visits.js` traffic and real reply/order/waitlist conversion rates override aesthetic preferences.
