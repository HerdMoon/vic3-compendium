# -*- coding: utf-8 -*-
"""
Parse vic3_achievement_roadmap.md into clean structured data/achievements_roadmap.json
for the interactive achievements.html page.
"""
import json, os, re

SRC = r"C:\Users\seepath\.gemini\antigravity\brain\c1d1171b-9d88-4166-97d6-35a92173661a\vic3_achievement_roadmap.md"
DST = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium\data\achievements_roadmap.json"

txt = open(SRC, encoding="utf-8").read()

def strip_md(s):
    s = re.sub(r'\*\*([^*]+)\*\*', r'\1', s)
    s = re.sub(r'\*([^*]+)\*', r'\1', s)
    s = s.replace("`", "")
    return s.strip()

def clean_note(s):
    # Follow WRITING_STYLE.md: clean exclamation marks in prose notes (not inside achievement titles)
    s = strip_md(s)
    s = s.replace("！", "。").replace("!", "。")
    s = re.sub(r'。{2,}', '。', s)
    return s.strip()

def parse_md_table(section_text):
    rows = []
    for ln in section_text.splitlines():
        ln = ln.strip()
        if not ln.startswith("|") or ln.startswith("| :-") or ln.startswith("| :---"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        rows.append(cells)
    return rows[1:] if len(rows) > 1 else []

# 1. DLC Progress table
sec1 = txt.split("## 1.", 1)[1].split("## 2.", 1)[0]
dlc_progress = []
for c in parse_md_table(sec1):
    if len(c) < 6 or "合计" in c[0]:
        continue
    dlc_progress.append({
        "dlc": strip_md(c[0]),
        "file": strip_md(c[1]),
        "unlocked": int(strip_md(c[2])),
        "total": int(strip_md(c[3])),
        "remaining": int(strip_md(c[4])),
        "status": strip_md(c[5]).replace("✅ ", ""),
    })

# 2. 5 S/L branch points
sec2 = txt.split("### 5 处可省", 1)[1].split("### 关键脚本核验发现", 1)[0]
sl_branches = []
for c in parse_md_table(sec2):
    if len(c) >= 4:
        sl_branches.append({
            "country": strip_md(c[0]),
            "route_a": strip_md(c[1]),
            "route_b": strip_md(c[2]),
            "save_point": clean_note(c[3]),
        })

# 3. Key script findings
sec2_notes = txt.split("### 关键脚本核验发现（避坑指南）", 1)[1].split("## 3.", 1)[0]
script_findings = []
for ln in sec2_notes.splitlines():
    m = re.match(r'^\d+\.\s+(.*)', ln.strip())
    if m:
        script_findings.append(clean_note(m.group(1)))

# 4. Mod tweaks (Tier 1 & Tier 2)
sec3_t1 = txt.split("### 第一梯队", 1)[1].split("### 第二梯队", 1)[0]
sec3_t2 = txt.split("### 第二梯队", 1)[1].split("## 4.", 1)[0]
tweaks = []
for tier_lbl, block in (("强烈建议（第一梯队）", sec3_t1), ("可选修改（第二梯队）", sec3_t2)):
    for c in parse_md_table(block):
        if len(c) >= 6:
            tweaks.append({
                "num": int(strip_md(c[0])),
                "tier": tier_lbl,
                "name": strip_md(c[1]),
                "id": strip_md(c[2]),
                "file": strip_md(c[3]),
                "reason": clean_note(c[4]),
                "advice": clean_note(c[5]),
            })

# 5. Full 47 runs across 4 phases
sec5 = txt.split("## 5.", 1)[1].split("## 6.", 1)[0]
phase_blocks = re.split(r'^###\s+', sec5, flags=re.M)[1:]
runs = []
phase_meta = []
for p_idx, pb in enumerate(phase_blocks, 1):
    header = pb.splitlines()[0].strip()
    phase_meta.append({"id": f"p{p_idx}", "title": header})
    for c in parse_md_table(pb):
        if len(c) < 6:
            continue
        order_s = strip_md(c[0])
        num = int(re.search(r'\d+', order_s).group(0))
        stars_str = strip_md(c[1])
        diff = stars_str.count("★")
        country_raw = c[2]
        is_sl = "💾" in country_raw
        country_parts = [strip_md(x) for x in country_raw.split("<br>")]
        country = country_parts[0]
        country_note = " ".join(country_parts[1:]).replace("💾", "").strip()
        duration = strip_md(c[3])
        ach_lines = [x.strip() for x in c[4].split("<br>") if x.strip()]
        achs = []
        has_tweak = False
        for al in ach_lines:
            tw = "🔧" in al
            if tw:
                has_tweak = True
            al_clean = re.sub(r'^\d+\.\s*', '', al).replace("🔧", "").strip()
            m_id = re.search(r'\(`?([a-z0-9_]+)`?\)\s*$', al_clean)
            aid = m_id.group(1) if m_id else ""
            aname = al_clean[:m_id.start()].strip() if m_id else al_clean
            achs.append({"name": aname, "id": aid, "tweak": tw})
        runs.append({
            "num": num,
            "order": f"#{num:02d}",
            "phase": f"p{p_idx}",
            "phase_title": header.split("（")[0],
            "diff": diff,
            "stars": stars_str,
            "country": country,
            "country_note": country_note,
            "is_sl": is_sl,
            "has_tweak": has_tweak,
            "duration": duration,
            "achievements": achs,
            "strategy": clean_note(c[5]),
        })

total_ach_in_runs = sum(len(r["achievements"]) for r in runs)
assert len(runs) == 47, f"Expected 47 runs, got {len(runs)}"
assert total_ach_in_runs == 88, f"Expected 88 remaining achievements, got {total_ach_in_runs}"

out = {
    "summary": {
        "unlocked": 64,
        "total": 152,
        "remaining": 88,
        "runs_full": 47,
        "runs_sl": 42,
        "tweaks_strong": 9,
        "tweaks_optional": 4,
    },
    "dlc_progress": dlc_progress,
    "sl_branches": sl_branches,
    "script_findings": script_findings,
    "tweaks": tweaks,
    "phases": phase_meta,
    "runs": runs,
}

with open(DST, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(f"Wrote {DST}: {len(runs)} runs, {total_ach_in_runs} achievements, {len(tweaks)} tweaks, {len(sl_branches)} S/L branches")
