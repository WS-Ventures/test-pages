# Agents working in this repo

Every coding agent (Claude Code, Antigravity, Codex or any other) and every person follows these rules. This repo had no agent instructions before Dec 20, 2026; the rules below were spread across README.md, PLAN.md and ventures-lab's CLAUDE.md, and are gathered here, not changed.

## What this repo is

The public static site `wehelpforless.com`, served by GitHub Pages from `Main`, one folder per venture test. The rules for ventures live in WS-Ventures/ventures-lab (`CLAUDE.md`, `AGENTS.md`) and John's account skills; this repo holds pages only.

## Read before building or changing a page

1. `README.md`: site rules (brand, data holder, `/visits.js` on every page, privacy wording, indexing, no payments here).
2. `PLAN.md`: priority order, tagline, flat URLs, scaling, visual system.
3. `SITE-BUILDER-PLAYBOOK.md`: Stage 0 brief, operational floor, the 7-Point Studio Craft Gate, the four-lens screenshot critique and the bounded 2 to 3 round loop.
4. `services.json`: the one source of truth for each service's `status` and `indexable`.

## Before every pull request

Run `python3 scripts/build_site.py --check` and see `ALL CHECKS PASSED`. CI runs the same check on every pull request and push to `Main`.

## Merging (John, Dec 2, 2026; ventures-lab CLAUDE.md)

An agent may pull, push and merge to `Main`, and keep GitHub Pages on, at any time without asking. A page still goes public only under its packet's yes from John, and stays `noindex, nofollow` and out of `sitemap.xml` until then. Nothing here spends money, runs a payment, or contacts anyone.

## Engineering standard

Sizes, review, the pull request handoff block and the never list: `STANDARDS.md` at the root of WS-Ventures/ventures-lab (https://github.com/WS-Ventures/ventures-lab/blob/main/STANDARDS.md).

## Always asked separately (John's ruling, Dec 20, 2026)

Five kinds of change go to John on their own, every time, as one question each with a recommendation. They are never folded into a "yes to all", a standing approval or a merge exception:

1. Spend.
2. Any change to a gate: adding, removing, loosening or rewriting one. One exception (John, Dec 31, 2026): agents may switch on the five launch checks in `standards/launch.md` of `WyattSparks-source/horizontal-work`, only for a build that hasn't launched, only if switching on and running the checks costs nothing and changes no database, and they tell him the same day.
3. A database or schema change. Its pull request also carries a line `Registry: <link to the data-registry change>` or `Registry: no change, because <reason>`; where this repo has a schema, CI checks for it.
4. Identity documents (`johns-*.md` and anything private).
5. John's voice rules.

A model that did not make a piece of work grades it: Claude-made work is reviewed by Gemini, and Gemini- or Antigravity-made work by Claude.
