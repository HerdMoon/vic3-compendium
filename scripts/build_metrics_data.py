# -*- coding: utf-8 -*-
"""
Build data/metrics.json for Victoria 3 1.15.3 Core Metrics & Full Modifier Source Reverse-Lookup (metrics.html).
Scans local Vic3 1.15.3 laws, technologies, power_bloc_principles, decrees, company_types,
production_methods, state_traits, character_traits, static_modifiers, and defines.
"""
import json, os, re, glob
from collections import defaultdict

GAME = r"G:\Program Files (x86)\Steam\steamapps\common\Victoria 3\game"
PROJ = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium"

def load_loc(lang):
    d = {}
    rx = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s+"((?:[^"\\]|\\.)*)"', re.M)
    for fn in glob.glob(os.path.join(GAME, "localization", lang, "**", "*.yml"), recursive=True):
        txt = open(fn, encoding="utf-8-sig", errors="ignore").read()
        for m in rx.finditer(txt):
            d[m.group(1)] = m.group(2)
    return d

def clean_loc(s):
    if not s:
        return ""
    s = re.sub(r'#[A-Za-z0-9_!;:]+', '', s)
    s = re.sub(r'@[a-z0-9_]+!', '', s)
    s = re.sub(r'\[Concept\([^\)]*,\s*[\'"]([^\'"]+)[\'"]\)\]', r'\1', s)
    s = re.sub(r'\[[^\]]+\]', '', s)
    s = re.sub(r'\$[A-Za-z0-9_]+\$', '', s)
    return re.sub(r'\s+', ' ', s).strip()

zh_loc = load_loc("simp_chinese")
en_loc = load_loc("english")

def tr_zh(k):
    v = zh_loc.get(k) or zh_loc.get(f"modifier_{k}") or en_loc.get(k) or k
    return clean_loc(v) or k

def tr_en(k):
    v = en_loc.get(k) or en_loc.get(f"modifier_{k}") or k
    return clean_loc(v) or k

def parse_top_blocks(txt):
    # Remove comments
    txt = re.sub(r'#[^\n]*', '', txt)
    blocks = []
    i, n = 0, len(txt)
    while i < n:
        m = re.search(r'([A-Za-z0-9_.\-]+)\s*=\s*\{', txt[i:])
        if not m:
            break
        key = m.group(1)
        start = i + m.end()
        depth = 1
        j = start
        while j < n and depth > 0:
            if txt[j] == '{':
                depth += 1
            elif txt[j] == '}':
                depth -= 1
            j += 1
        blocks.append((key, txt[start:j-1]))
        i = j
    return blocks

def extract_modifiers_from_body(body):
    # Extract modifier = { ... } / prosperity_modifier = { ... } / leader_modifier = { ... } / member_modifier = { ... } / building_modifiers / state_modifiers / country_modifiers / acceptance_modifier
    mods = []
    for m in re.finditer(r'(?:modifier|prosperity_modifier|leader_modifier|member_modifier|institution_modifier|acceptance_modifier|state_modifiers|country_modifiers|unscaled|workforce_scaled|level_scaled)\s*=\s*\{', body):
        start = m.end()
        depth, j, n = 1, start, len(body)
        while j < n and depth > 0:
            if body[j] == '{': depth += 1
            elif body[j] == '}': depth -= 1
            j += 1
        sub = body[start:j-1]
        for kv in re.finditer(r'^\s*([a-z][a-z0-9_]+_(?:add|mult|bool|impact|efficiency|factor|cap))\s*=\s*([0-9.\-]+|yes|no)\s*$', sub, re.M):
            mk, mv = kv.group(1), kv.group(2)
            mods.append((mk, mv))
    # Also catch top-level modifier keys (e.g. in static_modifiers / decrees)
    if not mods:
        for kv in re.finditer(r'^\s*([a-z][a-z0-9_]+_(?:add|mult|bool|impact|efficiency|factor|cap))\s*=\s*([0-9.\-]+|yes|no)\s*$', body, re.M):
            mods.append((kv.group(1), kv.group(2)))
    # Deduplicate keeping last/unique pairs
    seen = set()
    res = []
    for k, v in mods:
        if (k, v) not in seen:
            seen.add((k, v))
            res.append((k, v))
    return res

def fmt_val(mk, mv):
    if mv in ("yes", "no"):
        return "是" if mv == "yes" else "否"
    try:
        f = float(mv)
    except ValueError:
        return mv
    if mk.endswith("_mult") or mk.endswith("_efficiency") or mk.endswith("_impact") or "price_impact" in mk or "ratio" in mk or "fraction" in mk or "contribution_add" in mk or "throughput_add" in mk or "efficiency_add" in mk:
        if abs(f) <= 5.0:
            return f"{f*100:+.1f}%".replace(".0%", "%")
    return f"{f:+.3g}"

# Scan all source categories
mod_sources = defaultdict(list)  # mod_key -> list of {cat, id, zh, val, href}

SCAN_DIRS = [
    ("法律", r"common\laws\*.txt", "laws"),
    ("科技", r"common\technology\technologies\*.txt", "technologies"),
    ("集团原则", r"common\power_bloc_principles\*.txt", "power_bloc_principles"),
    ("州法令", r"common\decrees\*.txt", "decrees"),
    ("公司繁荣", r"common\company_types\*.txt", "company_types"),
    ("州特质", r"common\state_traits\*.txt", "state_traits"),
    ("人物特质", r"common\character_traits\*.txt", "character_traits"),
    ("生产方式", r"common\production_methods\*.txt", "production_methods"),
]

# Also map power_bloc_principles names via ledgers.json if available
ledgers_json = json.load(open(os.path.join(PROJ, "data", "ledgers.json"), encoding="utf-8"))
ledger_name_map = {}
for tab, rows in ledgers_json.items():
    if isinstance(rows, list):
        for r in rows:
            if isinstance(r, dict) and r.get("id"):
                ledger_name_map[(tab, r["id"])] = r.get("zh") or r["id"]

for cat, pattern, tab in SCAN_DIRS:
    for fn in sorted(glob.glob(os.path.join(GAME, pattern))):
        txt = open(fn, encoding="utf-8-sig", errors="ignore").read()
        for bid, body in parse_top_blocks(txt):
            if bid.startswith("@") or bid in ("modifier", "possible", "ai_weight"):
                continue
            mods = extract_modifiers_from_body(body)
            if not mods:
                continue
            name_zh = ledger_name_map.get((tab, bid)) or tr_zh(bid)
            href = f"ledgers.html?row={bid}#{tab}"
            for mk, mv in mods:
                mod_sources[mk].append({
                    "cat": cat,
                    "id": bid,
                    "zh": name_zh,
                    "val": fmt_val(mk, mv),
                    "raw": mv,
                    "href": href,
                })

# Helper to collect sources matching patterns
def collect_sources(key_patterns, extra_fixed=None):
    grouped = defaultdict(list)
    if extra_fixed:
        for cat, item in extra_fixed:
            grouped[cat].append(item)
    matched_keys = []
    for mk, items in mod_sources.items():
        if any(re.search(pat, mk) for pat in key_patterns):
            matched_keys.append(mk)
            mk_zh = tr_zh(mk)
            for it in items:
                grouped[it["cat"]].append({
                    "zh": it["zh"],
                    "val": it["val"],
                    "mod_zh": mk_zh,
                    "mod_key": mk,
                    "href": it["href"],
                })
    # Cap per-category display gracefully while keeping full count
    out_groups = []
    order = ["基础常数与条约", "法律", "科技", "集团原则", "公司繁荣", "州法令", "生产方式", "州特质", "人物特质"]
    for cat in order + [c for c in grouped if c not in order]:
        if cat not in grouped:
            continue
        arr = grouped[cat]
        # Deduplicate by (zh, mod_key)
        seen = set()
        uniq = []
        for x in arr:
            k = (x["zh"], x.get("mod_key", x.get("mod_zh", "")))
            if k not in seen:
                seen.add(k)
                uniq.append(x)
        out_groups.append({"cat": cat, "count": len(uniq), "items": uniq[:40]})
    return out_groups, sorted(matched_keys)

# Define 14 Flagship Core Metrics for Victoria 3 1.15.3
FLAGSHIP_SPECS = [
    {
        "id": "trade_advantage",
        "zh": "贸易优势 (Trade Advantage)",
        "en": "Trade Advantage & World Market Price Multiplier",
        "pillar": "economy",
        "scope": "市场 / 商品 / 进出口独立核算",
        "base": "基础 100 · 价格乘数 = 1 + 0.25 × (A_rel - 1)",
        "formula": "A = (100 + 市场产量占比[最高+200]×接入度 + 名贵出口[最高+100] + 公司贸易特许[+50] + 贸易特权[最高+100] + 条约港[最高+200] + 贸易容量加成 - 禁运[100]/交战[75]) × (1 + 名贵商船×25% + 国家/州修正)",
        "desc": "决定贸易中心在国际市场的实际进出口成交价。出口时高相对优势令卖价高于世界均价，进口时令买价低于世界均价，直接放大价差利润并抢占全球货源。",
        "chapter": ("Ch03 · 3.2 世界市场与贸易优势", "ch03-market-trade.html#world-market-trade"),
        "patterns": [r"trade_advantage"],
        "fixed": [
            ("基础常数与条约", {"zh": "贸易中心基础优势", "val": "+100", "mod_zh": "TRADE_CENTER_ADVANTAGE_BASE", "href": "ch03-market-trade.html#world-market-trade"}),
            ("基础常数与条约", {"zh": "本国市场区域产量占全球比例（×市场接入度，仅出口）", "val": "最高 +200", "mod_zh": "市场区域产量占比", "href": "ch03-market-trade.html#world-market-trade"}),
            ("基础常数与条约", {"zh": "本国市场名贵商品供给占比（仅出口）", "val": "最高 +100", "mod_zh": "名贵商品出口优势", "href": "ch11-companies.html#company-prestige"}),
            ("基础常数与条约", {"zh": "公司贸易特许权（对应产出商品出口）", "val": "+50", "mod_zh": "TRADE_ADVANTAGE_COMPANY_CHARTER_FACTOR", "href": "ch11-companies.html#company-charters"}),
            ("基础常数与条约", {"zh": "外交条约：贸易特权 (Trade Privilege)", "val": "最高 +100", "mod_zh": "按对向贸易覆盖占比缩放", "href": "ledgers.html?row=trade_privilege#treaty_articles"}),
            ("基础常数与条约", {"zh": "条约港 (Treaty Port)", "val": "最高 +200", "mod_zh": "按对向贸易覆盖占比缩放", "href": "ledgers.html?row=treaty_port#treaty_articles"}),
            ("基础常数与条约", {"zh": "贸易中心投入 100% 名贵商船", "val": "×1.25 (+25%)", "mod_zh": "整体贸易优势乘数", "href": "ch03-market-trade.html#world-market-trade"}),
            ("基础常数与条约", {"zh": "负面惩罚：被禁运 / 交战（取较重项）", "val": "-100 / -75", "mod_zh": "按对向贸易覆盖占比缩放", "href": "ch03-market-trade.html#world-market-trade"}),
        ],
    },
    {
        "id": "mapi",
        "zh": "市场接入价格影响 (MAPI)",
        "en": "Market Access Price Impact",
        "pillar": "economy",
        "scope": "州级（基准 75%，传统主义 -15%，未整合州 -10%）",
        "base": "基础 75% · 有效权重 = MAPI × 市场接入度",
        "formula": "P_local = P_state + (P_market - P_state) × (MAPI × 市场接入度)",
        "desc": "决定各州本地成交价与全国市场均价的贴合程度。MAPI 越高，跨州价差越小；把下游工厂建在原料产地同州可绕开低 MAPI 溢价。",
        "chapter": ("Ch03 · 3.1 定价公式与 MAPI", "ch03-market-trade.html#price-shortage"),
        "patterns": [r"market_access_price_impact"],
        "fixed": [
            ("基础常数与条约", {"zh": "全国基础 MAPI", "val": "75%", "mod_zh": "base_values", "href": "ch03-market-trade.html#price-shortage"}),
            ("基础常数与条约", {"zh": "未整合州惩罚", "val": "-10%", "mod_zh": "unincorporated_state", "href": "ch03-market-trade.html#price-shortage"}),
        ],
    },
    {
        "id": "throughput",
        "zh": "建筑吞吐量 (Throughput)",
        "en": "Building Throughput Multipliers",
        "pillar": "economy",
        "scope": "建筑级（同时等比例放大投入与产出，不增加雇员）",
        "base": "基础 100% + 规模经济(每级+1%) + 公司 + 名贵投入(最高+20%)",
        "formula": "总吞吐倍率 = 1 + 规模经济 + 公司加成 + 20%×名贵投入基准价占比 + 科技/州特质/法令/集团原则修正",
        "desc": "吞吐量是中后期突破人力上限的核心乘数：不增加劳动力却同步放大产出与利润率，名贵投入品提供独立于规模上限的最高 +20% 加成。",
        "chapter": ("Ch04 · 建筑财务 & Ch11 · 公司", "ch11-companies.html#company-prestige"),
        "patterns": [r"_throughput_add$", r"company_throughput_bonus"],
        "fixed": [
            ("基础常数与条约", {"zh": "规模经济（每多 1 级 +1%，基础封顶 20 级）", "val": "+1% / 级", "mod_zh": "随生产科技逐步提高封顶级数", "href": "ch04-buildings-finance.html"}),
            ("基础常数与条约", {"zh": "名贵商品作为投入品（按投入基准价占比）", "val": "最高 +20%", "mod_zh": "PRESTIGE_GOODS_INPUT_THROUGHPUT_BONUS", "href": "ch11-companies.html#company-prestige"}),
            ("基础常数与条约", {"zh": "公司基础吞吐加成（威望大国再放大）", "val": "基础 +10%", "mod_zh": "country_company_throughput_bonus_add", "href": "ch11-companies.html#company-basics"}),
            ("基础常数与条约", {"zh": "未整合州工业/政府/军事建筑惩罚", "val": "-10%", "mod_zh": "unincorporated_state", "href": "ch04-buildings-finance.html"}),
        ],
    },
    {
        "id": "reinvestment",
        "zh": "投资池再投资与效率 (Reinvestment)",
        "en": "Investment Pool Contribution & Efficiency",
        "pillar": "economy",
        "scope": "持股阶层分红扣除（先于个人分红与分红税）",
        "base": "资本家 30% / 贵族·店主·教士 20% / 工程·官僚 15% / 技工·农 10%",
        "formula": "实入池金额 = 分红 × 阶层基准率 × (1 + 经济法效率修正) × (1 - 0.5 × 自耕农持股比)",
        "desc": "决定私营资本滚雪球速度。自由放任通过正效率修正放大入池资金，传统主义与高占比自耕农会严重蒸发再投资。",
        "chapter": ("Ch04 · 4.1 建筑利润与再投资", "ch04-buildings-finance.html#profit-flow"),
        "patterns": [r"investment_pool_contribution", r"investment_pool_efficiency", r"government_dividends_efficiency", r"government_dividends_reinvestment"],
        "fixed": [
            ("基础常数与条约", {"zh": "资本家基准再投资率", "val": "30%", "mod_zh": "base_values", "href": "ch04-buildings-finance.html#profit-flow"}),
            ("基础常数与条约", {"zh": "贵族 / 店主 / 教士基准再投资率", "val": "20%", "mod_zh": "base_values", "href": "ch04-buildings-finance.html#profit-flow"}),
            ("基础常数与条约", {"zh": "工程师 / 官僚基准再投资率", "val": "15%", "mod_zh": "base_values", "href": "ch04-buildings-finance.html#profit-flow"}),
            ("基础常数与条约", {"zh": "技工 / 农民基准再投资率", "val": "10%", "mod_zh": "base_values", "href": "ch04-buildings-finance.html#profit-flow"}),
            ("基础常数与条约", {"zh": "政府分红基础效率（其余蒸发）", "val": "25%", "mod_zh": "country_government_dividends_efficiency_add", "href": "ch04-buildings-finance.html#profit-flow"}),
        ],
    },
    {
        "id": "company_slots",
        "zh": "公司槽位与免费特许权 (Company Slots & Charters)",
        "en": "Max Companies & Free Company Charters",
        "pillar": "economy",
        "scope": "国家级（超免费特许权额度每项消耗 100 权威力）",
        "base": "初始 1 公司槽（随科技/经济法/集团原则扩展）",
        "formula": "可用公司槽 = Σ(科技 + 法律 + 集团原则 + 事件)；超额设立公司会按比例削减全部公司加成（最低 33%）",
        "desc": "公司槽位与免费特许权是中后期稀缺战略资源，直接决定国家能吃下几条核心产业链与名贵商品。",
        "chapter": ("Ch11 · 公司、特许权与名贵商品", "ch11-companies.html"),
        "patterns": [r"max_companies_add", r"free_charters_add", r"company_construction_efficiency"],
        "fixed": [
            ("基础常数与条约", {"zh": "超出免费额度每项特许权权威消耗", "val": "100 权威力", "mod_zh": "COMPANY_CHARTER_AUTHORITY_COST", "href": "ch11-companies.html#company-charters"}),
            ("基础常数与条约", {"zh": "公司基础建造效率加成", "val": "+30%", "mod_zh": "country_company_construction_efficiency_bonus_add", "href": "ch11-companies.html#company-basics"}),
        ],
    },
    {
        "id": "construction_efficiency",
        "zh": "州建造效率与周建造上限 (Construction Efficiency)",
        "en": "State Construction Efficiency & Weekly Max Progress",
        "pillar": "economy",
        "scope": "州级 / 国家级",
        "base": "基础单建筑每周最高推进 10 点建造力",
        "formula": "实效周推进 = 投入建造力 × (1 + 州建造效率修正 + 公司建造效率)",
        "desc": "建造效率是“凭空打折建造点”的强力乘数，提升建造效率等价于直接降低单位工业化的财政与时间成本。",
        "chapter": ("Ch04 · 4.2 建造部门四档成本", "ch04-buildings-finance.html#ownership-privatization"),
        "patterns": [r"construction_efficiency", r"max_weekly_construction_progress", r"construction_add"],
        "fixed": [
            ("基础常数与条约", {"zh": "基础单建筑每周最大建造推进", "val": "10 点/周", "mod_zh": "country_max_weekly_construction_progress_add", "href": "ch04-buildings-finance.html#ownership-privatization"}),
            ("基础常数与条约", {"zh": "未整合州重工/军工建造效率惩罚", "val": "-50%", "mod_zh": "unincorporated_state", "href": "ch04-buildings-finance.html#ownership-privatization"}),
        ],
    },
    {
        "id": "tax_capacity",
        "zh": "征税能力与税收效率 (Tax Capacity)",
        "en": "State Tax Capacity & Taxation Efficiency",
        "pillar": "economy",
        "scope": "州级（每 1 点征税能力覆盖 10,000 人口）",
        "base": "每州基础 100 点（覆盖 100 万人）· 首都 +25%",
        "formula": "实收税比 = min(1, 州征税能力 / (州人口 / 10,000)) × (1 - 动乱税收浪费)",
        "desc": "征税能力不足不会帮百姓省钱（Pop 依然全额扣税），只会让本该进国库的税款直接蒸发。",
        "chapter": ("Ch01 · 1.3 五类税收与漏税", "ch01-pop-ledger.html#pop-taxes"),
        "patterns": [r"tax_capacity", r"tax_collection_mult"],
        "fixed": [
            ("基础常数与条约", {"zh": "每州基础征税能力", "val": "+100", "mod_zh": "state_tax_capacity_add", "href": "ch01-pop-ledger.html#pop-taxes"}),
            ("基础常数与条约", {"zh": "首都州加成", "val": "+25%", "mod_zh": "capital_state", "href": "ch01-pop-ledger.html#pop-taxes"}),
        ],
    },
    {
        "id": "literacy_education",
        "zh": "教育获取、识字率与职业资质 (Education & Qualifications)",
        "en": "Education Access, Literacy Growth & Qualifications",
        "pillar": "population",
        "scope": "Pop / 州级",
        "base": "基础识字月增速 +0.2% · 满识字创新上限 +150 / 传播 +75",
        "formula": "月增资质 = 0.0003 × W × 潜力分 × (1 + 接纳度惩罚 + 法令/机构修正)",
        "desc": "决定科技研发速度、高阶工程师/军官供给以及预期生活水平抬升速度。",
        "chapter": ("Ch01 · 1.6 识字率与职业资质", "ch01-pop-ledger.html#literacy-qualifications"),
        "patterns": [r"education_access", r"literacy_growth", r"qualification_growth", r"weekly_innovation_max", r"tech_spread"],
        "fixed": [
            ("基础常数与条约", {"zh": "基础识字月增长", "val": "+0.2% / 月", "mod_zh": "state_literacy_growth_add", "href": "ch01-pop-ledger.html#literacy-qualifications"}),
            ("基础常数与条约", {"zh": "满识字率创新上限 / 科技传播加成", "val": "+150 / +75", "mod_zh": "country_literacy_rate", "href": "ch01-pop-ledger.html#literacy-qualifications"}),
        ],
    },
    {
        "id": "expected_sol_radicals",
        "zh": "预期生活水平与激进/效忠转化 (Expected SoL & Radicals)",
        "en": "Expected SoL, Radicalism & Loyalism Modifiers",
        "pillar": "population",
        "scope": "Pop / 州级 / 国家级",
        "base": "下/中/上层基础 5 / 10 / 15 + 5×识字率（自耕农×0.25）",
        "formula": "E_SoL = (阶层基础 + 5 × 识字率 × k_sub + 税级修正) × 州修正(未整合0.67)",
        "desc": "当实际 SoL 跌破预期 SoL 时持续催生激进分子并压低工作满意度；调节税级是立竿见影的控预期手段。",
        "chapter": ("Ch01 · 1.6 预期生活水平", "ch01-pop-ledger.html#literacy-qualifications"),
        "patterns": [r"expected_sol", r"radicals_from", r"loyalists_from", r"dependent_wage_mult", r"working_adult_ratio"],
        "fixed": [
            ("基础常数与条约", {"zh": "下 / 中 / 上层基础预期 SoL", "val": "5 / 10 / 15", "mod_zh": "base_values", "href": "ch01-pop-ledger.html#literacy-qualifications"}),
            ("基础常数与条约", {"zh": "税级修正（极低 → 极高）", "val": "-1~-3 至 +3~+7", "mod_zh": "tax_modifier_*", "href": "ch01-pop-ledger.html#pop-taxes"}),
        ],
    },
    {
        "id": "legitimacy_enactment",
        "zh": "政府合法性与立法速度/通过率 (Legitimacy & Law Enactment)",
        "en": "Legitimacy, Law Enactment Time & Success/Stall",
        "pillar": "politics",
        "scope": "国家级（合法性 0–24 禁止立法）",
        "base": "立法三阶段 · 每阶段基础 100 天 · 最多 3 次挫败",
        "formula": "合法性 = 执政选票/影响力 + 统治者契合 - 超限集团(×20) - 意识形态分歧(×2.5) + 税级修正",
        "desc": "合法性分为 0–24 / 25–49 / 50–74 / 75–89 / 90–100 五档，直接决定立法能否发起与检定周期长短。",
        "chapter": ("Ch05 · 5.1 合法性 & 5.3 立法", "ch05-politics-laws.html#law-enactment"),
        "patterns": [r"legitimacy_", r"law_enactment_"],
        "fixed": [
            ("基础常数与条约", {"zh": "外交条约：立法承诺加成", "val": "+5% / 位阶差", "mod_zh": "LAW_ENACTMENT_LAW_COMMITMENT_EFFECT", "href": "ch05-politics-laws.html#law-enactment"}),
            ("基础常数与条约", {"zh": "超上限每多 1 个执政集团/政党", "val": "-20 合法性", "mod_zh": "合法性惩罚", "href": "ch05-politics-laws.html#ig-thresholds"}),
        ],
    },
    {
        "id": "political_strength",
        "zh": "人群政治力量与投票权 (Political Strength & Votes)",
        "en": "Political Strength & Voting Power Modifiers",
        "pillar": "politics",
        "scope": "Pop / 州级 / 国家级",
        "base": "财富查 buy_packages 基数 · 首都 +25% · 未整合 -50%",
        "formula": "Clout_IG = (Σ 活跃人口财富政治力量 + 政党选票政治力量) / 全国总政治力量",
        "desc": "决定各利益集团在国家政治中的话语权占比（>20% 强权特质翻倍，<4% 边缘化特质减半）。",
        "chapter": ("Ch05 · 5.1 人群政治参与与政治力量", "ch05-politics-laws.html#pop-political-power"),
        "patterns": [r"pol_str_mult", r"political_strength", r"voting_power"],
        "fixed": [
            ("基础常数与条约", {"zh": "首都州人群政治力量加成", "val": "+25%", "mod_zh": "capital_state", "href": "ch05-politics-laws.html#pop-political-power"}),
            ("基础常数与条约", {"zh": "未整合州人群政治力量惩罚", "val": "-50%", "mod_zh": "unincorporated_state", "href": "ch05-politics-laws.html#pop-political-power"}),
        ],
    },
    {
        "id": "infamy_leverage",
        "zh": "恶名衰减、外交声誉与集团杠杆 (Infamy & Leverage)",
        "en": "Infamy Generation/Decay, Diplo Reputation & Bloc Leverage",
        "pillar": "diplomacy",
        "scope": "国家级（净杠杆 ≥200 具备入群邀请资格）",
        "base": "基础恶名年衰减 -5.0/年 · 单国原始杠杆池上限 1,000",
        "formula": "恶名年衰减 = 5.0 × (1 + 剩余影响力加成 + 科技/原则修正)；杠杆每周向目标漂移 2%",
        "desc": "控制扩张节奏、包围网红线（25/50/100）以及通过经济/外交手段将他国拉入国家集团的速度。",
        "chapter": ("Ch08 · 国家集团与恶名", "ch08-blocs-plays.html#power-blocs"),
        "patterns": [r"infamy_", r"leverage_", r"diplomatic_reputation", r"influence_mult", r"influence_add"],
        "fixed": [
            ("基础常数与条约", {"zh": "基础恶名年衰减", "val": "-5.0 / 年", "mod_zh": "INFAMY_DECAY", "href": "ch08-blocs-plays.html#diplomatic-plays-infamy"}),
            ("基础常数与条约", {"zh": "亲/反外游说团杠杆加成", "val": "±500 × Clout", "mod_zh": "LEVERAGE_LOBBY_CLOUT_FACTOR", "href": "ch08-blocs-plays.html#power-blocs"}),
        ],
    },
    {
        "id": "liberty_desire",
        "zh": "属国自由渴望 (Subject Liberty Desire)",
        "en": "Subject Liberty Desire Weekly Modifiers",
        "pillar": "diplomacy",
        "scope": "属国关系（<25 低恶名降级 / ≥75 自治 / ≥90 独立）",
        "base": "基础自然增长 +0.10 / 周（友好关系 -0.10 仅打平）",
        "formula": "周变动 = +0.10 + 外交关系(-0.20~正涨) + 经济依赖(-) + 军力对比 + 法律/集团原则/民族觉醒修正",
        "desc": "决定属国是否温顺可吞并或爆发独立战争的核心晴雨表。",
        "chapter": ("Ch08 · 8.2 属国自由渴望账本", "ch08-blocs-plays.html#liberty-desire"),
        "patterns": [r"liberty_desire"],
        "fixed": [
            ("基础常数与条约", {"zh": "属国每周基础自然增长", "val": "+0.10 / 周", "mod_zh": "基础涨势", "href": "ch08-blocs-plays.html#liberty-desire"}),
            ("基础常数与条约", {"zh": "亲密(≥80) / 友好(50–79) 关系", "val": "-0.20 / -0.10 / 周", "mod_zh": "外交关系档位", "href": "ch08-blocs-plays.html#liberty-desire"}),
        ],
    },
    {
        "id": "military_combat",
        "zh": "陆海军攻防、士气与恢复率 (Military Combat & Recovery)",
        "en": "Unit Offense, Defense, Morale, Kill Rate & Recovery",
        "pillar": "military",
        "scope": "部队 / 指挥官 / 国家级",
        "base": "军官比例 <75% 线性降攻防（缺光 -50%）· 组织度 100 天满",
        "formula": "单位投射 = (攻 + 防) / 2 × 人力 / 1,000；名贵军需品同步提升部队攻防",
        "desc": "攻防质量收益远胜纯人海，高康复率可大幅降低战争永久阵亡与受抚养人负担。",
        "chapter": ("Ch09 · 陆海军事与战争", "ch09-military-naval.html"),
        "patterns": [r"unit_offense", r"unit_defense", r"unit_morale", r"unit_recovery", r"unit_kill_rate", r"military_formation_organization"],
        "fixed": [
            ("基础常数与条约", {"zh": "军官低于理想比 75% 惩罚", "val": "线性至 -50% 攻防", "mod_zh": "OFFICERS_TO_SERVICEMEN_RATIO_THRESHOLD", "href": "ch09-military-naval.html#land-combat"}),
        ],
    },
]

flagships = []
for spec in FLAGSHIP_SPECS:
    groups, mkeys = collect_sources(spec["patterns"], spec.get("fixed"))
    total_src = sum(g["count"] for g in groups)
    flagships.append({
        "id": spec["id"],
        "zh": spec["zh"],
        "en": spec["en"],
        "pillar": spec["pillar"],
        "scope": spec["scope"],
        "base": spec["base"],
        "formula": spec["formula"],
        "desc": spec["desc"],
        "chapter_lbl": spec["chapter"][0],
        "chapter_href": spec["chapter"][1],
        "total_sources": total_src,
        "groups": groups,
        "matched_keys": mkeys[:16],
    })

# Build full all-modifiers reverse-lookup table (top meaningful modifiers with >=1 source)
all_mods = []
for mk, items in sorted(mod_sources.items(), key=lambda kv: (-len(kv[1]), kv[0])):
    # Deduplicate items
    seen = set()
    uniq = []
    for it in items:
        k = (it["cat"], it["id"], it["val"])
        if k not in seen:
            seen.add(k)
            uniq.append({"cat": it["cat"], "zh": it["zh"], "val": it["val"], "href": it["href"]})
    if not uniq:
        continue
    scope = "国家" if mk.startswith("country_") else "州" if mk.startswith("state_") else "建筑" if mk.startswith("building_") else "军事" if mk.startswith(("unit_", "military_", "battle_")) else "人物/集团" if mk.startswith(("character_", "interest_group_", "political_")) else "其他"
    cats_summary = defaultdict(int)
    for u in uniq:
        cats_summary[u["cat"]] += 1
    preview = " · ".join(f"{c}×{n}" for c, n in sorted(cats_summary.items(), key=lambda x: -x[1])[:4])
    all_mods.append({
        "key": mk,
        "zh": tr_zh(mk),
        "en": tr_en(mk),
        "scope": scope,
        "count": len(uniq),
        "preview": preview,
        "sources": uniq[:80],
    })

out = {
    "flagships": flagships,
    "all_mods": all_mods,
    "stats": {
        "flagships": len(flagships),
        "all_mods": len(all_mods),
        "total_links": sum(m["count"] for m in all_mods),
    },
}

dst = os.path.join(PROJ, "data", "metrics.json")
with open(dst, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(f"Wrote {dst}: {len(flagships)} flagship metrics, {len(all_mods)} unique modifiers ({out['stats']['total_links']} source links)")
