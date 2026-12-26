# -*- coding: utf-8 -*-
"""Automated verification for Victoria 3 1.15.3 Compendium static site."""
import glob
import json
import os
import re
import sys

PROJ_DIR = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium"
DOCS_DIR = os.path.join(PROJ_DIR, "docs")
DATA_DIR = os.path.join(PROJ_DIR, "data")

errors = []
html_files = sorted(glob.glob(os.path.join(DOCS_DIR, "*.html")))
print(f"Found {len(html_files)} HTML pages in docs/:")

# Collect all IDs per page (including dynamic flagship metric IDs on metrics.html)
metrics_data = json.load(open(os.path.join(DATA_DIR, "metrics.json"), encoding="utf-8"))
metric_ids = {m["id"] for m in metrics_data["flagships"]} | {"allmods"}
page_ids = {}
for p in html_files:
    bn = os.path.basename(p)
    txt = open(p, encoding="utf-8").read()
    page_ids[bn] = set(re.findall(r'\bid="([^"]+)"', txt))
    if bn == "metrics.html":
        page_ids[bn] |= metric_ids
    sz = os.path.getsize(p)
    print(f"  - {bn:32s} {sz:>7,d} bytes")

# Verify all href and src links
for p in html_files:
    bn = os.path.basename(p)
    txt = open(p, encoding="utf-8").read()
    for attr in ("href", "src"):
        for raw in re.findall(rf'{attr}="([^"]+)"', txt):
            if raw.startswith(("http://", "https://", "mailto:", "javascript:")):
                continue
            target = raw.split("?", 1)[0]
            if target.startswith("#"):
                anc = target[1:]
                if anc and anc not in page_ids[bn]:
                    errors.append(f"[{bn}] broken same-page anchor #{anc}")
                continue
            if "#" in target:
                fpart, anc = target.split("#", 1)
            else:
                fpart, anc = target, ""
            full = os.path.join(DOCS_DIR, fpart)
            if not os.path.exists(full):
                errors.append(f"[{bn}] missing {attr} target: {raw}")
            elif anc and fpart.endswith(".html") and fpart not in ("ledgers.html", "events.html", "glossary.html"):
                if anc not in page_ids.get(fpart, set()):
                    errors.append(f"[{bn}] broken cross-page anchor {fpart}#{anc}")

# Verify all ledger tab IDs in interactive.js match actual JS files
inter_txt = open(os.path.join(DOCS_DIR, "assets", "interactive.js"), encoding="utf-8").read()
ledgers_sec = inter_txt.split("function initLedgers()")[1].split("function initEventsViewer()")[0]
tab_ids = re.findall(r'\{\s*id:\s*"([a-z0-9_]+)",\s*label:', ledgers_sec)
for tid in tab_ids:
    lp = os.path.join(DOCS_DIR, "assets", "ledgers", f"{tid}.js")
    if not os.path.exists(lp):
        errors.append(f"Missing ledger JS chunk for tab: {tid}")
        continue
    raw = open(lp, encoding="utf-8").read().strip()
    prefix = f'window.__VIC3_LEDGER_REGISTER__("{tid}",'
    if not (raw.startswith(prefix) and raw.endswith(");")):
        errors.append(f"Malformed JS wrapper in {tid}.js (missing closing );)")
    else:
        try:
            payload = json.loads(raw[len(prefix):-2])
            if not isinstance(payload, list) or len(payload) == 0:
                errors.append(f"Empty ledger payload in {tid}.js")
        except Exception as ex:
            errors.append(f"Invalid JSON payload in {tid}.js: {ex}")
print(f"Verified {len(tab_ids)} ledger tabs & JS chunks (wrapper + JSON payload).")

# Verify events_jes cross-link stats for top countries
ej = json.load(open(os.path.join(DATA_DIR, "events_jes.json"), encoding="utf-8"))
jes_with_links = sum(1 for j in ej["jes"] if j["events_out"] or j["jes_out"] or j["events_in"] or j["jes_in"])
evs_with_links = sum(1 for e in ej["events"] if e["events_out"] or e["jes_out"] or e["events_in"] or e["jes_in"] or e["decisions_in"] or e["on_actions_in"])
print(f"Event/JE Cross-Links: {jes_with_links}/{len(ej['jes'])} JEs linked, {evs_with_links}/{len(ej['events'])} Events linked.")
top_tags = ["USA", "GBR", "FRA", "PRU", "RUS", "AUS", "TUR", "CHI", "JAP", "SPA", "BRZ", "BIC"]
cmap = {c["tag"]: c for c in ej["countries"]}
print("Top country coverage:")
for t in top_tags:
    c = cmap.get(t)
    if c:
        print(f"  {c['tag']} ({c['zh']}): {c['je']} JEs / {c['event']} Events / {c['decision']} Decisions")

if errors:
    print("\nERRORS FOUND:")
    for e in errors:
        print("  !", e)
    sys.exit(1)
else:
    print("\nALL CHECKS PASSED WITH 0 ERRORS!")
