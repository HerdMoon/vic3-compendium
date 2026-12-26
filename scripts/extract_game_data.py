# -*- coding: utf-8 -*-
"""
Extract clean, verified game data for 《维多利亚 3 · 系统图谱与速查典》 (Victoria 3 1.15.3 Ivan-Chai).
Reads strictly from the local Victoria 3 installation directory and outputs structured JSON to data/.
"""
import glob
import json
import os
import re
from collections import defaultdict
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from humanize_script import Vic3Humanizer

GAME_DIR = r"G:\Program Files (x86)\Steam\steamapps\common\Victoria 3\game"
PROJ_DIR = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium"
DATA_DIR = os.path.join(PROJ_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


# ============================================================
# 1. Clausewitz / Jomini Lightweight Tokenizer & Block Parser
# ============================================================
def strip_comments(text):
    out = []
    for line in text.splitlines():
        in_str = False
        esc = False
        cut = len(line)
        for i, ch in enumerate(line):
            if esc:
                esc = False
                continue
            if ch == "\\":
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
            elif ch == "#" and not in_str:
                cut = i
                break
        out.append(line[:cut])
    return "\n".join(out)


def extract_top_level_blocks(text):
    """Yield (key, body_text) for each top-level `key = { ... }` in a Paradox script file."""
    clean = strip_comments(text)
    n = len(clean)
    i = 0
    results = []
    while i < n:
        # Skip whitespace
        while i < n and clean[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        # Read key token (can be quoted or unquoted, can have dots/colons/hyphens)
        start = i
        if clean[i] == '"':
            i += 1
            while i < n and clean[i] != '"':
                if clean[i] == "\\":
                    i += 1
                i += 1
            i += 1
            key = clean[start + 1 : i - 1]
        else:
            while i < n and clean[i] not in " \t\r\n={}":
                i += 1
            key = clean[start:i]
        # Skip whitespace
        while i < n and clean[i] in " \t\r\n":
            i += 1
        if i >= n or clean[i] != "=":
            # Skip to next line/token
            while i < n and clean[i] not in "\n{}":
                i += 1
            if i < n and clean[i] == "{":
                depth = 1
                i += 1
                in_s = False
                while i < n and depth > 0:
                    if clean[i] == '"' and (i == 0 or clean[i - 1] != "\\"):
                        in_s = not in_s
                    elif not in_s:
                        if clean[i] == "{":
                            depth += 1
                        elif clean[i] == "}":
                            depth -= 1
                    i += 1
            continue
        i += 1  # consume '='
        while i < n and clean[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        if clean[i] == "{":
            bstart = i + 1
            depth = 1
            i += 1
            in_s = False
            while i < n and depth > 0:
                if clean[i] == '"' and (i == 0 or clean[i - 1] != "\\"):
                    in_s = not in_s
                elif not in_s:
                    if clean[i] == "{":
                        depth += 1
                    elif clean[i] == "}":
                        depth -= 1
                i += 1
            body = clean[bstart : i - 1]
            results.append((key, body))
        else:
            # scalar top-level assignment (e.g. namespace = alaska, @var = 10)
            vstart = i
            if clean[i] == '"':
                i += 1
                while i < n and clean[i] != '"':
                    if clean[i] == "\\":
                        i += 1
                    i += 1
                i += 1
                val = clean[vstart + 1 : i - 1]
            else:
                while i < n and clean[i] not in " \t\r\n}":
                    i += 1
                val = clean[vstart:i]
            results.append((key, ("__SCALAR__", val)))
    return results


def parse_block_items(body):
    """Parse direct children of a block into list of (key, value_or_body, is_block)."""
    n = len(body)
    i = 0
    items = []
    while i < n:
        while i < n and body[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        # Read token
        start = i
        if body[i] == '"':
            i += 1
            while i < n and body[i] != '"':
                if body[i] == "\\":
                    i += 1
                i += 1
            i += 1
            tok = body[start + 1 : i - 1]
        else:
            while i < n and body[i] not in " \t\r\n={}<>!?":
                i += 1
            tok = body[start:i]
        # Skip whitespace
        j = i
        while j < n and body[j] in " \t\r\n":
            j += 1
        if j < n and body[j] in "=<>!?" and (body[j] == "=" or (j + 1 < n and body[j + 1] == "=") or body[j] in "<>"):
            # Read operator
            op_start = j
            while j < n and body[j] in "=<>!?":
                j += 1
            op = body[op_start:j]
            while j < n and body[j] in " \t\r\n":
                j += 1
            if j < n and body[j] == "{":
                bstart = j + 1
                depth = 1
                j += 1
                in_s = False
                while j < n and depth > 0:
                    if body[j] == '"' and (j == 0 or body[j - 1] != "\\"):
                        in_s = not in_s
                    elif not in_s:
                        if body[j] == "{":
                            depth += 1
                        elif body[j] == "}":
                            depth -= 1
                    j += 1
                sub = body[bstart : j - 1]
                items.append((tok, sub, True, op))
                i = j
            else:
                vstart = j
                if j < n and body[j] == '"':
                    j += 1
                    while j < n and body[j] != '"':
                        if body[j] == "\\":
                            j += 1
                        j += 1
                    j += 1
                    val = body[vstart + 1 : j - 1]
                else:
                    while j < n and body[j] not in " \t\r\n{}":
                        j += 1
                    val = body[vstart:j]
                items.append((tok, val, False, op))
                i = j
        else:
            # Bare list token
            if tok:
                items.append((None, tok, False, ""))
            i = max(i + 1, j)
    return items


def block_to_dict(body):
    """Simple helper returning dict of first scalar/block values and list of bare items."""
    d = {}
    multi = defaultdict(list)
    bare = []
    for k, v, is_blk, op in parse_block_items(body):
        if k is None:
            bare.append(v)
        else:
            if k not in d:
                d[k] = v
            multi[k].append((v, is_blk, op))
    return d, multi, bare


def parse_bare_list(body):
    return [v for k, v, is_blk, _ in parse_block_items(body) if k is None and not is_blk]


def parse_kv_scalars(body):
    out = {}
    for k, v, is_blk, _ in parse_block_items(body):
        if k is not None and not is_blk:
            out[k] = v
    return out


# ============================================================
# 2. Localization Loader & Markup Cleaner
# ============================================================
_DEFINES_MAP = {}


def load_localization(lang="simp_chinese"):
    loc_dir = os.path.join(GAME_DIR, "localization", lang)
    kv = {}
    yml_files = sorted(glob.glob(os.path.join(loc_dir, "**", "*.yml"), recursive=True))
    line_re = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s+"((?:[^"\\]|\\.)*)"')
    for p in yml_files:
        try:
            with open(p, encoding="utf-8-sig", errors="ignore") as f:
                for line in f:
                    m = line_re.match(line)
                    if m:
                        kv[m.group(1)] = m.group(2).replace('\\"', '"')
        except OSError:
            pass
    return kv


def _format_define_val(val_str, fmt_spec=""):
    try:
        num = float(val_str)
    except Exception:
        return str(val_str)
    if "%" in fmt_spec:
        return f"{num * 100:g}%"
    if "K" in fmt_spec and abs(num) >= 1000:
        return f"{int(num):,}" if num.is_integer() else f"{num:,.1f}"
    if num.is_integer():
        return f"{int(num):,}" if abs(num) >= 1000 else str(int(num))
    return f"{num:g}"


def clean_vic3_text(text, loc_kv, max_len=None):
    if not text:
        return ""
    s = text.replace("\\\\n", "\n").replace("\\n", "\n")

    def repl_dollar(m):
        k = m.group(1)
        if k in ("BULLET", "BULLET_WITH_TAB", "EFFECT_LIST_BULLET"):
            return "• "
        if k == "TIMELEFT_STRING":
            return "倒计时结束"
        return loc_kv.get(k, k)

    def repl_concept(m):
        inner = m.group(1)
        # [GetDefine('Section', 'Key')|fmt]
        m_def = re.match(r"GetDefine\(\s*'([^']+)'\s*,\s*'([^']+)'\s*\)(?:\|([^\]\s]+))?", inner)
        if m_def:
            sec, dkey, fmt = m_def.group(1), m_def.group(2), m_def.group(3) or ""
            dinfo = _DEFINES_MAP.get(dkey) or _DEFINES_MAP.get(f"{sec}.{dkey}")
            if dinfo is not None:
                val = dinfo["value"] if isinstance(dinfo, dict) else dinfo
                return _format_define_val(val, fmt)
            return dkey
        # [SelectLocalization(cond, 'a', 'b')] -> pick static branch 'b' (fallback)
        m_sel = re.match(r"SelectLocalization\([^,]+,\s*'([^']*)'\s*,\s*'([^']*)'\s*\)", inner)
        if m_sel:
            k_fb = m_sel.group(2)
            return loc_kv.get(k_fb, k_fb)
        # [AddLocalizationIf(...)] -> ignore runtime UI suffix
        if inner.startswith("AddLocalizationIf("):
            return ""
        # [Concept('id','label')]
        m2 = re.match(r"Concept\(\s*'([^']+)'\s*,\s*'([^']+)'\s*\)", inner)
        if m2:
            return clean_vic3_text(m2.group(2), loc_kv)
        # [GetLawType('...').GetName], [GetPopNeed('...').GetName], [GetAcceptanceStatus('...').GetName], etc.
        m_get = re.search(
            r"Get(?:LawType|LawGroup|BuildingType|Technology|Culture|Religion|Goods|Ideology|StateRegion|PopType|PopNeed|AcceptanceStatus|InstitutionType|JournalEntryType|PoliticalMovementType|InterestGroupVariant|StaticModifier|CompanyType|CombatUnitType|Country|DecreeType|SubjectType)\(\s*'([^']+)'",
            inner,
        )
        if m_get:
            key = m_get.group(1)
            val = loc_kv.get(key)
            if val:
                return f"【{clean_vic3_text(val, loc_kv)}】"
            return f"【{key}】"
        # Do NOT turn dynamic GetCustom(...) into "本国"
        if "GetCustom(" in inner:
            return ""
        base = inner.split("|")[0].strip()
        if base.startswith("concept_") and base in loc_kv:
            return loc_kv[base]
        if base in loc_kv:
            return loc_kv[base]
        if "ROOT.GetCountry" in base or "GetPlayer" in base:
            return "本国"
        if base.endswith(".GetName") or base.endswith(".GetFullName") or base.endswith(".GetAdjective"):
            if "Country" in base or "Target" in base or "Scope" in base or "SCOPE" in base:
                return "该国"
            return ""
        return ""

    # Interleaved passes so $GC_LINK$ -> [GetAcceptanceStatus(...)] -> Chinese name resolves cleanly
    for _ in range(4):
        prev = s
        s = re.sub(r"\$([A-Za-z0-9_.\-]+)(?:\|[^$\s]+)?\$", repl_dollar, s)
        s = re.sub(r"\[([^\[\]]+)\]", repl_concept, s)
        if s == prev:
            break
    # Remove @icon! markers
    s = re.sub(r"@[A-Za-z0-9_]+!", "", s)
    # Strip Paradox formatting tags #bold ... #! or #V ... #!
    s = re.sub(r"#[A-Za-z0-9_;:]+(?:\s+)", "", s)
    s = s.replace("#!", "")
    # Clean empty parens and stray leftover $
    s = re.sub(r"（\s*）|\(\s*\)", "", s)
    # Collapse whitespace
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    if max_len and len(s) > max_len:
        s = s[:max_len].rstrip() + "…"
    return s


def loc_pair(key, loc_zh, loc_en, fallback=None):
    zh = clean_vic3_text(loc_zh.get(key, ""), loc_zh)
    en = clean_vic3_text(loc_en.get(key, ""), loc_en)
    if not zh and not en:
        fb = fallback if fallback is not None else key
        return fb, fb
    return zh or en, en or zh


# ============================================================
# 3. Parse Defines (00_defines.txt + 00_ai.txt)
# ============================================================
def parse_defines():
    defines = {}
    file_vars = {}
    for fname in ("00_defines.txt", "00_ai.txt"):
        p = os.path.join(GAME_DIR, "common", "defines", fname)
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        # Capture @var = val
        for m in re.finditer(r"^@([A-Za-z0-9_]+)\s*=\s*([^\r\n#]+)", txt, re.M):
            v = m.group(2).strip()
            if not v.startswith("@["):
                try:
                    file_vars[m.group(1)] = float(v) if "." in v else int(v)
                except ValueError:
                    file_vars[m.group(1)] = v
        for sec, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            defines.setdefault(sec, {})
            for k, v, is_blk, _ in parse_block_items(body):
                if k is None or is_blk:
                    continue
                v_clean = v.strip().strip('"')
                if v_clean.startswith("@") and v_clean[1:] in file_vars:
                    defines[sec][k] = file_vars[v_clean[1:]]
                else:
                    try:
                        defines[sec][k] = float(v_clean) if "." in v_clean else int(v_clean)
                    except ValueError:
                        defines[sec][k] = v_clean
    for sec, kv in defines.items():
        for k, v in kv.items():
            _DEFINES_MAP[k] = v
            _DEFINES_MAP[f"{sec}.{k}"] = v
    with open(os.path.join(DATA_DIR, "defines.json"), "w", encoding="utf-8") as f:
        json.dump(defines, f, ensure_ascii=False, indent=2)
    print(f"[defines] {sum(len(v) for v in defines.values())} keys across {len(defines)} sections")
    return defines


# ============================================================
# 4. Modifier Formatter
# ============================================================
def format_modifiers(mod_body, loc_zh):
    if not mod_body:
        return []
    out = []
    for k, v, is_blk, _ in parse_block_items(mod_body):
        if k is None or is_blk:
            continue
        label = clean_vic3_text(loc_zh.get(k, k), loc_zh)
        if not label or label == k:
            label = k
        try:
            num = float(v)
            if k.endswith("_mult") or k.endswith("_rate") or "fraction" in k or "chance" in k:
                val_s = f"{num*100:+.1f}%".replace(".0%", "%")
            elif k.endswith("_bool"):
                val_s = "是" if v == "yes" else "否"
            else:
                val_s = f"{num:+g}"
        except ValueError:
            val_s = "是" if v == "yes" else ("否" if v == "no" else v)
        out.append(f"{label} {val_s}")
    return out


# ============================================================
# 5. Parse Treaty Articles (37 articles — Question 4!)
# ============================================================
def summarize_script_value_blocks(body, loc_zh):
    """Extract all desc = '...' and value/add/subtract/multiply/min/max from a script_value block."""
    if not body:
        return []
    entries = []
    # Find all blocks containing desc = "..."
    # Use iterative regex/parser over nested add/subtract/multiply blocks
    def walk(b, op_ctx=""):
        for k, v, is_blk, _ in parse_block_items(b):
            if not is_blk:
                continue
            if k in ("if", "else_if", "else"):
                walk(v, op_ctx)
            elif k in ("add", "subtract", "multiply", "divide", "value"):
                d, multi, _ = block_to_dict(v)
                desc_key = d.get("desc", "")
                if desc_key:
                    desc_zh = clean_vic3_text(loc_zh.get(desc_key, desc_key), loc_zh)
                    parts = []
                    for fk in ("value", "add", "subtract", "multiply", "divide", "min", "max"):
                        if fk in d and isinstance(d[fk], str):
                            val_raw = d[fk].strip()
                            if "\n" not in val_raw and len(val_raw) < 60:
                                parts.append(f"{fk}={val_raw}")
                    entries.append({
                        "op": k,
                        "desc_key": desc_key,
                        "desc_zh": desc_zh,
                        "detail": ", ".join(parts) if parts else "动态脚本值",
                    })
                else:
                    walk(v, k)
    walk(body)
    # Deduplicate preserving order
    seen = set()
    uniq = []
    for e in entries:
        sig = (e["op"], e["desc_key"], e["detail"])
        if sig not in seen:
            seen.add(sig)
            uniq.append(e)
    return uniq


def parse_treaty_articles(loc_zh, loc_en):
    files = sorted(glob.glob(os.path.join(GAME_DIR, "common", "treaty_articles", "*.txt")))
    articles = []
    for p in files:
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for aid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, multi, _ = block_to_dict(body)
            zh, en = loc_pair(aid, loc_zh, loc_en)
            desc_zh = clean_vic3_text(loc_zh.get(f"{aid}_desc", ""), loc_zh, 260)
            flags = parse_bare_list(d.get("flags", ""))
            req_inputs = parse_bare_list(d.get("required_inputs", ""))
            exclusions = parse_bare_list(d.get("mutual_exclusions", ""))
            techs = parse_bare_list(d.get("unlocked_by_technologies", ""))
            auto_sup = parse_bare_list(d.get("automatically_support", ""))

            # Non-fulfillment
            nf_d, _, _ = block_to_dict(d.get("non_fulfillment", "")) if d.get("non_fulfillment") else ({}, {}, [])
            nf_cons = nf_d.get("consequences", "none")
            nf_max = nf_d.get("max_consecutive_contraventions", "0")

            # Modifiers
            mods = []
            for mk, mlabel in [("source_modifier", "付出方"), ("target_modifier", "受惠方"), ("mutual_modifier", "双方")]:
                if mk in d:
                    ms = format_modifiers(d[mk], loc_zh)
                    if ms:
                        mods.append(f"[{mlabel}] " + "；".join(ms))

            # AI block
            ai_d, _, _ = block_to_dict(d.get("ai", "")) if d.get("ai") else ({}, {}, [])
            ai_cats = parse_bare_list(ai_d.get("treaty_categories", ""))
            ai_usage = parse_bare_list(ai_d.get("article_ai_usage", ""))
            inherent_raw = ai_d.get("inherent_accept_score", "").strip()
            contextual_raw = ai_d.get("contextual_accept_score", "").strip()
            inherent_factors = summarize_script_value_blocks(inherent_raw, loc_zh)
            contextual_factors = summarize_script_value_blocks(contextual_raw, loc_zh)

            # Check if on_break mentions infamy / relations
            on_break_raw = d.get("on_break", "")
            break_notes = []
            if "change_infamy" in on_break_raw:
                seg = on_break_raw[on_break_raw.find("change_infamy"):]
                m_mins = re.findall(r"\bmin\s*=\s*([0-9.]+)", seg)
                m_maxs = re.findall(r"\bmax\s*=\s*([0-9.]+)", seg)
                # Filter out 365 which belongs to remaining_binding_period
                mins_f = [x for x in m_mins if x != "365"]
                if mins_f and m_maxs:
                    break_notes.append(f"违约恶名 {mins_f[-1]}–{m_maxs[-1]}（按剩余年限）")
                elif m_maxs:
                    break_notes.append(f"违约恶名上限 {m_maxs[-1]}")
                else:
                    break_notes.append("违约产生恶名")
            if "change_relations" in on_break_raw:
                break_notes.append("违约关系下降")
            if "create_bidirectional_truce" in d.get("on_withdrawal", ""):
                break_notes.append("退出触发12月停战")

            # Wargoal
            wg_d, _, _ = block_to_dict(d.get("wargoal", "")) if d.get("wargoal") else ({}, {}, [])
            wg_contestion = wg_d.get("contestion_type", "")

            articles.append({
                "id": aid,
                "zh": zh,
                "en": en,
                "desc": desc_zh,
                "file": os.path.basename(p),
                "kind": d.get("kind", "directed"),
                "cost": int(float(d.get("cost", 0))) if str(d.get("cost", "0")).replace(".", "").isdigit() else 0,
                "maintenance_paid_by": d.get("maintenance_paid_by", "mutual" if d.get("kind") == "mutual" else ""),
                "relations_progress_per_day": d.get("relations_progress_per_day", ""),
                "relations_improvement_max": d.get("relations_improvement_max", ""),
                "flags": flags,
                "can_be_renegotiated": "can_be_renegotiated" in flags,
                "is_one_time": "is_one_time" in flags,
                "can_be_enforced": "can_be_enforced" in flags,
                "giftable": "giftable" in flags,
                "naval_threat": "ai_consider_threaten_naval_hostilities" in flags,
                "required_inputs": req_inputs,
                "mutual_exclusions": exclusions,
                "unlocked_by_technologies": [loc_pair(t, loc_zh, loc_en)[0] for t in techs],
                "non_fulfillment": f"{nf_cons} (容忍{nf_max}次)" if nf_cons != "none" else "无",
                "modifiers": " | ".join(mods) if mods else "—",
                "break_notes": "；".join(break_notes) if break_notes else "常规撕毁惩罚",
                "ai_categories": ai_cats,
                "ai_usage": ai_usage,
                "cap_min": ai_d.get("combined_acceptance_cap_min", ""),
                "cap_max": ai_d.get("combined_acceptance_cap_max", ""),
                "inherent_factors": inherent_factors,
                "contextual_factors": contextual_factors,
                "inherent_raw": inherent_raw[:3500],
                "contextual_raw": contextual_raw[:2500],
                "wargoal_contestion": wg_contestion,
            })
    with open(os.path.join(DATA_DIR, "treaty_articles.json"), "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    print(f"[treaty_articles] {len(articles)} articles")
    return articles


# ============================================================
# 6. Parse Pop Types, Buy Packages (1-99), Pop Needs
# ============================================================
def parse_pop_economy(loc_zh, loc_en):
    # Pop types
    pop_types = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "pop_types", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for pid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(pid, loc_zh, loc_en)
            q_desc_key = d.get("qualifications_growth_desc", f"{pid.upper()}_QUALIFICATIONS_DESC")
            q_desc = clean_vic3_text(loc_zh.get(q_desc_key, ""), loc_zh, 240)
            pop_types.append({
                "id": pid,
                "zh": zh,
                "en": en,
                "start_sol": float(d.get("start_quality_of_life", 5)),
                "wage_weight": float(d.get("wage_weight", 1)),
                "paid_private_wage": d.get("paid_private_wage", "no") == "yes",
                "dependent_wage": float(d.get("dependent_wage", 0)),
                "working_adult_ratio": float(d.get("working_adult_ratio", 0.25)),
                "consumption_mult": float(d.get("consumption_mult", 1)),
                "unemployment": d.get("unemployment", "no") == "yes",
                "unemployment_wealth": int(float(d.get("unemployment_wealth", 0))) if d.get("unemployment_wealth") else 0,
                "subsistence_income": d.get("subsistence_income", "no") == "yes",
                "pays_land_tax": d.get("pays_land_tax", "no") == "yes",
                "political_engagement_base": float(d.get("political_engagement_base", 0)),
                "political_engagement_literacy_factor": float(d.get("political_engagement_literacy_factor", 0)),
                "sol_change_impact": float(d.get("sol_change_impact", 0.03)),
                "qualifications_desc": q_desc or "无特殊晋升要求（可直接转入）",
            })

    # Pop needs
    pop_needs = []
    p_needs = os.path.join(GAME_DIR, "common", "pop_needs", "00_pop_needs.txt")
    with open(p_needs, encoding="utf-8-sig") as f:
        txt = f.read()
    for nid, body in extract_top_level_blocks(txt):
        if isinstance(body, tuple):
            continue
        d, multi, _ = block_to_dict(body)
        zh, en = loc_pair(nid, loc_zh, loc_en)
        entries = []
        for eb, is_blk, _ in multi.get("entry", []):
            if not is_blk:
                continue
            ed, _, _ = block_to_dict(eb)
            gid = ed.get("goods", "")
            gzh, gen = loc_pair(gid, loc_zh, loc_en)
            entries.append({
                "goods": gid,
                "zh": gzh,
                "weight": float(ed.get("weight", 1)),
                "max_supply_share": float(ed.get("max_supply_share", 1)),
                "min_supply_share": float(ed.get("min_supply_share", 0)),
            })
        pop_needs.append({
            "id": nid,
            "zh": zh,
            "en": en,
            "default": d.get("default", ""),
            "default_zh": loc_pair(d.get("default", ""), loc_zh, loc_en)[0],
            "entries": entries,
        })

    # Buy packages (Wealth 1-99)
    buy_packages = []
    p_bp = os.path.join(GAME_DIR, "common", "buy_packages", "00_buy_packages.txt")
    with open(p_bp, encoding="utf-8-sig") as f:
        txt = f.read()
    for bpid, body in extract_top_level_blocks(txt):
        if isinstance(body, tuple) or not bpid.startswith("wealth_"):
            continue
        lvl = int(bpid.split("_")[1])
        d, _, _ = block_to_dict(body)
        goods_map = {}
        if "goods" in d:
            for k, v, is_blk, _ in parse_block_items(d["goods"]):
                if k and not is_blk:
                    goods_map[k] = int(float(v))
        buy_packages.append({
            "wealth": lvl,
            "political_strength": float(d.get("political_strength", 0)),
            "total": sum(goods_map.values()),
            "goods": goods_map,
        })
    buy_packages.sort(key=lambda x: x["wealth"])

    out = {"pop_types": pop_types, "pop_needs": pop_needs, "buy_packages": buy_packages}
    with open(os.path.join(DATA_DIR, "pop_economy.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[pop_economy] {len(pop_types)} pop_types, {len(pop_needs)} pop_needs, {len(buy_packages)} buy_packages")
    return out


# ============================================================
# 7. Parse Character Ideologies & Interest Groups (Question 3!)
# ============================================================
def parse_ideologies_and_igs(loc_zh, loc_en):
    # First parse interest groups
    igs = []
    ig_to_char_ideos = defaultdict(list)
    char_ideo_to_igs = defaultdict(list)
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "interest_groups", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for igid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(igid, loc_zh, loc_en)
            base_ideos = parse_bare_list(d.get("ideologies", ""))
            char_ideos = parse_bare_list(d.get("character_ideologies", ""))
            traits = parse_bare_list(d.get("traits", ""))
            for ci in char_ideos:
                ig_to_char_ideos[igid].append(ci)
                char_ideo_to_igs[ci].append(zh)
            igs.append({
                "id": igid,
                "zh": zh,
                "en": en,
                "ideologies": [loc_pair(x, loc_zh, loc_en)[0] for x in base_ideos],
                "character_ideologies": [loc_pair(x, loc_zh, loc_en)[0] for x in char_ideos],
                "character_ideology_ids": char_ideos,
                "traits": [loc_pair(x, loc_zh, loc_en)[0] for x in traits],
            })

    # Parse ideology_values.txt for favored/disfavored laws
    ideo_vals = {}
    p_iv = os.path.join(GAME_DIR, "common", "script_values", "ideology_values.txt")
    if os.path.exists(p_iv):
        with open(p_iv, encoding="utf-8-sig") as f:
            txt = f.read()
        for vid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            laws = re.findall(r"law_type:(law_[a-z0-9_]+)", body)
            ideo_vals[vid] = [loc_pair(l, loc_zh, loc_en)[0] for l in dict.fromkeys(laws)]

    # Parse ideologies
    char_ideologies = []
    ig_ideologies = []
    stance_zh = {
        "strongly_approve": "强烈赞成",
        "approve": "赞成",
        "neutral": "中立",
        "disapprove": "反对",
        "strongly_disapprove": "强烈反对",
    }
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "ideologies", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for iid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, multi, _ = block_to_dict(body)
            zh, en = loc_pair(iid, loc_zh, loc_en)
            desc_zh = clean_vic3_text(loc_zh.get(f"{iid}_desc", ""), loc_zh, 220)
            is_char = d.get("character_ideology", "no") == "yes"
            stances = []
            for k, v, is_blk, _ in parse_block_items(body):
                if is_blk and k and k.startswith("lawgroup_"):
                    lg_zh = loc_pair(k, loc_zh, loc_en)[0]
                    st_parts = []
                    for lk, lv, lisb, _ in parse_block_items(v):
                        if lk and not lisb and lv in stance_zh:
                            st_parts.append(f"{loc_pair(lk, loc_zh, loc_en)[0]}({stance_zh[lv]})")
                    if st_parts:
                        stances.append(f"【{lg_zh}】" + "、".join(st_parts))

            if is_char:
                ig_w_raw = d.get("interest_group_leader_weight", "").strip()
                non_ig_w_raw = d.get("non_interest_group_leader_weight", "").strip()
                ig_factors = summarize_script_value_blocks(ig_w_raw, loc_zh)
                # Base value extraction
                m_base = re.search(r"value\s*=\s*\{\s*add\s*=\s*([0-9.]+)", ig_w_raw) or re.search(r"value\s*=\s*([0-9.]+)", ig_w_raw)
                base_w = float(m_base.group(1)) if m_base else 0
                # Check referenced techs/laws/triggers
                req_techs = re.findall(r"has_technology_researched\s*=\s*([a-z0-9_\-]+)", body)
                fav_laws = ideo_vals.get(f"{iid}_favoured_laws", [])
                disfav_laws = ideo_vals.get(f"{iid}_disfavoured_laws", [])
                char_ideologies.append({
                    "id": iid,
                    "zh": zh,
                    "en": en,
                    "desc": desc_zh,
                    "file": os.path.basename(p),
                    "base_weight": base_w,
                    "valid_igs": char_ideo_to_igs.get(iid, []),
                    "req_techs": [loc_pair(t, loc_zh, loc_en)[0] for t in dict.fromkeys(req_techs)],
                    "favoured_laws": fav_laws,
                    "disfavoured_laws": disfav_laws,
                    "stances": " | ".join(stances),
                    "ig_factors": ig_factors,
                    "ig_weight_raw": ig_w_raw[:2500],
                    "non_ig_weight_raw": non_ig_w_raw[:1500],
                })
            else:
                ig_ideologies.append({
                    "id": iid,
                    "zh": zh,
                    "en": en,
                    "desc": desc_zh,
                    "stances": " | ".join(stances),
                })

    out = {"interest_groups": igs, "character_ideologies": char_ideologies, "ig_ideologies": ig_ideologies}
    with open(os.path.join(DATA_DIR, "ideologies_igs.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[ideologies_igs] {len(igs)} IGs, {len(char_ideologies)} char_ideologies, {len(ig_ideologies)} ig_ideologies")
    return out


# ============================================================
# 8. Parse Core Ledgers (Goods, Buildings, PMs, Laws, Techs, etc.)
# ============================================================
def parse_core_ledgers(loc_zh, loc_en):
    ledgers = {}

    # 8.1 Goods
    goods = []
    with open(os.path.join(GAME_DIR, "common", "goods", "00_goods.txt"), encoding="utf-8-sig") as f:
        txt = f.read()
    for gid, body in extract_top_level_blocks(txt):
        if isinstance(body, tuple):
            continue
        d, _, _ = block_to_dict(body)
        zh, en = loc_pair(gid, loc_zh, loc_en)
        goods.append({
            "id": gid,
            "zh": zh,
            "en": en,
            "cost": int(float(d.get("cost", 0))),
            "category": d.get("category", ""),
            "category_zh": {"military": "军事", "staple": "基础", "industrial": "工业", "luxury": "奢侈"}.get(d.get("category", ""), d.get("category", "")),
            "traded_quantity": float(d.get("traded_quantity", 10)),
            "prestige_factor": int(float(d.get("prestige_factor", 0))),
            "consumption_tax_cost": int(float(d.get("consumption_tax_cost", 100))),
            "local": d.get("local", "no") == "yes",
            "tradeable": d.get("tradeable", "yes") != "no",
            "convoy_mult": float(d.get("convoy_cost_multiplier", 1.0)),
        })
    ledgers["goods"] = goods

    # 8.2 Construction cost script values
    const_costs = {
        "construction_cost_very_low": 100,
        "construction_cost_low": 200,
        "construction_cost_medium": 400,
        "construction_cost_high": 600,
        "construction_cost_very_high": 800,
        "construction_cost_monument": 2500,
        "construction_cost_canal": 5000,
    }
    p_bv = os.path.join(GAME_DIR, "common", "script_values", "building_values.txt")
    if os.path.exists(p_bv):
        with open(p_bv, encoding="utf-8-sig") as f:
            bv_txt = f.read()
        for k, v in re.findall(r"^(construction_cost_[a-z_]+)\s*=\s*([0-9.]+)", bv_txt, re.M):
            const_costs[k] = int(float(v))

    # 8.3 Buildings
    buildings = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "buildings", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for bid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(bid, loc_zh, loc_en)
            bg = d.get("building_group", "")
            bg_zh = loc_pair(bg, loc_zh, loc_en)[0]
            rc_raw = d.get("required_construction", "0")
            rc_val = const_costs.get(rc_raw, int(float(rc_raw)) if str(rc_raw).replace(".", "").isdigit() else 0)
            pmgs = parse_bare_list(d.get("production_method_groups", ""))
            techs = parse_bare_list(d.get("unlocking_technologies", ""))
            buildings.append({
                "id": bid,
                "zh": zh,
                "en": en,
                "group": bg_zh,
                "group_id": bg,
                "construction": rc_val,
                "city_type": d.get("city_type", "none"),
                "ownership": d.get("ownership_type", "—"),
                "techs": "、".join(loc_pair(t, loc_zh, loc_en)[0] for t in techs) or "开局可用",
                "pmg_count": len(pmgs),
                "pmgs": "、".join(loc_pair(g, loc_zh, loc_en)[0] for g in pmgs),
            })
    ledgers["buildings"] = buildings

    # 8.4 Production Methods (including state_modifiers, country_modifiers & pollution_generation!)
    pms = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "production_methods", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for pmid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(pmid, loc_zh, loc_en)
            techs = parse_bare_list(d.get("unlocking_technologies", ""))
            bm_d, _, _ = block_to_dict(d.get("building_modifiers", "")) if d.get("building_modifiers") else ({}, {}, [])
            sm_d, _, _ = block_to_dict(d.get("state_modifiers", "")) if d.get("state_modifiers") else ({}, {}, [])
            cm_d, _, _ = block_to_dict(d.get("country_modifiers", "")) if d.get("country_modifiers") else ({}, {}, [])
            inputs, outputs, jobs, others = [], [], [], []
            for scope_prefix, src_d in [("", bm_d), ("[州] ", sm_d), ("[国] ", cm_d)]:
                for subk in ("workforce_scaled", "level_scaled", "unscaled"):
                    if subk in src_d:
                        for mk, mv, isb, _ in parse_block_items(src_d[subk]):
                            if not mk or isb:
                                continue
                            if mk.startswith("goods_input_") and mk.endswith("_add"):
                                gn = mk[len("goods_input_"):-len("_add")]
                                inputs.append(f"{loc_pair(gn, loc_zh, loc_en)[0]}×{mv}")
                            elif mk.startswith("goods_output_") and mk.endswith("_add"):
                                gn = mk[len("goods_output_"):-len("_add")]
                                outputs.append(f"{loc_pair(gn, loc_zh, loc_en)[0]}×{mv}")
                            elif mk.startswith("building_employment_") and mk.endswith("_add"):
                                pn = mk[len("building_employment_"):-len("_add")]
                                jobs.append(f"{loc_pair(pn, loc_zh, loc_en)[0]} {mv}")
                            else:
                                for fm in format_modifiers(f"{mk} = {mv}", loc_zh):
                                    others.append(f"{scope_prefix}{fm}")
            if "pollution_generation" in d:
                others.append(f"[州] 污染产生 +{d['pollution_generation']}")
            # Put key non-goods outputs (construction, bureaucracy, innovation, subsistence_output) into outputs if outputs is empty
            non_goods_out = [x for x in others if any(k in x for k in ("建造", "行政", "创新", "基础设施", "自给产出", "贸易量", "征税"))]
            out_display = "、".join(outputs) if outputs else ("；".join(non_goods_out[:3]) if non_goods_out else "—")
            pms.append({
                "id": pmid,
                "zh": zh,
                "en": en,
                "file": os.path.basename(p).replace(".txt", ""),
                "techs": "、".join(loc_pair(t, loc_zh, loc_en)[0] for t in techs) or "开局",
                "tech_ids": techs,
                "inputs": "、".join(inputs) or "—",
                "outputs": out_display,
                "employment": "、".join(jobs) or "—",
                "effects": "；".join(others[:8]) or "—",
            })
    ledgers["production_methods"] = pms

    # 8.5 Laws
    laws = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "laws", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for lid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(lid, loc_zh, loc_en)
            lg = d.get("group", "")
            lg_zh = loc_pair(lg, loc_zh, loc_en)[0]
            techs = parse_bare_list(d.get("unlocking_technologies", ""))
            mods = format_modifiers(d.get("modifier", ""), loc_zh)
            inst = d.get("institution", "")
            inst_zh = loc_pair(inst, loc_zh, loc_en)[0] if inst else "—"
            inst_mods = format_modifiers(d.get("institution_modifier", ""), loc_zh)
            laws.append({
                "id": lid,
                "zh": zh,
                "en": en,
                "group": lg_zh,
                "group_id": lg,
                "progressiveness": int(float(d.get("progressiveness", 0))) if str(d.get("progressiveness", "0")).lstrip("-").replace(".", "").isdigit() else 0,
                "techs": "、".join(loc_pair(t, loc_zh, loc_en)[0] for t in techs) or "无",
                "institution": inst_zh,
                "modifier": "；".join(mods) or "—",
                "inst_modifier": "；".join(inst_mods) or "—",
            })
    ledgers["laws"] = laws

    # 8.6 Technologies
    techs_list = []
    era_map = {"era_1": 1, "era_2": 2, "era_3": 3, "era_4": 4, "era_5": 5}
    cat_map = {"production": "生产", "military": "军事", "society": "社会"}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "technology", "technologies", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for tid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(tid, loc_zh, loc_en)
            era = d.get("era", "era_1")
            cat = d.get("category", "")
            prereqs = parse_bare_list(d.get("unlocking_technologies", ""))
            mods = format_modifiers(d.get("modifier", ""), loc_zh)
            techs_list.append({
                "id": tid,
                "zh": zh,
                "en": en,
                "era": era_map.get(era, 1),
                "category": cat_map.get(cat, cat),
                "prereqs": "、".join(loc_pair(x, loc_zh, loc_en)[0] for x in prereqs) or "起始科技",
                "modifier": "；".join(mods) or "解锁建筑/生产方式/法律/条款",
            })
    ledgers["technologies"] = techs_list

    # 8.7 Political Movements
    movements = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "political_movements", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for mid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(mid, loc_zh, loc_en)
            char_ideos = re.findall(r"ideology_[a-z0-9_]+", d.get("character_ideologies", ""))
            movements.append({
                "id": mid,
                "zh": zh,
                "en": en,
                "category": loc_pair(d.get("category", ""), loc_zh, loc_en)[0],
                "ideology": loc_pair(d.get("ideology", ""), loc_zh, loc_en)[0] if d.get("ideology") else "—",
                "char_ideologies": "、".join(loc_pair(x, loc_zh, loc_en)[0] for x in dict.fromkeys(char_ideos)) or "—",
                "min_support": d.get("min_support_to_create", "默认 2.5%"),
            })
    ledgers["political_movements"] = movements

    # 8.8 Companies
    companies = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "company_types", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for cid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(cid, loc_zh, loc_en)
            btypes = parse_bare_list(d.get("building_types", ""))
            ext_b = parse_bare_list(d.get("extension_building_types", ""))
            pgoods = parse_bare_list(d.get("possible_prestige_goods", ""))
            pmods = format_modifiers(d.get("prosperity_modifier", ""), loc_zh)
            companies.append({
                "id": cid,
                "zh": zh,
                "en": en,
                "category": "特色公司" if d.get("flavored_company", "no") == "yes" else "通用公司",
                "buildings": "、".join(loc_pair(b, loc_zh, loc_en)[0] for b in btypes) or "—",
                "ext_buildings": "、".join(loc_pair(b, loc_zh, loc_en)[0] for b in ext_b) or "—",
                "prestige_goods": "、".join(loc_pair(g, loc_zh, loc_en)[0] for g in pgoods) or "—",
                "prosperity_modifier": "；".join(pmods) or "—",
            })
    ledgers["company_types"] = companies

    # 8.9 Power Bloc Principles (resolve display names via power_bloc_principle_groups!)
    pr_to_group = {}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "power_bloc_principle_groups", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for gid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            gd, _, _ = block_to_dict(body)
            for lv_id in parse_bare_list(gd.get("levels", "")):
                pr_to_group[lv_id] = gid

    roman_map = {1: "I", 2: "II", 3: "III"}
    principles = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "power_bloc_principles", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for prid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            lvl = int(prid[-1]) if prid[-1].isdigit() else 1
            grp_id = pr_to_group.get(prid)
            if grp_id:
                gzh, gen = loc_pair(grp_id, loc_zh, loc_en)
                zh = f"{gzh} {roman_map.get(lvl, lvl)}"
                en = f"{gen} {roman_map.get(lvl, lvl)}"
            else:
                zh, en = loc_pair(prid, loc_zh, loc_en)
            lmods = format_modifiers(d.get("leader_modifier", ""), loc_zh)
            mmods = format_modifiers(d.get("member_modifier", ""), loc_zh)
            nmods = format_modifiers(d.get("non_leader_modifier", ""), loc_zh)
            all_m = []
            if lmods:
                all_m.append("[领袖] " + "；".join(lmods))
            if mmods:
                all_m.append("[全员] " + "；".join(mmods))
            if nmods:
                all_m.append("[非领袖] " + "；".join(nmods))
            principles.append({
                "id": prid,
                "zh": zh,
                "en": en,
                "group": grp_id or "—",
                "level": lvl,
                "effects": " | ".join(all_m) or "特殊机制效果",
            })
    ledgers["power_bloc_principles"] = principles

    # 8.10 Diplomatic Actions & Subject Types
    diplo_actions = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "diplomatic_actions", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for did, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(did, loc_zh, loc_en)
            pact_d, _, _ = block_to_dict(d.get("pact", "")) if d.get("pact") else ({}, {}, [])
            diplo_actions.append({
                "id": did,
                "zh": zh,
                "en": en,
                "requires_approval": "是" if d.get("requires_approval", "no") == "yes" else "否",
                "cost": pact_d.get("cost", d.get("cost", "0")),
                "groups": "、".join(parse_bare_list(d.get("groups", ""))) or "general",
                "desc": clean_vic3_text(loc_zh.get(f"{did}_desc", ""), loc_zh, 140) or "—",
            })
    ledgers["diplomatic_actions"] = diplo_actions

    # 8.11 Decrees & Institutions
    decrees = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "decrees", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for did, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(did, loc_zh, loc_en)
            mods = format_modifiers(d.get("modifier", ""), loc_zh)
            techs = parse_bare_list(d.get("unlocking_technologies", ""))
            decrees.append({
                "id": did,
                "zh": zh,
                "en": en,
                "cost": int(float(d.get("cost", 100))),
                "techs": "、".join(loc_pair(t, loc_zh, loc_en)[0] for t in techs) or "开局",
                "modifier": "；".join(mods) or "—",
            })
    ledgers["decrees"] = decrees

    # 8.12 State Traits
    state_traits = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "state_traits", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for sid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(sid, loc_zh, loc_en)
            mods = format_modifiers(d.get("modifier", ""), loc_zh)
            state_traits.append({
                "id": sid,
                "zh": zh,
                "en": en,
                "modifier": "；".join(mods) or "—",
            })
    ledgers["state_traits"] = state_traits

    # 8.13 Character Traits
    char_traits = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "character_traits", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for cid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(cid, loc_zh, loc_en)
            t_type = {"personality": "性格", "skill": "技能", "condition": "状态"}.get(d.get("type", ""), d.get("type", ""))
            mods = []
            for mk, ml in [("character_modifier", "人物"), ("command_modifier", "统帅"), ("country_modifier", "国家"), ("interest_group_modifier", "集团")]:
                if mk in d:
                    ms = format_modifiers(d[mk], loc_zh)
                    if ms:
                        mods.append(f"[{ml}] " + "；".join(ms))
            char_traits.append({
                "id": cid,
                "zh": zh,
                "en": en,
                "type": t_type,
                "value": d.get("value", "1"),
                "modifier": " | ".join(mods) or "—",
            })
    ledgers["character_traits"] = char_traits

    # 8.14 Combat Units & Ships (1.15.3!)
    units = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "combat_unit_types", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for uid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(uid, loc_zh, loc_en)
            techs = parse_bare_list(d.get("unlocking_technologies", ""))
            bm = format_modifiers(d.get("battle_modifier", ""), loc_zh)
            um = format_modifiers(d.get("upkeep_modifier", ""), loc_zh)
            units.append({
                "id": uid,
                "zh": zh,
                "en": en,
                "kind": "陆军兵种",
                "group": loc_pair(d.get("group", ""), loc_zh, loc_en)[0],
                "techs": "、".join(loc_pair(t, loc_zh, loc_en)[0] for t in techs) or "开局",
                "stats": "；".join(bm) or "—",
                "upkeep": "；".join(um) or "—",
            })
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "ship_types", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for sid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(sid, loc_zh, loc_en)
            techs = parse_bare_list(d.get("unlocking_technologies", ""))
            md, _, _ = block_to_dict(d.get("modifier", "")) if d.get("modifier") else ({}, {}, [])
            stats = []
            for sk, sl in [
                ("ship_hit_points_max_add", "耐久HP"),
                ("ship_crew_max_add", "船员"),
                ("ship_hull_damage_add", "船体火力"),
                ("ship_crew_damage_add", "人员杀伤"),
                ("ship_armor_add", "护甲"),
                ("ship_movement_speed_add", "航速"),
                ("ship_accuracy_add", "精度"),
                ("ship_vulnerability_add", "易损度"),
                ("ship_screening_add", "屏护"),
                ("ship_visibility_add", "可见度"),
                ("ship_detection_add", "侦测"),
                ("ship_blockade_strength_add", "封锁力"),
                ("ship_power_projection_add", "投射"),
            ]:
                if sk in md:
                    stats.append(f"{sl} {md[sk]}")
            up_parts = []
            if "modification_construction_cost" in d:
                up_parts.append(f"改装点 {d['modification_construction_cost']}")
            if "upkeep_goods" in d:
                ug_d, _, _ = block_to_dict(d["upkeep_goods"])
                ug_s = "、".join(f"{loc_pair(k, loc_zh, loc_en)[0]}×{v}" for k, v in ug_d.items() if not isinstance(v, tuple))
                if ug_s:
                    up_parts.append(f"维护: {ug_s}")
            if "construction_goods" in d:
                cg_d, _, _ = block_to_dict(d["construction_goods"])
                cg_s = "、".join(f"{loc_pair(k, loc_zh, loc_en)[0]}×{v}" for k, v in cg_d.items() if not isinstance(v, tuple))
                if cg_s:
                    up_parts.append(f"建造: {cg_s}")
            units.append({
                "id": sid,
                "zh": zh,
                "en": en,
                "kind": "1.15海军舰型",
                "group": loc_pair(d.get("ship_group", ""), loc_zh, loc_en)[0] if d.get("ship_group") else "舰船",
                "techs": "、".join(loc_pair(t, loc_zh, loc_en)[0] for t in techs) or "开局",
                "stats": "；".join(stats) or "—",
                "upkeep": " | ".join(up_parts) or "—",
                "tech_ids": techs,
            })
    ledgers["military_units"] = units

    # 8.15 Prestige Goods (18th Ledger! All 76 prestige goods in 1.15.3)
    pg_to_comps = defaultdict(list)
    for comp in ledgers["company_types"]:
        # Re-read raw mapping from company_types files for exact IDs
        pass
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "company_types", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for cid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            cd, _, _ = block_to_dict(body)
            czh = loc_pair(cid, loc_zh, loc_en)[0]
            for pgid in parse_bare_list(cd.get("possible_prestige_goods", "")):
                if czh not in pg_to_comps[pgid]:
                    pg_to_comps[pgid].append(czh)
    goods_price_map = {g["id"]: g["cost"] for g in ledgers["goods"]}
    prestige_ledger = []
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "prestige_goods", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for pgid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(pgid, loc_zh, loc_en)
            bg = d.get("base_good", "")
            bg_zh = loc_pair(bg, loc_zh, loc_en)[0] if bg else "—"
            prestige_ledger.append({
                "id": pgid,
                "zh": zh,
                "en": en,
                "base_good": bg_zh,
                "base_good_id": bg,
                "base_price": goods_price_map.get(bg, 0),
                "prestige_bonus": d.get("prestige_bonus", "0"),
                "companies": "、".join(pg_to_comps.get(pgid, [])) or "事件/特殊产出",
            })
    ledgers["prestige_goods"] = prestige_ledger

    # Reverse-index technology unlocks so no tech shows generic "解锁建筑/生产方式/法律/条款"!
    tech_unlocks = defaultdict(list)
    for b in ledgers["buildings"]:
        for p_b in sorted(glob.glob(os.path.join(GAME_DIR, "common", "buildings", "*.txt"))):
            pass
    # Collect directly from raw files for exact tech_id matching
    for sub, tag_lbl in [
        ("buildings", "建筑"),
        ("laws", "法律"),
        ("decrees", "法令"),
        ("combat_unit_types", "兵种"),
        ("ship_types", "舰型"),
    ]:
        for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", sub, "*.txt"))):
            with open(p, encoding="utf-8-sig") as f:
                txt = f.read()
            for eid, body in extract_top_level_blocks(txt):
                if isinstance(body, tuple):
                    continue
                ed, _, _ = block_to_dict(body)
                ezh = loc_pair(eid, loc_zh, loc_en)[0]
                for tid in parse_bare_list(ed.get("unlocking_technologies", "")):
                    item = f"[{tag_lbl}]{ezh}"
                    if item not in tech_unlocks[tid]:
                        tech_unlocks[tid].append(item)
    for pm in ledgers["production_methods"]:
        for tid in pm.get("tech_ids", []):
            item = f"[PM]{pm['zh']}"
            if item not in tech_unlocks[tid]:
                tech_unlocks[tid].append(item)
        pm.pop("tech_ids", None)
    for u in ledgers["military_units"]:
        u.pop("tech_ids", None)
    for t in ledgers["technologies"]:
        ulist = tech_unlocks.get(t["id"], [])
        t["unlocks"] = "、".join(ulist[:10]) + (f" 等共{len(ulist)}项" if len(ulist) > 10 else "") if ulist else "无直接解锁"
        if t["modifier"] == "解锁建筑/生产方式/法律/条款":
            t["modifier"] = t["unlocks"] if ulist else "前置/时代过渡科技"

    with open(os.path.join(DATA_DIR, "ledgers.json"), "w", encoding="utf-8") as f:
        json.dump(ledgers, f, ensure_ascii=False, indent=2)
    print("[ledgers] " + ", ".join(f"{k}={len(v)}" for k, v in ledgers.items()))
    return ledgers


# ============================================================
# 9. Parse Glossary (Game Concepts)
# ============================================================
def parse_glossary(loc_zh, loc_en):
    glossary = []
    seen = set()
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "game_concepts", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for cid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple) or cid in seen:
                continue
            seen.add(cid)
            zh, en = loc_pair(cid, loc_zh, loc_en)
            desc_zh = clean_vic3_text(loc_zh.get(f"{cid}_desc", ""), loc_zh, 600)
            desc_en = clean_vic3_text(loc_en.get(f"{cid}_desc", ""), loc_en, 400)
            if not desc_zh:
                desc_zh = desc_en
            if zh and desc_zh:
                glossary.append({
                    "id": cid,
                    "zh": zh,
                    "en": en,
                    "desc": desc_zh,
                })
    glossary.sort(key=lambda x: x["zh"])
    with open(os.path.join(DATA_DIR, "glossary.json"), "w", encoding="utf-8") as f:
        json.dump(glossary, f, ensure_ascii=False, indent=2)
    print(f"[glossary] {len(glossary)} game concepts")
    return glossary


# ============================================================
# 10. Parse ALL Journal Entries, Events & Decisions + Cross-Links (Question 5!)
# ============================================================
COUNTRY_HINTS_IN_NAME = {
    "usa": "USA", "acw": "USA", "american": "USA", "oregon": "USA", "manifest": "USA",
    "gbr": "GBR", "british": "GBR", "britain": "GBR", "victoria": "GBR", "corn_laws": "GBR",
    "fra": "FRA", "french": "FRA", "france": "FRA", "paris_commune": "FRA", "dreyfus": "FRA", "bonapartist": "FRA", "orleanist": "FRA", "legitimist": "FRA",
    "pru": "PRU", "german": "GER", "germany": "GER", "bismarck": "PRU", "schleswig": "PRU", "north_german": "NGF",
    "aus": "AUS", "austria": "AUS", "hungary": "HUN", "danubian": "AUS", "habsburg": "AUS",
    "rus": "RUS", "russia": "RUS", "russian": "RUS", "tsar": "RUS", "cossack": "RUS", "decembrist": "RUS", "romanov": "RUS", "siberia": "RUS",
    "tur": "TUR", "ottoman": "TUR", "tanzimat": "TUR", "sick_man": "TUR",
    "chi": "CHI", "china": "CHI", "qing": "CHI", "opium": "CHI", "taiping": "CHI", "boxer": "CHI", "warlord": "CHI",
    "jap": "JAP", "japan": "JAP", "meiji": "JAP", "shogun": "JAP", "tokugawa": "JAP", "boshin": "JAP",
    "spa": "SPA", "spain": "SPA", "spanish": "SPA", "carlist": "SPA", "iberia": "SPA", "cuba": "CUB",
    "por": "POR", "portugal": "POR",
    "brz": "BRZ", "brazil": "BRZ", "pedro": "BRZ", "ragamuffin": "BRZ", "magnanimous": "BRZ",
    "bic": "BIC", "india": "BIC", "indian": "BIC", "sepoy": "BIC", "eic": "BIC", "princely": "BIC",
    "ita": "ITA", "italy": "ITA", "risorgimento": "ITA", "sardinia": "SAR", "papal": "PAP",
    "egy": "EGY", "egypt": "EGY", "suez": "EGY",
    "per": "PER", "persia": "PER", "iran": "PER",
    "mex": "MEX", "mexico": "MEX",
    "swe": "SWE", "sweden": "SWE", "norway": "NOR", "denmark": "DEN", "scandinavia": "SCA",
    "net": "NET", "netherlands": "NET", "belgium": "BEL", "bel": "BEL",
    "pol": "POL", "poland": "POL", "krakow": "KRA",
    "gre": "GRE", "greece": "GRE", "byzantium": "BYZ",
    "arg": "ARG", "argentina": "ARG", "chl": "CHL", "chile": "CHL", "peru": "PEU", "bolivia": "BOL", "paraguay": "PRG",
    "kor": "KOR", "korea": "KOR", "dai": "DAI", "siam": "SIA",
    "eth": "ETH", "ethiopia": "ETH", "saf": "SAF", "can": "CAN", "ast": "AST",
    "cuba": "CUB", "phi": "PHI", "hawaii": "HAW", "tex": "TEX", "csa": "CSA",
}


def load_country_names(loc_zh, loc_en):
    tags = {}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "country_definitions", "*.txt"))):
        with open(p, encoding="utf-8-sig") as f:
            txt = f.read()
        for tag, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple) or len(tag) != 3 or not tag.isupper():
                continue
            zh, en = loc_pair(tag, loc_zh, loc_en)
            tags[tag] = {"tag": tag, "zh": zh, "en": en}
    return tags


CULTURE_TO_MAJOR_TAGS = {
    "north_german": ["PRU", "GER"],
    "south_german": ["AUS", "GER"],
    "north_italian": ["SAR", "ITA"],
    "south_italian": ["SIC", "ITA"],
    "french": ["FRA"],
    "british": ["GBR"],
    "english": ["GBR"],
    "russian": ["RUS"],
    "turkish": ["TUR"],
    "han": ["CHI"],
    "manchu": ["CHI"],
    "japanese": ["JAP"],
    "spanish": ["SPA"],
    "portuguese": ["POR"],
    "brazilian": ["BRZ"],
    "yankee": ["USA"],
    "dixie": ["USA", "CSA"],
    "swedish": ["SWE"],
    "norwegian": ["NOR"],
    "danish": ["DEN"],
    "polish": ["POL", "KRA"],
    "persian": ["PER"],
    "misri": ["EGY"],
    "korean": ["KOR"],
    "mexican": ["MEX"],
}


def infer_countries(text, identifier, filename, valid_tags):
    found = set()
    # Explicit c:TAG references (prioritize in trigger/is_shown/possible)
    for m in re.finditer(r"\bc:([A-Z]{3})\b", text):
        t = m.group(1)
        if t in valid_tags:
            found.add(t)
    for m in re.finditer(r"was_formed_from\s*=\s*([A-Z]{3})\b", text):
        t = m.group(1)
        if t in valid_tags:
            found.add(t)
    # Culture-based country triggers (essential for PRU/GER, ITA, USA, etc.)
    for m in re.finditer(r"country_has_primary_culture\s*=\s*cu:([a-z_]+)", text):
        for t in CULTURE_TO_MAJOR_TAGS.get(m.group(1), []):
            if t in valid_tags:
                found.add(t)
    # Filename / identifier hints
    low = (identifier + "_" + filename).lower()
    for kw, tag in COUNTRY_HINTS_IN_NAME.items():
        if re.search(rf"(?:^|[_\-/\.]){re.escape(kw)}(?:$|[_\-/\.0-9])", low):
            if tag in valid_tags:
                found.add(tag)
    if "GER" in found and "PRU" in valid_tags:
        found.add("PRU")
    return sorted(found)


def extract_event_refs(text):
    refs = set()
    # trigger_event = { id = foo.1 ... } or trigger_event = foo.1
    for m in re.finditer(r"trigger_event\s*=\s*\{\s*[^}]*?\bid\s*=\s*([A-Za-z0-9_]+\.[0-9]+)", text, re.S):
        refs.add(m.group(1))
    for m in re.finditer(r"trigger_event\s*=\s*([A-Za-z0-9_]+\.[0-9]+)", text):
        refs.add(m.group(1))
    # random_events / events blocks: 10 = foo.1 or bare foo.1
    for m in re.finditer(r"(?:random_events|events)\s*=\s*\{([^}]*)\}", text, re.S):
        for ev in re.findall(r"\b([A-Za-z][A-Za-z0-9_]*\.[0-9]+)\b", m.group(1)):
            refs.add(ev)
    return sorted(refs)


def extract_je_refs(text):
    """Return ONLY JEs actually added/triggered by add_journal_entry."""
    refs = set()
    for m in re.finditer(r"add_journal_entry\s*=\s*\{\s*[^}]*?\btype\s*=\s*(je_[A-Za-z0-9_]+)", text, re.S):
        refs.add(m.group(1))
    return sorted(refs)


def extract_je_checked_refs(text, exclude=()):
    """Return JEs referenced in conditions or progress modifications (has_journal_entry / je:)."""
    ex = set(exclude)
    refs = set()
    for m in re.finditer(r"\b(?:has_journal_entry|je:)\s*=?\s*(je_[A-Za-z0-9_]+)", text):
        if m.group(1) not in ex:
            refs.add(m.group(1))
    return sorted(refs)


def humanize_script_snippet(raw, loc_zh, max_lines=10):
    """Turn a raw Paradox trigger/effect block into compact readable lines."""
    if not raw or not raw.strip():
        return ""
    lines = []
    for ln in raw.splitlines():
        s = ln.strip()
        if not s or s in ("{", "}"):
            continue
        lines.append(s)
    if not lines:
        return ""
    out = []
    for s in lines[:max_lines]:
        # Replace known tokens with Chinese hints
        s2 = re.sub(r"\blaw_type:(law_[a-z0-9_]+)", lambda m: f"法律[{loc_pair(m.group(1), loc_zh, loc_zh)[0]}]", s)
        s2 = re.sub(r"\bhas_technology_researched\s*=\s*([a-z0-9_\-]+)", lambda m: f"已研发科技[{loc_pair(m.group(1), loc_zh, loc_zh)[0]}]", s2)
        s2 = re.sub(r"\bc:([A-Z]{3})\b", lambda m: f"{loc_pair(m.group(1), loc_zh, loc_zh)[0]}({m.group(1)})", s2)
        out.append(s2)
    if len(lines) > max_lines:
        out.append(f"… (+{len(lines) - max_lines} 行)")
    return "\n".join(out)


def load_static_modifiers_summary(loc_zh):
    """Map static_modifier_id -> concise Chinese modifier summary (e.g. '威望 +25、改善关系速度 +10%')."""
    mods = {}
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "static_modifiers", "*.txt"))):
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        for mid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            parts = []
            for k, v, is_blk, _ in parse_block_items(body):
                if not k or is_blk or k == "icon":
                    continue
                parts.extend(format_modifiers(f"{k} = {v}", loc_zh))
            if parts:
                mods[mid] = "、".join(parts[:5]) + ("…" if len(parts) > 5 else "")
    print(f"[static_modifiers] {len(mods)} modifiers indexed for inline tooltip expansion")
    return mods


def parse_events_and_jes(loc_zh, loc_en):
    valid_tags = load_country_names(loc_zh, loc_en)
    static_mods = load_static_modifiers_summary(loc_zh)

    # Pass 1: Pre-collect all JE & Event Chinese titles so cross-references show Chinese titles!
    je_titles = {}
    ev_titles = {}
    je_files = sorted(glob.glob(os.path.join(GAME_DIR, "common", "journal_entries", "**", "*.txt"), recursive=True))
    ev_files = sorted(glob.glob(os.path.join(GAME_DIR, "events", "**", "*.txt"), recursive=True))
    for p in je_files:
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        for jeid, body in extract_top_level_blocks(txt):
            if not isinstance(body, tuple):
                je_titles[jeid] = loc_pair(jeid, loc_zh, loc_en)[0]
    for p in ev_files:
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        for eid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple) or "." not in eid:
                continue
            d, _, _ = block_to_dict(body)
            t_key = d.get("title", f"{eid}.t")
            if isinstance(t_key, str) and "\n" in t_key:
                m_td = re.search(r"desc\s*=\s*([A-Za-z0-9_.\-]+)", t_key)
                t_key = m_td.group(1) if m_td else f"{eid}.t"
            ev_titles[eid] = loc_pair(t_key, loc_zh, loc_en, fallback=eid)[0]

    hum = Vic3Humanizer(
        loc_zh=loc_zh,
        clean_fn=clean_vic3_text,
        parse_items_fn=parse_block_items,
        block_dict_fn=block_to_dict,
        static_mods=static_mods,
        je_titles=je_titles,
        ev_titles=ev_titles,
    )

    def fmt_script(raw, mode="trigger", max_lines=26):
        if not raw or not raw.strip():
            return [], ""
        lines = hum.humanize(raw, mode=mode, max_lines=max_lines)
        raw_trim = raw.strip()
        if len(raw_trim) > 1200:
            raw_trim = raw_trim[:1200].rstrip() + "\n# … (完整脚本请查看游戏源文件)"
        return lines, raw_trim

    # 1. Journal Entries
    jes = {}
    for p in je_files:
        rel = os.path.relpath(p, os.path.join(GAME_DIR, "common", "journal_entries")).replace("\\", "/")
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        for jeid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, multi, _ = block_to_dict(body)
            zh, en = loc_pair(jeid, loc_zh, loc_en)
            desc_zh = clean_vic3_text(loc_zh.get(f"{jeid}_reason", loc_zh.get(f"{jeid}_desc", "")), loc_zh, 400)
            grp = d.get("group", "")
            grp_zh = loc_pair(grp, loc_zh, loc_en)[0] if grp else "未分组"

            header_text = "\n".join([d.get("is_shown_when_inactive", ""), d.get("possible", ""), d.get("complete", "")])
            ctry = infer_countries(header_text or body, jeid, rel, valid_tags)
            if not ctry:
                ctry = infer_countries(body, jeid, rel, valid_tags)

            # Outcomes (1.15 style) + classic complete/fail/timeout
            outcomes = []
            for ob, isb, _ in multi.get("outcome", []):
                if not isb:
                    continue
                od, _, _ = block_to_dict(ob)
                h_zh = loc_pair(od.get("header", ""), loc_zh, loc_en)[0] if od.get("header") else "结局"
                trig_l, trig_r = fmt_script(od.get("trigger", ""), "trigger")
                eff_l, eff_r = fmt_script(od.get("effect", ""), "effect")
                outcomes.append({
                    "header": h_zh,
                    "color": od.get("color", ""),
                    "trigger": trig_l,
                    "trigger_raw": trig_r,
                    "effect": eff_l,
                    "effect_raw": eff_r,
                    "events": extract_event_refs(ob),
                    "jes": [j for j in extract_je_refs(ob) if j != jeid],
                })
            if "complete" in d or "on_complete" in d:
                trig_l, trig_r = fmt_script(d.get("complete", ""), "trigger")
                eff_l, eff_r = fmt_script(d.get("on_complete", ""), "effect")
                outcomes.append({
                    "header": "完成条件与效果 (Complete)",
                    "color": "gold_positive",
                    "trigger": trig_l,
                    "trigger_raw": trig_r,
                    "effect": eff_l,
                    "effect_raw": eff_r,
                    "events": extract_event_refs(d.get("on_complete", "")),
                    "jes": [j for j in extract_je_refs(d.get("on_complete", "")) if j != jeid],
                })
            if "fail" in d or "on_fail" in d:
                trig_l, trig_r = fmt_script(d.get("fail", ""), "trigger")
                eff_l, eff_r = fmt_script(d.get("on_fail", ""), "effect")
                outcomes.append({
                    "header": "失败条件与效果 (Fail)",
                    "color": "blue_negative",
                    "trigger": trig_l,
                    "trigger_raw": trig_r,
                    "effect": eff_l,
                    "effect_raw": eff_r,
                    "events": extract_event_refs(d.get("on_fail", "")),
                    "jes": [j for j in extract_je_refs(d.get("on_fail", "")) if j != jeid],
                })
            if "timeout" in d or "on_timeout" in d:
                eff_l, eff_r = fmt_script(d.get("on_timeout", ""), "effect")
                outcomes.append({
                    "header": f"超时 ({d.get('timeout', '')} 天)",
                    "color": "neutral",
                    "trigger": [f"• 超时天数：{d.get('timeout', '—')} 天"],
                    "trigger_raw": "",
                    "effect": eff_l,
                    "effect_raw": eff_r,
                    "events": extract_event_refs(d.get("on_timeout", "")),
                    "jes": [j for j in extract_je_refs(d.get("on_timeout", "")) if j != jeid],
                })

            pulse_events = sorted(set(
                extract_event_refs(d.get("on_weekly_pulse", ""))
                + extract_event_refs(d.get("on_monthly_pulse", ""))
                + extract_event_refs(d.get("on_yearly_pulse", ""))
            ))
            all_ev_out = sorted(set(extract_event_refs(body)))
            all_je_out = sorted(set(j for j in extract_je_refs(body) if j != jeid))
            all_je_chk = sorted(set(j for j in extract_je_checked_refs(body, exclude=all_je_out + [jeid])))
            buttons = []
            for bv, isb, _ in multi.get("scripted_button", []):
                if not isb:
                    bzh = loc_pair(bv, loc_zh, loc_en, fallback="")[0]
                    if not bzh or bzh in ("本国", "该国"):
                        buttons.append(f"动态按钮 ({bv})")
                    else:
                        buttons.append(bzh)

            shown_l, shown_r = fmt_script(d.get("is_shown_when_inactive", ""), "trigger")
            poss_l, poss_r = fmt_script(d.get("possible", ""), "trigger")
            jes[jeid] = {
                "id": jeid,
                "kind": "je",
                "zh": zh,
                "en": en,
                "desc": desc_zh,
                "group": grp_zh,
                "group_id": grp,
                "file": rel,
                "countries": ctry[:8],
                "shown": shown_l,
                "shown_raw": shown_r,
                "possible": poss_l,
                "possible_raw": poss_r,
                "outcomes": outcomes,
                "pulse_events": pulse_events,
                "buttons": buttons,
                "events_out": all_ev_out,
                "jes_out": all_je_out,
                "jes_checked": all_je_chk,
                "events_in": [],
                "jes_in": [],
                "decisions_in": [],
            }

    # 2. Events
    events = {}
    for p in ev_files:
        rel = os.path.relpath(p, os.path.join(GAME_DIR, "events")).replace("\\", "/")
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        ns = ""
        for eid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                if eid == "namespace":
                    ns = body[1]
                continue
            if "." not in eid:
                continue
            d, multi, _ = block_to_dict(body)
            zh = ev_titles.get(eid, eid)
            t_key = d.get("title", f"{eid}.t")
            if isinstance(t_key, str) and "\n" in t_key:
                m_td = re.search(r"desc\s*=\s*([A-Za-z0-9_.\-]+)", t_key)
                t_key = m_td.group(1) if m_td else f"{eid}.t"
            _, en = loc_pair(t_key, loc_zh, loc_en, fallback=eid)

            d_key = d.get("desc", f"{eid}.d")
            if isinstance(d_key, str) and "\n" in d_key:
                m_dd = re.search(r"desc\s*=\s*([A-Za-z0-9_.\-]+)", d_key)
                d_key = m_dd.group(1) if m_dd else f"{eid}.d"
            desc_zh = clean_vic3_text(loc_zh.get(d_key, ""), loc_zh, 360)

            ctry = infer_countries(d.get("trigger", "") + "\n" + body, eid, rel, valid_tags)

            options = []
            for ob, isb, _ in multi.get("option", []):
                if not isb:
                    continue
                od, _, _ = block_to_dict(ob)
                oname = od.get("name", "")
                ozh, oen = loc_pair(oname, loc_zh, loc_en) if oname else ("选项", "Option")
                o_evs = extract_event_refs(ob)
                o_jes = extract_je_refs(ob)
                o_trig_l, _ = fmt_script(od.get("trigger", ""), "trigger", max_lines=10)
                # Remove trigger/name/ai_chance blocks before humanizing option effects
                eff_l, eff_r = fmt_script(ob, "option_effect", max_lines=20)
                ai_ch = od.get("ai_chance", "")
                m_ai = re.search(r"base\s*=\s*([0-9.]+)", ai_ch) if isinstance(ai_ch, str) else None
                options.append({
                    "zh": ozh,
                    "en": oen,
                    "default": od.get("default_option", "no") == "yes",
                    "ai_base": m_ai.group(1) if m_ai else "",
                    "trigger": o_trig_l,
                    "effects": eff_l,
                    "effects_raw": eff_r,
                    "events_out": o_evs,
                    "jes_out": o_jes,
                })

            all_ev_out = sorted(set(e for e in extract_event_refs(body) if e != eid))
            all_je_out = sorted(set(extract_je_refs(body)))
            all_je_chk = sorted(set(extract_je_checked_refs(body, exclude=all_je_out)))
            trig_l, trig_r = fmt_script(d.get("trigger", ""), "trigger")
            imm_l, _ = fmt_script(d.get("immediate", ""), "effect", max_lines=10)
            events[eid] = {
                "id": eid,
                "kind": "event",
                "namespace": ns or eid.split(".")[0],
                "zh": zh,
                "en": en,
                "desc": desc_zh,
                "type": d.get("type", "country_event"),
                "hidden": d.get("hidden", "no") == "yes",
                "file": rel,
                "countries": ctry[:8],
                "trigger": trig_l,
                "trigger_raw": trig_r,
                "immediate": imm_l,
                "options": options,
                "events_out": all_ev_out,
                "jes_out": all_je_out,
                "jes_checked": all_je_chk,
                "events_in": [],
                "jes_in": [],
                "decisions_in": [],
                "on_actions_in": [],
            }

    # 3. Decisions
    decisions = {}
    dec_files = sorted(glob.glob(os.path.join(GAME_DIR, "common", "decisions", "**", "*.txt"), recursive=True))
    for p in dec_files:
        rel = os.path.relpath(p, os.path.join(GAME_DIR, "common", "decisions")).replace("\\", "/")
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        for did, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            d, _, _ = block_to_dict(body)
            zh, en = loc_pair(did, loc_zh, loc_en)
            desc_zh = clean_vic3_text(loc_zh.get(f"{did}_desc", ""), loc_zh, 280)
            ctry = infer_countries(d.get("is_shown", "") + "\n" + body, did, rel, valid_tags)
            sh_l, sh_r = fmt_script(d.get("is_shown", ""), "trigger")
            ps_l, ps_r = fmt_script(d.get("possible", ""), "trigger")
            wt_l, wt_r = fmt_script(d.get("when_taken", ""), "effect")
            dec_je_out = extract_je_refs(body)
            decisions[did] = {
                "id": did,
                "kind": "decision",
                "zh": zh,
                "en": en,
                "desc": desc_zh,
                "file": rel,
                "countries": ctry[:8],
                "is_shown": sh_l,
                "is_shown_raw": sh_r,
                "possible": ps_l,
                "possible_raw": ps_r,
                "when_taken": wt_l,
                "when_taken_raw": wt_r,
                "events_out": extract_event_refs(body),
                "jes_out": dec_je_out,
                "jes_checked": extract_je_checked_refs(body, exclude=dec_je_out),
            }

    # 4. On-actions reverse links to events/JEs
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "on_actions", "**", "*.txt"), recursive=True)):
        with open(p, encoding="utf-8-sig", errors="ignore") as f:
            txt = f.read()
        for oaid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple):
                continue
            for ev in extract_event_refs(body):
                if ev in events and oaid not in events[ev]["on_actions_in"]:
                    events[ev]["on_actions_in"].append(oaid)

    # 5. Build Bidirectional Cross-Link Index & Country Propagation!
    # Propagate JE -> Event and Event -> JE reverse links
    for jeid, je in jes.items():
        for ev in je["events_out"]:
            if ev in events:
                if jeid not in events[ev]["jes_in"]:
                    events[ev]["jes_in"].append(jeid)
                # Inherit countries if event has none
                if not events[ev]["countries"] and je["countries"]:
                    events[ev]["countries"] = list(je["countries"])
        for j2 in je["jes_out"]:
            if j2 in jes and jeid not in jes[j2]["jes_in"]:
                jes[j2]["jes_in"].append(jeid)

    for eid, ev in events.items():
        for e2 in ev["events_out"]:
            if e2 in events and eid not in events[e2]["events_in"]:
                events[e2]["events_in"].append(eid)
                if not events[e2]["countries"] and ev["countries"]:
                    events[e2]["countries"] = list(ev["countries"])
        for j2 in ev["jes_out"]:
            if j2 in jes and eid not in jes[j2]["events_in"]:
                jes[j2]["events_in"].append(eid)

    for did, dec in decisions.items():
        for ev in dec["events_out"]:
            if ev in events and did not in events[ev]["decisions_in"]:
                events[ev]["decisions_in"].append(did)
        for j2 in dec["jes_out"]:
            if j2 in jes and did not in jes[j2]["decisions_in"]:
                jes[j2]["decisions_in"].append(did)

    # Count per country
    ctry_counts = defaultdict(lambda: {"je": 0, "event": 0, "decision": 0})
    for je in jes.values():
        for c in je["countries"]:
            ctry_counts[c]["je"] += 1
    for ev in events.values():
        for c in ev["countries"]:
            ctry_counts[c]["event"] += 1
    for dec in decisions.values():
        for c in dec["countries"]:
            ctry_counts[c]["decision"] += 1

    countries_list = []
    for tag, cnt in ctry_counts.items():
        info = valid_tags.get(tag, {"tag": tag, "zh": tag, "en": tag})
        total = cnt["je"] + cnt["event"] + cnt["decision"]
        if total > 0:
            countries_list.append({
                "tag": tag,
                "zh": info["zh"],
                "en": info["en"],
                "je": cnt["je"],
                "event": cnt["event"],
                "decision": cnt["decision"],
                "total": total,
            })
    countries_list.sort(key=lambda x: (-x["je"], -x["total"], x["tag"]))

    bundle = {
        "countries": countries_list,
        "jes": list(jes.values()),
        "events": list(events.values()),
        "decisions": list(decisions.values()),
    }
    with open(os.path.join(DATA_DIR, "events_jes.json"), "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False)
    print(f"[events_jes] {len(jes)} JEs, {len(events)} Events, {len(decisions)} Decisions across {len(countries_list)} countries")
    return bundle


def main():
    print("Loading Victoria 3 1.15.3 localization (simp_chinese & english)...")
    loc_zh = load_localization("simp_chinese")
    loc_en = load_localization("english")
    print(f"[loc] simp_chinese={len(loc_zh)}, english={len(loc_en)}")

    parse_defines()
    parse_treaty_articles(loc_zh, loc_en)
    parse_pop_economy(loc_zh, loc_en)
    parse_ideologies_and_igs(loc_zh, loc_en)
    parse_core_ledgers(loc_zh, loc_en)
    parse_glossary(loc_zh, loc_en)
    parse_events_and_jes(loc_zh, loc_en)
    print("ALL VICTORIA 3 1.15.3 DATA EXTRACTED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
