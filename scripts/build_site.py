#!/usr/bin/env python3
"""Build and validate the We Help For Less static site from services.json."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
REQUIRED_SERVICE_FIELDS = {
    "slug",
    "name",
    "url",
    "one_line_promise",
    "price_line",
    "audience",
    "area",
    "subarea",
    "area_served",
    "tags",
    "status",
    "indexable",
    "lastmod",
    "packet_link",
}
VALID_STATUSES = {"draft", "live", "retired"}
REQUIRED_AREAS = [
    "home-and-family",
    "friends-and-groups",
    "work-and-business",
    "health-and-self",
    "money-and-paperwork",
]
EXPECTED_TAGLINE = "Less time, less effort, less money. Less friction to say yes."
MAX_PAGE_PAYLOAD_BYTES = 500 * 1024


def html_path_for_url(url_path: str) -> pathlib.Path | None:
    if not url_path.startswith("/") or "#" in url_path:
        return None
    rel = url_path.strip("/")
    return (ROOT / "index.html") if not rel else (ROOT / rel / "index.html")


def build_sitemap_xml(data: dict) -> str:
    domain = data["domain"].rstrip("/")
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    seen: set[str] = set()
    for page in data["house_pages"]:
        loc = f"{domain}{page['path']}"
        seen.add(loc)
        lines.append(f"<url><loc>{loc}</loc><lastmod>{page['lastmod']}</lastmod></url>")
    for svc in data["services"]:
        if svc["status"] == "live" and svc["indexable"]:
            loc = f"{domain}{svc['url']}"
            if loc not in seen:
                seen.add(loc)
                lines.append(f"<url><loc>{loc}</loc><lastmod>{svc['lastmod']}</lastmod></url>")
    for extra_url, extra_lastmod in (
        ("/custom-shop/team-cost-calculator/", "2026-12-19"),
    ):
        loc = f"{domain}{extra_url}"
        if loc not in seen and html_path_for_url(extra_url) and html_path_for_url(extra_url).is_file():
            seen.add(loc)
            lines.append(f"<url><loc>{loc}</loc><lastmod>{extra_lastmod}</lastmod></url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def extract_meta(text: str, name: str) -> str | None:
    m = re.search(rf'<meta\s+name="{re.escape(name)}"\s+content="([^"]*)"', text, re.I)
    return m.group(1) if m else None


def check_page(path: pathlib.Path, expect_indexable: bool, is_live_service: bool, errors: list[str]) -> None:
    rel = path.relative_to(ROOT)
    if not path.is_file():
        errors.append(f"Missing page file: {rel}")
        return
    text = path.read_text(encoding="utf-8")

    if "\u2014" in text:
        errors.append(f"{rel}: contains forbidden em dash")

    if re.search(r"\b(?:no\s+tracking|collects\s+nothing)\b", text, re.I):
        errors.append(f"{rel}: contains forbidden privacy claim ('no tracking' or 'collects nothing')")

    title_m = re.search(r"<title>(.*?)</title>", text, re.S)
    if not title_m or not title_m.group(1).strip():
        errors.append(f"{rel}: missing <title>")

    desc = extract_meta(text, "description")
    if not desc or not desc.strip():
        errors.append(f"{rel}: missing <meta name=\"description\">")

    canon = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', text, re.I)
    if not canon:
        errors.append(f"{rel}: missing <link rel=\"canonical\">")

    if "visits.js" not in text:
        errors.append(f"{rel}: missing /visits.js script")

    robots = extract_meta(text, "robots")
    expected_robots = "index, follow" if expect_indexable else "noindex, nofollow"
    if robots != expected_robots:
        errors.append(f"{rel}: expected robots='{expected_robots}', got '{robots}'")

    ld_blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
    ld_types: list[str] = []
    for idx, block in enumerate(ld_blocks):
        try:
            parsed = json.loads(block)
        except Exception as exc:
            errors.append(f"{rel}: JSON-LD block {idx} invalid JSON: {exc}")
            continue
        if isinstance(parsed, dict) and "@graph" in parsed and isinstance(parsed["@graph"], list):
            for node in parsed["@graph"]:
                if isinstance(node, dict) and node.get("@type"):
                    ld_types.append(str(node["@type"]))
            if rel == pathlib.Path("index.html"):
                orgs = [n for n in parsed["@graph"] if isinstance(n, dict) and n.get("@type") == "Organization"]
                if not orgs or orgs[0].get("slogan") != EXPECTED_TAGLINE:
                    errors.append("index.html: Organization JSON-LD missing exact official slogan")
                item_lists = [n for n in parsed["@graph"] if isinstance(n, dict) and n.get("@type") == "ItemList"]
                if not item_lists or not item_lists[0].get("itemListElement"):
                    errors.append("index.html: ItemList JSON-LD missing or empty")
        elif isinstance(parsed, dict) and parsed.get("@type"):
            ld_types.append(str(parsed["@type"]))

    if is_live_service and expect_indexable and "Service" not in ld_types:
        errors.append(f"{rel}: live indexable service missing Service JSON-LD")

    # Payload budget (< 500 KB for HTML + shared assets.css + visits.js)
    css_bytes = (ROOT / "assets.css").stat().st_size if (ROOT / "assets.css").is_file() else 0
    js_bytes = (ROOT / "visits.js").stat().st_size if (ROOT / "visits.js").is_file() else 0
    total_bytes = path.stat().st_size + css_bytes + js_bytes
    if total_bytes >= MAX_PAGE_PAYLOAD_BYTES:
        errors.append(f"{rel}: payload {total_bytes} bytes exceeds 500 KB budget")

    # Internal #anchor integrity check across all checked HTML pages
    ids = set(re.findall(r'\bid="([^"]+)"', text))
    href_anchors = re.findall(r'\bhref="#([^"]+)"', text)
    for anchor in href_anchors:
        if anchor not in ids:
            errors.append(f"{rel}: broken internal anchor href=\"#{anchor}\"")


def validate(data: dict, check_sitemap_sync: bool) -> list[str]:
    errors: list[str] = []

    if data.get("areas") != REQUIRED_AREAS:
        errors.append(f"services.json areas must equal {REQUIRED_AREAS}")
    if data.get("tagline") != EXPECTED_TAGLINE:
        errors.append("services.json tagline does not match official tagline")

    services = data.get("services", [])
    slugs: set[str] = set()
    area_live_counts: Counter[str] = Counter()
    subarea_live_counts: Counter[tuple[str, str]] = Counter()
    titles_seen: set[str] = set()
    descs_seen: set[str] = set()

    for idx, svc in enumerate(services):
        missing = REQUIRED_SERVICE_FIELDS - set(svc.keys())
        if missing:
            errors.append(f"services[{idx}] missing fields: {sorted(missing)}")
            continue
        slug = svc["slug"]
        if slug in slugs:
            errors.append(f"Duplicate service slug: {slug}")
        slugs.add(slug)
        if svc["area"] not in REQUIRED_AREAS:
            errors.append(f"{slug}: invalid area '{svc['area']}'")
        if svc["status"] not in VALID_STATUSES:
            errors.append(f"{slug}: invalid status '{svc['status']}'")
        if svc["status"] != "live" and svc["indexable"]:
            errors.append(f"{slug}: non-live service cannot be indexable")
        if svc["subarea"] is not None:
            if "/" in str(svc["subarea"]):
                errors.append(f"{slug}: subarea '{svc['subarea']}' violates 2-level hub depth cap")
            if svc["status"] == "live":
                subarea_live_counts[(svc["area"], svc["subarea"])] += 1
        if svc["status"] == "live":
            area_live_counts[svc["area"]] += 1

    # Enforce subcategory split thresholds from PLAN.md
    for (area, subarea), count in subarea_live_counts.items():
        if area_live_counts[area] < 8:
            errors.append(f"Subcategory '{area}/{subarea}' requires >=8 live services in '{area}' (has {area_live_counts[area]})")
        if count < 3:
            errors.append(f"Subcategory '{area}/{subarea}' requires >=3 live services in cluster (has {count})")

    # Validate house pages
    for page in data.get("house_pages", []):
        p = html_path_for_url(page["path"])
        if p is None:
            errors.append(f"Invalid house page path: {page['path']}")
            continue
        check_page(p, expect_indexable=True, is_live_service=False, errors=errors)
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            t = re.search(r"<title>(.*?)</title>", txt, re.S)
            d = extract_meta(txt, "description")
            if t:
                if t.group(1) in titles_seen:
                    errors.append(f"Duplicate <title> on {page['path']}")
                titles_seen.add(t.group(1))
            if d:
                if d in descs_seen:
                    errors.append(f"Duplicate meta description on {page['path']}")
                descs_seen.add(d)

    # Validate service root pages
    for svc in services:
        p = html_path_for_url(svc["url"])
        if p is None:
            continue
        expect_idx = bool(svc["status"] == "live" and svc["indexable"])
        check_page(p, expect_indexable=expect_idx, is_live_service=True, errors=errors)
        if p.is_file() and expect_idx:
            txt = p.read_text(encoding="utf-8")
            t = re.search(r"<title>(.*?)</title>", txt, re.S)
            d = extract_meta(txt, "description")
            if t:
                if t.group(1) in titles_seen:
                    errors.append(f"Duplicate <title> on {svc['url']}")
                titles_seen.add(t.group(1))
            if d:
                if d in descs_seen:
                    errors.append(f"Duplicate meta description on {svc['url']}")
                descs_seen.add(d)

    # Validate standalone indexable interactive tool pages
    for tool_rel in ("custom-shop/team-cost-calculator/index.html",):
        check_page(ROOT / tool_rel, expect_indexable=True, is_live_service=False, errors=errors)

    # Validate non-indexed sample and sub-privacy pages
    for extra_rel in (
        "samples/pinewhistle/index.html",
        "samples/property-manager/index.html",
        "samples/property-manager/set/index.html",
        "draftdesk/privacy/index.html",
        "league-desk/privacy/index.html",
    ):
        check_page(ROOT / extra_rel, expect_indexable=False, is_live_service=False, errors=errors)

    # Check core markdown docs for forbidden em dashes
    for doc_name in ("PLAN.md", "README.md", "SITE-BUILDER-PLAYBOOK.md"):
        doc_path = ROOT / doc_name
        if doc_path.is_file() and "\u2014" in doc_path.read_text(encoding="utf-8"):
            errors.append(f"{doc_name}: contains forbidden em dash")

    # Validate robots.txt
    robots_file = ROOT / "robots.txt"
    if not robots_file.is_file():
        errors.append("Missing robots.txt")
    else:
        rtxt = robots_file.read_text(encoding="utf-8")
        if "Allow: /" not in rtxt or "https://wehelpforless.com/sitemap.xml" not in rtxt:
            errors.append("robots.txt must allow crawling and reference https://wehelpforless.com/sitemap.xml")

    # Validate sitemap.xml
    expected_sitemap = build_sitemap_xml(data)
    sitemap_file = ROOT / "sitemap.xml"
    if not sitemap_file.is_file():
        errors.append("Missing sitemap.xml")
    elif check_sitemap_sync and sitemap_file.read_text(encoding="utf-8") != expected_sitemap:
        errors.append("sitemap.xml is out of sync with services.json (run python3 scripts/build_site.py)")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and check wehelpforless.com from services.json")
    parser.add_argument("--check", action="store_true", help="Check files without modifying sitemap.xml")
    args = parser.parse_args()

    services_path = ROOT / "services.json"
    if not services_path.is_file():
        print("ERROR: services.json not found", file=sys.stderr)
        return 1

    data = json.loads(services_path.read_text(encoding="utf-8"))

    if not args.check:
        (ROOT / "sitemap.xml").write_text(build_sitemap_xml(data), encoding="utf-8")

    errors = validate(data, check_sitemap_sync=True)
    if errors:
        print("FAILED:")
        for err in errors:
            print(f" - {err}")
        return 1

    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
