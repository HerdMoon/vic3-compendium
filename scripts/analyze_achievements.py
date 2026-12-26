# -*- coding: utf-8 -*-
"""
Parse local Steam achievement cache (AppID 529340) + Victoria 3 1.15.3 achievement definitions
and starting-country triggers to analyze remaining achievements and campaign grouping.
"""
import datetime
import glob
import json
import os
import re
import struct
import sys

GAME_DIR = r"G:\Program Files (x86)\Steam\steamapps\common\Victoria 3\game"
STEAM_STATS_DIR = r"G:\Program Files (x86)\Steam\appcache\stats"
PROJ_DIR = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium"
DATA_DIR = os.path.join(PROJ_DIR, "data")
SCRIPTS_DIR = os.path.join(PROJ_DIR, "scripts")
sys.path.insert(0, SCRIPTS_DIR)

from extract_game_data import extract_top_level_blocks, block_to_dict, load_localization, clean_vic3_text, loc_pair


# ============================================================
# 1. Valve Binary VDF Parser
# ============================================================
def parse_binary_vdf(data, pos=0):
    res = {}
    n = len(data)
    while pos < n:
        t = data[pos]
        pos += 1
        if t == 0x08:  # end of object
            break
        # Read null-terminated key
        end = data.index(0x00, pos)
        key = data[pos:end].decode("utf-8", errors="replace")
        pos = end + 1

        if t == 0x00:  # nested object
            val, pos = parse_binary_vdf(data, pos)
        elif t == 0x01:  # string
            end = data.index(0x00, pos)
            val = data[pos:end].decode("utf-8", errors="replace")
            pos = end + 1
        elif t == 0x02:  # int32
            val = struct.unpack_from("<i", data, pos)[0]
            pos += 4
        elif t == 0x03:  # float32
            val = struct.unpack_from("<f", data, pos)[0]
            pos += 4
        elif t == 0x04:  # ptr
            val = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        elif t == 0x05:  # wstring
            end = pos
            while data[end:end + 2] != b"\x00\x00":
                end += 2
            val = data[pos:end].decode("utf-16-le", errors="replace")
            pos = end + 2
        elif t == 0x06:  # color
            val = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        elif t == 0x07:  # uint64
            val = struct.unpack_from("<Q", data, pos)[0]
            pos += 8
        else:
            raise ValueError(f"Unknown VDF type 0x{t:02x} at offset {pos - 1} for key {key}")
        res[key] = val
    return res, pos


def load_steam_progress():
    schema_path = os.path.join(STEAM_STATS_DIR, "UserGameStatsSchema_529340.bin")
    user_files = sorted(glob.glob(os.path.join(STEAM_STATS_DIR, "UserGameStats_*_529340.bin")))
    if not user_files:
        raise FileNotFoundError("No UserGameStats_*_529340.bin found")
    user_path = user_files[0]

    schema, _ = parse_binary_vdf(open(schema_path, "rb").read())
    user, _ = parse_binary_vdf(open(user_path, "rb").read())

    # Extract achievement bit definitions from schema:
    # schema["529340"]["stats"][stat_idx] where type == 4 (ACHIEVEMENTS) has "bits": {bit_idx: {"name": api_name, "display": ...}}
    app_schema = schema.get("529340", next(iter(schema.values())))
    stats_schema = app_schema.get("stats", {})

    # Extract user achievement bitmasks & unlock timestamps:
    # user["cache"][stat_id_str] = {"data": int32_bitmask, "AchievementTimes": {bit_idx_str: unix_ts}}
    cache = user.get("cache", user.get("529340", {}))

    progress = {}
    for stat_id_str, sdef in stats_schema.items():
        if not isinstance(sdef, dict):
            continue
        bits = sdef.get("bits", {})
        if not bits:
            continue
        ust = cache.get(stat_id_str, {})
        bitmask = ust.get("data", 0) if isinstance(ust, dict) else 0
        if bitmask < 0:
            bitmask = bitmask & 0xFFFFFFFF
        ach_times = ust.get("AchievementTimes", {}) if isinstance(ust, dict) else {}
        for bit_idx_str, bdef in bits.items():
            if not isinstance(bdef, dict):
                continue
            api_name = bdef.get("name", "")
            bit_idx = int(bit_idx_str)
            unlocked = bool((bitmask >> bit_idx) & 1)
            ts = ach_times.get(bit_idx_str, 0) if isinstance(ach_times, dict) else 0
            if ts and ts > 0:
                unlocked = True
                dt = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
            else:
                dt = ""
            disp = bdef.get("display", {})
            s_name = disp.get("name", {}) if isinstance(disp, dict) else {}
            s_desc = disp.get("desc", {}) if isinstance(disp, dict) else {}
            progress[api_name] = {
                "api_name": api_name,
                "unlocked": unlocked,
                "unlock_date": dt,
                "steam_zh": s_name.get("schinese", "") if isinstance(s_name, dict) else "",
                "steam_en": s_name.get("english", "") if isinstance(s_name, dict) else "",
                "steam_desc_zh": s_desc.get("schinese", "") if isinstance(s_desc, dict) else "",
                "steam_desc_en": s_desc.get("english", "") if isinstance(s_desc, dict) else "",
            }
    print(f"[steam] Parsed {len(progress)} achievements from {os.path.basename(user_path)}; unlocked={sum(1 for x in progress.values() if x['unlocked'])}")
    return progress


# ============================================================
# 2. Scan *_ach_possible variable assignments across game files
# ============================================================
def scan_ach_possible_origins():
    """Accurately map each `xxx_ach_possible` variable to the exact country block that sets it."""
    origins = {}
    search_dirs = [
        os.path.join(GAME_DIR, "common", "history"),
        os.path.join(GAME_DIR, "common", "scripted_effects"),
        os.path.join(GAME_DIR, "common", "on_actions"),
    ]
    from extract_game_data import parse_block_items
    for sd in search_dirs:
        for p in glob.glob(os.path.join(sd, "**", "*.txt"), recursive=True):
            try:
                txt = open(p, encoding="utf-8-sig", errors="ignore").read()
            except OSError:
                continue
            if "_ach_possible" not in txt:
                continue
            m_fn = re.match(r"^([a-z]{3})\s*-", os.path.basename(p).lower())
            fn_tag = m_fn.group(1).upper() if m_fn else None

            def walk_scope(body, cur_tags):
                for k, v, is_blk, _ in parse_block_items(body):
                    if not k:
                        continue
                    if is_blk:
                        next_tags = set(cur_tags)
                        if k.startswith("c:"):
                            next_tags = {k[2:5].upper()}
                        walk_scope(v, next_tags)
                    else:
                        if k == "set_variable" and v.endswith("_ach_possible"):
                            origins.setdefault(v, {"tags": set()})
                            origins[v]["tags"].update(cur_tags)
                        elif k == "name" and v.endswith("_ach_possible"):
                            origins.setdefault(v, {"tags": set()})
                            origins[v]["tags"].update(cur_tags)

            walk_scope(txt, {fn_tag} if fn_tag else set())
    return origins


def main():
    steam_prog = load_steam_progress()
    loc_zh = load_localization("simp_chinese")
    loc_en = load_localization("english")
    var_origins = scan_ach_possible_origins()

    dlc_labels = {
        "base_achievements.txt": "本体 (Base)",
        "ip1_voice_of_the_people_achievements.txt": "人民之声 (VotP)",
        "rp1_colossus_of_the_south_achievements.txt": "南美巨人 (CotS)",
        "ep1_sphere_of_influence_achievements.txt": "势力范围 (SoI)",
        "ip2_pivot_of_empire_achievements.txt": "帝国枢轴 (PoE)",
        "mp1_charters_of_commerce_achievements.txt": "商业特许 (CoC)",
        "ip3_national_awakening_achievements.txt": "民族觉醒 (NA)",
        "ip4_iberian_twilight_achievements.txt": "伊比利亚暮光 (IT)",
        "ip5_state_and_revolution_achievements.txt": "国家与革命 (S&R)",
        "ep2_the_great_wave_achievements.txt": "巨浪 (TGW)",
    }

    achievements = []
    seen = set()
    for p in sorted(glob.glob(os.path.join(GAME_DIR, "common", "achievements", "*.txt"))):
        fn = os.path.basename(p)
        txt = open(p, encoding="utf-8-sig", errors="ignore").read()
        for aid, body in extract_top_level_blocks(txt):
            if isinstance(body, tuple) or aid in seen:
                continue
            seen.add(aid)
            d, _, _ = block_to_dict(body)
            poss_raw = d.get("possible", "").strip()
            happ_raw = d.get("happened", "").strip()

            # Match Steam progress (case-insensitive fallback)
            sp = steam_prog.get(aid) or steam_prog.get(aid.upper()) or steam_prog.get(f"achievement_{aid}")
            if not sp:
                # Try matching without underscores or prefix
                for k, v in steam_prog.items():
                    if k.lower() == aid.lower() or k.lower().endswith("_" + aid.lower()):
                        sp = v
                        break

            # Localization
            zh_n = (sp["steam_zh"] if sp and sp["steam_zh"] else "") or clean_vic3_text(loc_zh.get(f"ACHIEVEMENT_{aid}", loc_zh.get(aid, "")), loc_zh)
            en_n = (sp["steam_en"] if sp and sp["steam_en"] else "") or clean_vic3_text(loc_en.get(f"ACHIEVEMENT_{aid}", loc_en.get(aid, "")), loc_en)
            zh_d = (sp["steam_desc_zh"] if sp and sp["steam_desc_zh"] else "") or clean_vic3_text(loc_zh.get(f"ACHIEVEMENT_DESC_{aid}", loc_zh.get(f"{aid}_desc", "")), loc_zh)
            en_d = (sp["steam_desc_en"] if sp and sp["steam_desc_en"] else "") or clean_vic3_text(loc_en.get(f"ACHIEVEMENT_DESC_{aid}", loc_en.get(f"{aid}_desc", "")), loc_en)

            # Determine starting tags from possible + var_origins
            start_tags = set(re.findall(r"\bc:([A-Z]{3})\b", poss_raw))
            for vm in re.findall(r"([a-z0-9_]+_ach_possible)", poss_raw):
                if vm in var_origins:
                    start_tags.update(var_origins[vm]["tags"])
            # Also capture tags mentioned in happened (e.g. forming a country or playing specific tag)
            happ_tags = set(re.findall(r"\bc:([A-Z]{3})\b", happ_raw))

            achievements.append({
                "id": aid,
                "dlc": dlc_labels.get(fn, fn),
                "file": fn,
                "zh": zh_n or en_n or aid,
                "en": en_n or aid,
                "desc_zh": zh_d or en_d,
                "desc_en": en_d,
                "unlocked": bool(sp["unlocked"]) if sp else False,
                "unlock_date": sp["unlock_date"] if sp else "",
                "matched_steam": sp is not None,
                "start_tags": sorted(start_tags),
                "happ_tags": sorted(happ_tags),
                "possible_raw": poss_raw,
                "happened_raw": happ_raw,
            })

    out_path = os.path.join(DATA_DIR, "achievements_status.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(achievements, f, ensure_ascii=False, indent=2)

    unlocked = [a for a in achievements if a["unlocked"]]
    locked = [a for a in achievements if not a["unlocked"]]
    unmatched = [a for a in achievements if not a["matched_steam"]]
    print(f"Total Vic3 1.15.3 achievements: {len(achievements)}")
    print(f"  Unlocked:  {len(unlocked)}")
    print(f"  Remaining: {len(locked)}")
    print(f"  Unmatched in Steam cache: {len(unmatched)}")
    if unmatched:
        print("  Unmatched IDs:", [a["id"] for a in unmatched[:15]])

    print("\n=== UNLOCKED ACHIEVEMENTS ===")
    for a in sorted(unlocked, key=lambda x: x["unlock_date"] or "9999"):
        print(f"  [OK] {a['unlock_date']:10s} | {a['dlc']:14s} | {a['zh']} ({a['en']})")

    print("\n=== REMAINING LOCKED ACHIEVEMENTS ===")
    for a in locked:
        st = ",".join(a["start_tags"]) or "ANY"
        print(f"  [  ] {a['dlc']:14s} | start={st:10s} | {a['zh']} ({a['en']}) :: {a['desc_zh']}")


if __name__ == "__main__":
    main()
