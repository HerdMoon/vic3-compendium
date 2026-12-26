# -*- coding: utf-8 -*-
"""
Static Site Generator for 《维多利亚 3 · 系统图谱与速查典》 (Victoria 3 1.15.3 Ivan-Chai).
Outputs cleanly to docs/ with zero external dependencies and full offline file:// support.
"""
import json
import os
import re
import sys
from html import escape

PROJ_DIR = r"C:\Users\seepath\.gemini\antigravity\scratch\vic3-compendium"
SCRIPTS_DIR = os.path.join(PROJ_DIR, "scripts")
DATA_DIR = os.path.join(PROJ_DIR, "data")
DOCS_DIR = os.path.join(PROJ_DIR, "docs")
ASSETS_DIR = os.path.join(DOCS_DIR, "assets")
LEDGERS_JS_DIR = os.path.join(ASSETS_DIR, "ledgers")

os.makedirs(LEDGERS_JS_DIR, exist_ok=True)
sys.path.insert(0, SCRIPTS_DIR)

from chapters_1_5 import CHAPTERS_1_5
from chapters_6_10 import CHAPTERS_6_10
from graph_data import GRAPH_BUNDLE
from svg_diagrams import CHAPTER_DIAGRAMS, build_home_svg

ALL_CHAPTERS = CHAPTERS_1_5 + CHAPTERS_6_10
ASSET_VER = "v=20261226c"


def load_json(name):
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def write_js(path, prefix, obj, suffix=";\n"):
    with open(path, "w", encoding="utf-8") as f:
        f.write(prefix)
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write(suffix)


def build_sidebar(active_slug, stats):
    tools = [
        ("index.html", "总览与导览 · Overview", "var(--accent)"),
        ("metrics.html", "★ 核心数值与修正来源反查", "#b52b3b"),
        ("econ-model.html", "★ 建筑闭环与名贵商品评测 (1.15.3)", "#b45309"),
        ("events.html", f"★ 事件/日志关联器 ({stats['events_total']:,})", "#9b2c3d"),
        ("treaty-calc.html", "★ 外交条约意愿模拟器 (36款)", "var(--p-diplomacy)"),
        ("pop-economy.html", "★ Pop/自耕农账本与消费包(1-99)", "var(--p-population)"),
        ("achievements.html", "★ 全成就通关路线图 (47档/88项)", "#1d6b6e"),
        ("ledgers.html", "18 大核心数据速查表", "var(--p-economy)"),
        ("lab.html", "红线墙 / 4合1实算 / 排障台", "var(--p-politics)"),
        ("map.html", "交互概念因果星图 (24节点)", "var(--accent-2)"),
        ("glossary.html", f"官方概念词典 ({stats['glossary']}词条)", "var(--p-culture)"),
    ]
    p_cols = {
        "population": "var(--p-population)",
        "economy": "var(--p-economy)",
        "politics": "var(--p-politics)",
        "diplomacy": "var(--p-diplomacy)",
        "military": "var(--p-military)",
        "culture": "var(--p-culture)",
    }
    tool_links = "".join(
        f'<a href="{href}" class="nav-link{" active" if active_slug == href else ""}"><span class="nav-dot" style="background:{dot}"></span><span>{escape(lbl)}</span></a>'
        for href, lbl, dot in tools
    )
    ch_links = "".join(
        f'<a href="{ch["slug"]}" class="nav-link{" active" if active_slug == ch["slug"] else ""}"><span class="nav-dot" style="background:{p_cols[ch["pillar"]]}"></span><span>{ch["num"]} · {escape(ch["title"].split("、")[0].split("与")[0][:11])}</span></a>'
        for ch in ALL_CHAPTERS
    )
    return f'''<aside class="sidebar" aria-label="主导航">
  <a href="index.html" class="brand-box">
    <div class="brand-mark">V3</div>
    <div class="brand-meta">
      <strong>维多利亚 3 · 图谱典</strong>
      <small>VIC3 1.15.3 · IVAN-CHAI</small>
    </div>
  </a>
  <div class="sidebar-controls">
    <button type="button" class="btn-pill btn-search" data-open-search>
      <span>秒查公式 / 条约 / 日志</span>
      <span class="kbd">Ctrl+K</span>
    </button>
    <button type="button" class="btn-pill" data-theme-toggle title="切换明暗主题">☾</button>
  </div>
  <div class="nav-group">
    <div class="nav-caption">枢纽与交互工具</div>
    {tool_links}
  </div>
  <div class="nav-group">
    <div class="nav-caption">六大支柱 · 十一章深度精讲</div>
    {ch_links}
  </div>
  <div class="sidebar-foot">
    基准版本：Victoria 3 <strong>1.15.3 (Ivan-Chai)</strong><br>
    底层直采：00_defines / 00_ai / 36条约 / 48意识形态 / 449日志 / 2,407事件
  </div>
</aside>'''


def wrap_page(title, desc, active_slug, page_kind, main_html, stats, right_toc_html="", scripts=()):
    sidebar = build_sidebar(active_slug, stats)
    grid_cls = "content-grid" if right_toc_html else "content-grid wide"
    toc_block = f'<aside class="toc-panel"><div class="toc-title">本页章节目录</div><div class="toc-list">{right_toc_html}</div></aside>' if right_toc_html else ""
    extra_scripts = "\n  ".join(f'<script defer src="{s}?{ASSET_VER}"></script>' for s in scripts)
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} · 维多利亚 3 系统图谱与速查典 (1.15.3)</title>
  <meta name="description" content="{escape(desc)}">
  <link rel="stylesheet" href="assets/styles.css?{ASSET_VER}">
  <script defer src="assets/search-index.js?{ASSET_VER}"></script>
  {extra_scripts}
  <script defer src="assets/app.js?{ASSET_VER}"></script>
  <script defer src="assets/interactive.js?{ASSET_VER}"></script>
</head>
<body data-page="{escape(page_kind)}">
  <a class="skip-link" href="#main">跳到正文</a>
  <header class="mobile-bar">
    <button type="button" class="btn-pill" data-nav-toggle>☰ 目录</button>
    <strong style="font-size:14px">{escape(title)}</strong>
    <div style="display:flex;gap:6px">
      <button type="button" class="btn-pill" data-open-search>搜</button>
      <button type="button" class="btn-pill" data-theme-toggle>☾</button>
    </div>
  </header>
  <div class="app-shell">
    {sidebar}
    <main id="main" class="main-area">
      <div class="{grid_cls}">
        <div class="article-col">{main_html}</div>
        {toc_block}
      </div>
    </main>
  </div>
  <div id="cmd-modal" class="cmd-backdrop" role="dialog" aria-modal="true" aria-label="全局快速检索">
    <div class="cmd-dialog">
      <div class="cmd-input-wrap">
        <span style="color:var(--ink-muted);font-weight:700">⌘</span>
        <input id="cmd-input" class="cmd-input" type="search" autocomplete="off" placeholder="输入受抚养、工资、意识形态、条约、续签、明治、鸦片、1000、MAPI…">
        <span class="kbd">ESC</span>
      </div>
      <div id="cmd-results" class="cmd-results"></div>
    </div>
  </div>
</body>
</html>'''


def wrap_tables(html_str):
    return re.sub(r'(<table class="data-table">.*?</table>)', r'<div class="table-wrap">\1</div>', html_str, flags=re.S)


def compile_assets(treaty_articles, pop_econ, ideo_igs, ledgers, glossary, events_jes, econ_model, metrics_data, ach_data):
    # Prepare enriched ledger JS chunks
    ta_rows = []
    for a in treaty_articles:
        cap_s = f"{a['cap_min'] or '—'} / {a['cap_max'] or '—'}" if (a["cap_min"] or a["cap_max"]) else "无上限"
        brief = "；".join(f"{f['desc_zh']}({f['detail']})" for f in (a["inherent_factors"] or [])[:3]) or "无固定分项"
        ta_rows.append({
            **a,
            "kind": "双向" if a["kind"] == "mutual" else "单向",
            "reneg_lbl": "可改" if a["can_be_renegotiated"] else ("一次性/锁死" if a["is_one_time"] else "🔒续签锁死"),
            "cap_lbl": cap_s,
            "factors_brief": brief[:120] + ("…" if len(brief) > 120 else ""),
        })
    write_js(os.path.join(LEDGERS_JS_DIR, "treaty_articles.js"), 'window.__VIC3_LEDGER_REGISTER__("treaty_articles",', ta_rows, ");\n")

    ci_rows = []
    for c in ideo_igs["character_ideologies"]:
        ci_rows.append({
            **c,
            "valid_igs_s": "、".join(c["valid_igs"]) or "运动/事件触发",
            "req_techs_s": "、".join(c["req_techs"]) or "无",
            "stances": (c["stances"][:140] + "…") if len(c["stances"]) > 140 else (c["stances"] or "无特殊法律立场"),
        })
    write_js(os.path.join(LEDGERS_JS_DIR, "character_ideologies.js"), 'window.__VIC3_LEDGER_REGISTER__("character_ideologies",', ci_rows, ");\n")

    pt_rows = [{**p, "paid_lbl": "私营发薪" if p["paid_private_wage"] else "纯分红/无薪"} for p in pop_econ["pop_types"]]
    write_js(os.path.join(LEDGERS_JS_DIR, "pop_types.js"), 'window.__VIC3_LEDGER_REGISTER__("pop_types",', pt_rows, ");\n")

    ig_rows = [{
        "id": g["id"], "zh": g["zh"], "en": g["en"],
        "ideologies_s": "、".join(g["ideologies"]),
        "char_ideos_s": "、".join(g["character_ideologies"]),
        "traits_s": "、".join(g["traits"]),
    } for g in ideo_igs["interest_groups"]]
    write_js(os.path.join(LEDGERS_JS_DIR, "interest_groups.js"), 'window.__VIC3_LEDGER_REGISTER__("interest_groups",', ig_rows, ");\n")

    for k, rows in ledgers.items():
        write_js(os.path.join(LEDGERS_JS_DIR, f"{k}.js"), f'window.__VIC3_LEDGER_REGISTER__("{k}",', rows, ");\n")

    write_js(os.path.join(ASSETS_DIR, "pop-economy-data.js"), "window.__VIC3_POP_ECONOMY__=", pop_econ)
    write_js(os.path.join(ASSETS_DIR, "glossary-data.js"), "window.__VIC3_GLOSSARY__=", glossary)
    write_js(os.path.join(ASSETS_DIR, "graph-data.js"), "window.__VIC3_GRAPH__=", GRAPH_BUNDLE)
    write_js(os.path.join(ASSETS_DIR, "events-jes-data.js"), "window.__VIC3_EVENTS_JES__=", events_jes)
    write_js(os.path.join(ASSETS_DIR, "econ-model-data.js"), "window.__VIC3_ECON_MODEL__=", econ_model)
    write_js(os.path.join(ASSETS_DIR, "metrics-data.js"), "window.__VIC3_METRICS__=", metrics_data)
    write_js(os.path.join(ASSETS_DIR, "achievements-data.js"), "window.__VIC3_ACHIEVEMENTS__=", ach_data)

    # Build Rich Global Ctrl+K Search Index with exact-row deep links & Chinese aliases
    search = [
        {"title": "★ 核心数值与修正来源反查器 (14 核心 + 763 全词条)", "sub": "一键反查贸易优势、MAPI、吞吐量、再投资、公司槽位、征税能力、合法性等全部法律/科技/原则/法令来源", "kind": "专属工具", "href": "metrics.html", "kw": "核心数值 修正 反查 贸易优势 MAPI 吞吐量 再投资 公司槽位 建造效率 征税能力 合法性 政治力量 恶名 自由渴望"},
        {"title": "★ 全成就通关路线图 (47档 / 剩余88项成就)", "sub": "Steam 进度 64/152、47 档(5 处 S/L 省至 42 档)随机化排序、13 项建议改条件清单与本地进度打卡", "kind": "专属工具", "href": "achievements.html", "kw": "成就 全成就 路线图 47档 88个 S/L 修改条件 Steam 福特之城 黄金神威 印第安领地 克拉科夫"},
        {"title": "★ 1.15.3 建筑闭环产出与名贵商品评测 (鲲鹏鸭列昂惕夫模型)", "sub": "大经济理论、研讨会讨论精华、61 建筑闭环人均 + 8大资源(含铜) + 41大类/76种名贵商品双轨梯队", "kind": "专属工具", "href": "econ-model.html", "kw": "鲲鹏鸭 菜鸡仓鼠轮 大经济模型 建筑产出 闭环 人均GDP 名贵商品 威望商品 铜矿 电子厂 汽车 武器厂 烟草 牛消费"},
        {"title": "理论与研讨精华：大经济模型、生产方式五铁律与「牛消费」", "sub": "通解+特解、黄色炸药、丝绸削弱经济、FW电子厂/电话机、大战略游戏玩梗澄清与 1.15.3 四大巨变", "kind": "经济模型专题", "href": "econ-model.html#theory", "kw": "大经济模型 通解 特解 黄色炸药 丝绸削弱 电话机 电子厂 大战略游戏 牛消费 住友 金属矿业财团 电动卷烟机 离心分晶机 鲲鹏鸭 菜鸡仓鼠轮"},
        {"title": "双周期选型：前期百建回报、烧油 vs 省油电发、6-7槽终极公司骨架", "sub": "13消费组牛消费Δ矩阵 + 1836–1875建造力回报TOP7 + 柴油切电发灵敏度 + 1.15.3 生产方式铁律", "kind": "经济模型专题", "href": "econ-model.html#needs", "kw": "公司槽 选公司 烧油 省油 柴油发动机 电力发动机 建造力回报 商船 外贸流 住友 金属矿业财团 严禁事项"},
        {"title": "★ 国家事件与日志关联查看器 (449日志 / 2,407事件)", "sub": "按 193 个国家检索日志/事件/决议及双向触发链与条件引用", "kind": "专属工具", "href": "events.html", "kw": "事件 日志 决议 国家 关联 明治 鸦片 太平天国 法国 美国 俄国 义和团"},
        {"title": "★ 外交条约意愿模拟器 (1.15.3 全公式)", "sub": "实时演练草案校验、互斥检查、15年资金基数增量、50年断崖、续签与海军威胁", "kind": "专属工具", "href": "treaty-calc.html", "kw": "条约 意愿 接受度 续签 恶名 义务 海军威胁 公平度 杠杆"},
        {"title": "★ Pop / 自耕农收支账本实算器 & 消费包 1–99 矩阵", "sub": "精确对比自耕农与普通雇工家庭账本、受扶养/受抚养收入、需求包替代与 102%/98% 升降", "kind": "专属工具", "href": "pop-economy.html", "kw": "人口 收支 账本 自耕农 受抚养 受扶养 消费包 需求包 税收 wealth_10 wealth_20 sol 工资"},
        {"title": "18 大核心数据速查表", "sub": "36条约、48意识形态、15职业、54商品、122建筑、450PM、148法律、179科技、231公司、76名贵等", "kind": "专属工具", "href": "ledgers.html", "kw": "速查表 建筑 法律 科技 商品 公司 兵种 舰船 名贵商品 集团原则"},
        {"title": "红线墙 · 4合1实算实验室 · 排障台", "sub": "1.15.3 源码红线、调薪/分系意识形态/违约/海战实算器与14大症状排障", "kind": "专属工具", "href": "lab.html", "kw": "红线 实算器 排障 意识形态 1000 运动压力 工资 招不到人 补贴 违约"},
        {"title": "交互概念因果星图 (24节点)", "sub": "食品涨价、采矿扩张、教育改革、战争封锁等系统级因果传导图", "kind": "专属工具", "href": "map.html", "kw": "星图 因果 MAPI 食物 教育 封锁"},
        {"title": "官方游戏概念词典 (621 词条)", "sub": "双语标题索引 + 中文释义，覆盖接纳地位、征税能力、杠杆、粮食安全、同化", "kind": "专属工具", "href": "glossary.html", "kw": "词典 概念 同化 皈依 杠杆 影响优势 受扶养 受抚养 接纳度 接受度"},
    ]
    for m in metrics_data["flagships"]:
        search.append({"title": f"核心数值：{m['zh']}", "sub": f"{m['base']} · {m['total_sources']} 条来源反查", "kind": "核心数值", "href": f"metrics.html#{m['id']}", "kw": f"{m['id']} {m['en']} {m['formula']}"})
    for r in ach_data["runs"]:
        ach_names = "、".join(a["name"] for a in r["achievements"])
        ach_ids = " ".join(a["id"] for a in r["achievements"])
        search.append({"title": f"成就档 {r['order']} · {r['country']}", "sub": f"{r['stars']} · {ach_names[:70]}", "kind": "成就路线", "href": f"achievements.html#run-{r['num']}", "kw": f"成就 {ach_ids} {r['strategy'][:50]}"})
    for ch in ALL_CHAPTERS:
        search.append({"title": f"CH {ch['num']} · {ch['title']}", "sub": ch["subtitle"][:95], "kind": "深度章节", "href": ch["slug"], "kw": ch["en"]})
        for s in ch["sections"]:
            search.append({"title": s["title"], "sub": f"第 {ch['num']} 章 · {s['en']}", "kind": "章节小节", "href": f"{ch['slug']}#{s['id']}", "kw": ch["title"]})
    # Deep-link every Pop Type, Good, Building, Law, Tech, Movement, Treaty Article, Character Ideology, Prestige Good, Principle, JE!
    for p in pop_econ["pop_types"]:
        search.append({"title": f"职业：{p['zh']} ({p['en']})", "sub": f"工资权重 {p['wage_weight']} · 受扶养年薪 £{p['dependent_wage']} · 消费倍率 {p['consumption_mult']}", "kind": "人口职业", "href": f"ledgers.html?row={p['id']}#pop_types", "kw": f"{p['id']} 资格 招不到人 雇佣 自耕农 受抚养"})
    for g in ledgers["goods"]:
        loc_tag = "本地商品" if g["local"] else "可跨州贸易"
        search.append({"title": f"商品：{g['zh']} ({g['en']})", "sub": f"基准价 £{g['cost']} · {g['category_zh']} · {loc_tag}", "kind": "商品", "href": f"ledgers.html?row={g['id']}#goods", "kw": g["id"]})
    for b in ledgers["buildings"]:
        search.append({"title": f"建筑：{b['zh']} ({b['en']})", "sub": f"建造点 {b['construction']} · {b['group']}", "kind": "建筑", "href": f"ledgers.html?row={b['id']}#buildings", "kw": b["id"]})
    for l in ledgers["laws"]:
        search.append({"title": f"法律：{l['zh']} ({l['en']})", "sub": f"{l['group']} · {l['modifier'][:50]}", "kind": "法律", "href": f"ledgers.html?row={l['id']}#laws", "kw": f"{l['id']} {l['institution']}"})
    for t in ledgers["technologies"]:
        search.append({"title": f"科技：{t['zh']} ({t['en']})", "sub": f"时代 {t['era']} · {t['category']} · {t['unlocks'][:55]}", "kind": "科技", "href": f"ledgers.html?row={t['id']}#technologies", "kw": t["id"]})
    for m in ledgers["political_movements"]:
        search.append({"title": f"政治运动：{m['zh']} ({m['en']})", "sub": f"{m['category']} · 关联 {m['char_ideologies'][:45]}", "kind": "政治运动", "href": f"ledgers.html?row={m['id']}#political_movements", "kw": f"{m['id']} 叛乱 革命 活跃度 激进度"})
    for pg in ledgers["prestige_goods"]:
        search.append({"title": f"名贵商品：{pg['zh']} ({pg['en']})", "sub": f"基础：{pg['base_good']} (£{pg['base_price']}) · 公司：{pg['companies'][:40]}", "kind": "名贵商品", "href": f"ledgers.html?row={pg['id']}#prestige_goods", "kw": f"{pg['id']} {pg['base_good_id']} 威望商品 名贵"})
    for pr in ledgers["power_bloc_principles"]:
        search.append({"title": f"集团原则：{pr['zh']} ({pr['en']})", "sub": pr["effects"][:60], "kind": "集团原则", "href": f"ledgers.html?row={pr['id']}#power_bloc_principles", "kw": pr["id"]})
    for a in treaty_articles:
        search.append({"title": f"条约条款：{a['zh']} ({a['en']})", "sub": f"影响力 {a['cost']} · {'可续签' if a['can_be_renegotiated'] else '续签锁死'}", "kind": "条约条款", "href": f"ledgers.html?row={a['id']}#treaty_articles", "kw": a["id"]})
    for c in ideo_igs["character_ideologies"]:
        search.append({"title": f"人物意识形态：{c['zh']} ({c['en']})", "sub": f"基础权重 {c['base_weight']} · 关联 {'/'.join(c['valid_igs']) or '运动触发'}", "kind": "人物意识形态", "href": f"ledgers.html?row={c['id']}#character_ideologies", "kw": c["id"]})
    for w in (1, 5, 10, 11, 15, 20, 25, 30, 40, 50, 99):
        bp = next((x for x in pop_econ["buy_packages"] if x["wealth"] == w), None)
        if bp:
            search.append({"title": f"消费包：Wealth {w} (wealth_{w})", "sub": f"每万消费单位基准 £{bp['total']} · 政治力量基数 {bp['political_strength']}", "kind": "消费包档位", "href": f"pop-economy.html#wealth_{w}", "kw": f"wealth_{w} 财富{w} sol{w} 消费包"})
    for je in events_jes["jes"]:
        search.append({"title": f"日志：{je['zh']}", "sub": f"{je['id']} · {'/'.join(je['countries']) or '通用'}", "kind": "国家日志", "href": f"events.html#je%3A{je['id']}", "kw": f"{je['en']} {je['group']}"})
    for r in GRAPH_BUNDLE["redlines"]:
        search.append({"title": f"红线 {r['val']} · {r['title']}", "sub": r["desc"], "kind": "红线常数", "href": f"lab.html#redlines", "kw": r["key"]})
    # Key glossary entries for instant lookup (同化/皈依/杠杆/粮食安全/征税能力/受扶养/接纳地位等)
    for g in glossary:
        if any(k in g["id"] for k in ("assimilation", "conversion", "acceptance", "leverage", "tax_capacity", "tax_waste", "unrealized", "dependents", "food_security", "starvation", "famine", "investment_pool", "reinvestment", "dividends", "activism", "radicalism", "legitimacy", "obstinance", "turmoil", "fervor", "prestige_good", "obsession", "taboo", "subsistence", "mapi", "market_access")):
            search.append({"title": f"概念：{g['zh']} ({g['en']})", "sub": g["desc"][:70], "kind": "官方概念", "href": f"glossary.html?q={g['id']}", "kw": f"{g['id']} 受抚养 杠杆 接受度 活跃度"})
    write_js(os.path.join(ASSETS_DIR, "search-index.js"), "window.__VIC3_SEARCH__=", search)
    print(f"[assets] Built 18 ledger chunks + econ_model + events_jes + pop_economy + glossary + graph + search({len(search)} items)")


def build_chapters(stats):
    pillar_names = {p["id"]: p["zh"] for p in GRAPH_BUNDLE["pillars"]}
    for i, ch in enumerate(ALL_CHAPTERS):
        pcol = f"var(--p-{ch['pillar']})"
        up_lis = "".join(f'<li><a href="{href}">{escape(lbl)}</a>：{escape(note)}</li>' for lbl, href, note in ch["upstream"])
        down_lis = "".join(f'<li><a href="{href}">{escape(lbl)}</a>：{escape(note)}</li>' for lbl, href, note in ch["downstream"])
        svg_html = CHAPTER_DIAGRAMS[ch["id"]]()

        secs_html, toc_links = [], []
        for s in ch["sections"]:
            toc_links.append(f'<a href="#{s["id"]}">{escape(s["title"])}</a>')
            secs_html.append(f'<section id="{s["id"]}" class="mech-section"><h2>{escape(s["title"])}</h2><span class="sec-en">{escape(s["en"])}</span>{wrap_tables(s["html"])}</section>')
        toc_links.append('<a href="#redlines-strip">本章关键红线</a>')
        has_disc = bool(ch.get("discussion") and ch["discussion"].get("html"))
        if has_disc:
            toc_links.append('<a href="#discussion-box">实战排障专栏</a>')

        redlines_html = "".join(
            f'<div class="redline-item"><div class="redline-val">{escape(v)}</div><h4>{escape(t)}</h4><p>{escape(d)}</p></div>'
            for v, t, d in ch["redlines"]
        )
        disc_html = (
            f'<section id="discussion-box" class="discussion-card"><h2>{escape(ch["discussion"]["title"])}</h2>{ch["discussion"]["html"]}</section>'
            if has_disc
            else ""
        )
        qlinks = "".join(f'<a href="{href}" class="btn-pill">{escape(lbl)}</a>' for lbl, href in ch["quick_links"])
        prev_ch = ALL_CHAPTERS[i - 1] if i > 0 else None
        next_ch = ALL_CHAPTERS[i + 1] if i < len(ALL_CHAPTERS) - 1 else None
        prev_btn = f'<a href="{prev_ch["slug"]}" class="btn-pill">← {prev_ch["num"]} · {escape(prev_ch["title"])}</a>' if prev_ch else '<a href="index.html" class="btn-pill">← 返回总览首页</a>'
        next_btn = f'<a href="{next_ch["slug"]}" class="btn-pill">{next_ch["num"]} · {escape(next_ch["title"])} →</a>' if next_ch else '<a href="events.html" class="btn-pill">进入国家事件/日志查看器 →</a>'

        main_html = f'''
<section class="hero-banner">
  <div class="eyebrow"><span class="pillar-badge" style="background:{pcol}">{escape(pillar_names[ch["pillar"]])}</span> <span>CHAPTER {ch["num"]}</span></div>
  <h1>{escape(ch["title"])}</h1>
  <p class="subtitle">{escape(ch["subtitle"])}</p>
  <div class="hero-meta-row">
    <span class="meta-chip">{escape(ch["en"])}</span>
    <span class="meta-chip">基准：Victoria 3 1.15.3 (Ivan-Chai)</span>
  </div>
</section>
<div class="context-grid">
  <div class="context-box"><h4>↑ 上游输入</h4><ul>{up_lis}</ul></div>
  <div class="context-box"><h4>⚙ 本章核心引擎</h4><p style="margin:0;font-size:13px">{escape(ch["engine"])}</p></div>
  <div class="context-box"><h4>↓ 下游驱动</h4><ul>{down_lis}</ul></div>
</div>
{svg_html}
{"".join(secs_html)}
<section id="redlines-strip"><div class="redline-strip">{redlines_html}</div></section>
{disc_html}
<div class="card" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between">
  <strong style="font-size:13.5px">关联速查与实算工具：</strong>
  <div style="display:flex;flex-wrap:wrap;gap:8px">{qlinks}</div>
</div>
<nav class="ch-pager">{prev_btn}{next_btn}</nav>'''
        out = wrap_page(ch["title"], ch["subtitle"], ch["slug"], "chapter", main_html, stats, right_toc_html="".join(toc_links))
        with open(os.path.join(DOCS_DIR, ch["slug"]), "w", encoding="utf-8") as f:
            f.write(out)


def build_index(stats):
    pillar_labels = {p["id"]: (p["zh"], p["color"]) for p in GRAPH_BUNDLE["pillars"]}
    ch_cards = []
    for ch in ALL_CHAPTERS:
        pzh, pcol = pillar_labels[ch["pillar"]]
        up_s = " · ".join(x[0] for x in ch["upstream"][:2])
        down_s = " · ".join(x[0] for x in ch["downstream"][:2])
        ch_cards.append(f'''<article class="ch-card">
  <div class="ch-card-head"><span class="ch-num">CH {ch["num"]}</span><span class="pillar-badge" style="background:{pcol}">{escape(pzh)}</span></div>
  <h3><a href="{ch["slug"]}">{escape(ch["title"])}</a></h3>
  <p>{escape(ch["subtitle"])}</p>
  <div class="ch-flow"><strong>链路：</strong>{escape(up_s)} → <strong>本章</strong> → {escape(down_s)}</div>
</article>''')

    hot_qs = [
        ("① Pop 账本 & 自耕农 vs 雇工对比", "ch01-pop-ledger.html#subsistence-vs-wage"),
        ("② 人口需求包、替代权重与名贵商品", "ch01-pop-ledger.html#pop-needs-prestige"),
        ("③ 建筑利润去向：储备→分红→再投资", "ch04-buildings-finance.html#profit-flow"),
        ("④ 公司、五大特许权、垄断与名贵商品", "ch11-companies.html"),
        ("⑤ 核心数值反查：贸易优势 / MAPI / 吞吐", "metrics.html#trade_advantage"),
        ("⑥ 政治运动全周期与叛乱/影响阶层", "ch05-politics-laws.html#movements-civilwar"),
        ("⑦ 1.15.3 闭环建筑与名贵商品评级", "econ-model.html"),
        ("⑧ 193 国事件/日志/决议关联查看器", "events.html"),
        ("⑨ 全成就 47 档随机化通关路线图", "achievements.html"),
        ("⚠ 版本甄别：破除 8 大老攻略误区", "ch10-culture-versions.html#version-audit"),
    ]
    hot_pills = "".join(f'<a href="{h}" class="btn-pill">{escape(q)}</a>' for q, h in hot_qs)

    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">VICTORIA 3 · MECHANICS COMPENDIUM · 1.15.3 (IVAN-CHAI)</div>
  <h1>维多利亚 3 · 系统图谱与全量数据速查典</h1>
  <p class="subtitle">直采本地 <strong>Victoria 3 1.15.3 (Ivan-Chai)</strong> 游戏源码（<code>00_defines</code>、<code>00_ai</code>、<code>static_treaty_acceptance</code>、36 份条约条款、48 种人物意识形态、99 级消费包、76 种名贵商品与 {stats["jes"]} 日志 / {stats["events"]:,} 事件）编写，融合社区 Leontief 闭环经济建模与版本甄别。系统解答 <strong>Pop 与自耕农账本、需求包与名贵商品、建筑利润去向、政治运动与叛乱、工资雇佣、人物意识形态、外交条约续签与国家事件链</strong>全部硬核痛点。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">基准版本：1.15.3 (Ivan-Chai)</span>
    <span class="meta-chip">18 大精排数据速查表</span>
    <span class="meta-chip">61 建筑闭环模型 + 76 名贵商品评级</span>
    <span class="meta-chip">{stats["jes"]} 日志 + {stats["events"]:,} 事件 + {stats["decisions"]} 决议</span>
    <span class="meta-chip">{stats["glossary"]} 双语词条 + 6 大实算工具</span>
  </div>
</section>

<div class="five-col" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin-bottom:20px">
  <a href="metrics.html" class="card" style="border-top:4px solid #b52b3b;text-decoration:none;color:inherit">
    <h3>★ 核心数值与修正反查器</h3>
    <p>反查贸易优势、MAPI、吞吐量、公司槽位等 14 项核心指标与全游戏 {stats["all_mods"]} 项修正词条的全部法律/科技/集团原则来源。</p>
  </a>
  <a href="econ-model.html" class="card" style="border-top:4px solid #b06c1d;text-decoration:none;color:inherit">
    <h3>★ 1.15.3 建筑闭环 &amp; 名贵商品</h3>
    <p>复现并升级鲲鹏鸭/菜鸡仓鼠轮 Leontief 闭环模型：61 产业建筑从夯到拉排序、8 矿产(含1.15铜)耗用与 41 类名贵商品双轨评级。</p>
  </a>
  <a href="events.html" class="card" style="border-top:4px solid #9b2c3d;text-decoration:none;color:inherit">
    <h3>★ 国家事件/日志关联查看器</h3>
    <p>覆盖 {stats["countries"]} 国、{stats["jes"]} 日志、{stats["events"]:,} 事件与 {stats["decisions"]} 决议。支持全文检索、分页与一键点亮上下游因果链。</p>
  </a>
  <a href="treaty-calc.html" class="card" style="border-top:4px solid var(--p-diplomacy);text-decoration:none;color:inherit">
    <h3>★ 外交条约意愿模拟器</h3>
    <p>还原 1.15.3 底分、公平度、互斥检定、36 条款上限、15 年基准翻倍、50 年断崖、续签恶意扣分与海军威胁。</p>
  </a>
  <a href="pop-economy.html" class="card" style="border-top:4px solid var(--p-population);text-decoration:none;color:inherit">
    <h3>★ Pop &amp; 自耕农账本实算器</h3>
    <p>一键对比自耕农 vs 雇工周账本，实算童工法、税基、商品价 ±75% 与 Wealth 1–99 全量需求替代矩阵。</p>
  </a>
  <a href="ledgers.html" class="card" style="border-top:4px solid var(--p-economy);text-decoration:none;color:inherit">
    <h3>★ 18 大全量精排速查表</h3>
    <p>36 条约、48 意识形态、76 名贵商品、122 建筑、450 PM、148 法律、179 科技、231 公司、69 原则与 1.15 舰船全表。</p>
  </a>
  <a href="achievements.html" class="card" style="border-top:4px solid #1d6b6e;text-decoration:none;color:inherit">
    <h3>★ 全成就通关路线图</h3>
    <p>基于 Steam 进度 64/152 规划剩余 88 项成就：47 档(5 处 S/L 省至 42 档)排序、13 项改条件清单与本地进度勾选。</p>
  </a>
</div>

<div class="card" style="margin-bottom:20px">
  <h3 style="margin:0 0 10px">常见实战卡点 · 症状一秒直达</h3>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>你遇到的实战问题</th><th>核心根因（1.15.3 源码）</th><th>直达精讲 / 实算器</th></tr></thead>
    <tbody>
      <tr><td>新厂利润爆表却卡在 20% 招不到人</td><td>10% 职业比例锁 + 工程师/资本家资格缺口</td><td><a href="ch02-wages-hiring.html#hiring-engine">Ch02 雇佣引擎</a> · <a href="lab.html#calc">调薪检定器</a></td></tr>
      <tr><td>废除童工/开补贴反而把底层 SoL 或国库打崩</td><td>受抚养收入占早期家庭 36%+ / 补贴推高基准工资</td><td><a href="ch01-pop-ledger.html#pop-income-ledger">Ch01 收入账本</a> · <a href="pop-economy.html">Pop 实算器</a></td></tr>
      <tr><td>自耕农看着穷却比低薪工人稳 / 为什么急着拆自给农</td><td>市场消费仅 5% + 自给产出，但拖累庄园再投资 -50%</td><td><a href="ch01-pop-ledger.html#subsistence-vs-wage">自耕农账本对比</a> · <a href="ch04-buildings-finance.html#profit-flow">利润去向</a></td></tr>
      <tr><td>怎么选公司、建什么厂最强、名贵商品哪个最值</td><td>Leontief 闭环建力产出 + 投入品 +20% 吞吐 vs 消费权重 ×1.5</td><td><a href="econ-model.html">1.15.3 闭环评级页</a> · <a href="ledgers.html#prestige_goods">76 名贵商品表</a></td></tr>
      <tr><td>政治运动怎么从苗头滚成革命、如何用来刷 IG 领袖</td><td>34/33/33 支持 + 10% IG 施压(+1000 权重) + 75%/100% 内战</td><td><a href="ch05-politics-laws.html#movements-civilwar">Ch05 政治运动全周期</a> · <a href="ch06-character-ideology.html#movement-pressure">Ch06 刷词条</a></td></tr>
      <tr><td>条约 +20 分仍被拒 / 续签锁死条款 / 99 年断崖</td><td>≥30 才必签 / 10 条不可续签 / ≥50 年起步 -75</td><td><a href="ch07-treaties.html#renegotiation-renewal">Ch07 条约续签</a> · <a href="treaty-calc.html">条约模拟器</a></td></tr>
    </tbody>
  </table></div>
</div>

<section class="diagram-card">
  <figcaption class="diagram-head">
    <span>全局结构图 · 六大支柱机制传导</span>
    <strong>《维多利亚 3 (1.15.3)》核心系统流转总图</strong>
  </figcaption>
  <div class="diagram-scroll">{build_home_svg()}</div>
</section>

<div class="card" style="margin-bottom:22px">
  <h3 style="margin-bottom:10px">八大核心专题 &amp; 版本甄别一秒直达</h3>
  <div style="display:flex;flex-wrap:wrap;gap:8px">{hot_pills}</div>
</div>

<h2 style="font-family:var(--font-serif);margin:0 0 14px">六大支柱 · 十一章深度因果精讲</h2>
<div class="chapter-grid">{"".join(ch_cards)}</div>'''
    with open(os.path.join(DOCS_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("全景总览", "Victoria 3 1.15.3 (Ivan-Chai) 系统图谱、闭环经济模型、核心公式与国家事件日志查看器", "index.html", "home", main_html, stats))


def build_econ_model_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">LEONTIEF CLOSED-LOOP ECONOMIC MODEL &amp; PRESTIGE GOODS · VIC3 1.15.3</div>
  <h1>1.15.3 大经济模型讨论、全产业闭环评级与 41 类名贵商品重评</h1>
  <p class="subtitle">完整还原 B 站 UP 主 <strong>鲲鹏鸭</strong>（<code>BV1JigWzGE5C</code>《大经济模型》、<code>BV1MH9FB2Eqj</code>《全产业建筑从夯到拉》、<code>BV1ZpKazEEHC</code>《公司》、<code>BV1syJZzTEMu</code>《名贵商品》）与 <strong>菜鸡仓鼠轮 / 新书店老板 / Strickland__</strong> 联合录制的 6 期《V3研讨会》核心讨论（资源篇/农业篇/工业篇/名贵上中下），并以本地 <strong>Victoria 3 1.15.3 (Ivan-Chai)</strong> 源码为唯一真值，用列昂惕夫投入产出矩阵完成 <strong>61 建筑链 + 41 类 (76 种) 名贵商品 + 13 消费组「牛消费」</strong> 全量重构。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">10 期视频建模思想与研讨共识全收录</span>
    <span class="meta-chip">1.15.3 四大结构性巨变（含新增铜矿）</span>
    <span class="meta-chip">61 产业建筑三模式闭环榜单</span>
    <span class="meta-chip">41 类（76 种）名贵商品与 13 组牛消费矩阵</span>
  </div>
</section>

<div class="tab-bar">
  <button type="button" class="tab-btn active" data-econ-tab="theory">① 理论、研讨会讨论与 1.15.3 巨变</button>
  <button type="button" class="tab-btn" data-econ-tab="buildings">② 61 产业建筑闭环评级（从夯到拉）</button>
  <button type="button" class="tab-btn" data-econ-tab="prestige">③ 41 类 (76 种) 名贵商品双轨评级</button>
  <button type="button" class="tab-btn" data-econ-tab="needs">④ 牛消费矩阵、双周期与公司选型</button>
</div>

<div id="theory" data-econ-panel="theory">
  <section class="mech-section">
    <h2>一、还原鲲鹏鸭 &amp; 菜鸡仓鼠轮的核心理论与研讨会共识</h2>
    <span class="sec-en">Macro Engineering Economics: General vs Particular Solution &amp; Seminar Takeaways</span>
    <p>两位 UP 主及其研讨团队的经济学体系，本质上是把 Victoria 3 从“看单个工厂表面利润的微观直觉”升级为<strong>「全产业链闭环 + 消费结构博弈 + 全局瓶颈约束」的宏观工程建模</strong>。</p>

    <div class="two-col" style="margin-bottom:14px">
      <div class="card">
        <h3>1.1 「大经济模型」哲学：通解 + 特解（BV1JigWzGE5C）</h3>
        <ul style="font-size:13.5px;line-height:1.7">
          <li><strong>两大理想化边界条件</strong>：① <strong>全产业链完备</strong>（资源约束趋近球长配置，覆盖从矿山/农场到终端工业完整上下游）；② <strong>完全内循环 + 平衡市场</strong>（对外贸易收敛为 <code>0</code>，市场内只有自己，所有商品按基准价 <code>0%</code> 供需出清）。</li>
          <li><strong>方法论意义</strong>：超大型经济体直接服从大经济模型的<strong>通解</strong>；小型、缺油/缺胶或外向贸易型经济体则表示为<strong>「大经济模型通解 + 额外约束条件（特解）」</strong>。</li>
          <li>只有先排除国际贸易套利与价格失真，才能测出每个产业真实的绝对效率，进而反推<strong>对外贸易该出口什么、进口什么，公司槽位该保哪条硬瓶颈</strong>。</li>
        </ul>
      </div>
      <div class="card">
        <h3>1.2 名贵商品双轨机制与「牛消费」理论（名贵上/中/下）</h3>
        <blockquote style="margin:6px 0 10px;padding:8px 12px;border-left:3px solid var(--accent-2);background:rgba(155,44,61,0.05);font-size:13px">
          “基于完全平衡市场下，由于消费结构问题，每个消费组都会有高效和低效的消费品，而名贵可以把低效的消费<strong>‘牛’（劫持/替代）</strong>给高效的部分从而间接改变生产端，生产端生产更高质量商品 = 更高人均 GDP。产业与产业间的差距比本子和大清的差距都大。” —— 鲲鹏鸭
        </blockquote>
        <ul style="font-size:13px;line-height:1.65">
          <li><strong>轨一（投入品名贵）</strong>：给下游消费该商品的建筑提供独立乘区外最高 <strong><code>+20%</code> 吞吐加成</strong>（军工对应战斗力加成）。</li>
          <li><strong>轨二（消费品名贵）</strong>：不改变消费组总预算，但提高本商品替代权重并令文化痴迷触发率变 <strong><code>×5 (500%)</code></strong>：
            <br>• <strong>正向牛消费（好名贵）</strong>：自身闭环人均远高于同组竞品（加工食品、轻武器、汽车、瓷器、玻璃、烟草）；
            <br>• <strong>负向牛消费（“从我家里出去”）</strong>：自身低效或狂吃铜/胶/铅（电话、无线电、丝绸、艺术品、香蕉、棉花织物、普通家具、肉）——开了反而拉低全国人均 GDP 上限！
          </li>
        </ul>
      </div>
    </div>

    <div class="callout warn" style="margin-bottom:14px">
      <strong>特别澄清（《从夯到拉详解名贵商品（上）》BV1nHbk6FENp 玩梗说明）：</strong><br>
      视频中排在“唯一真神”位置的图标是 P 社彩蛋名贵艺术品 <strong><code>大战略游戏</code> (<code>prestige_good_grand_strategy_games</code>)</strong>，属于四位 UP 主开场整活致敬，<strong>并非真正的第一名贵</strong>（艺术品在休闲组 <code>Δ = -35.2</code>，实战属于拉完了 T4）；他们公认且经 1.15.3 实测验证的真正 T0「夯」档是 <strong>发动机、工具、玻璃、钢、炸药</strong> 五大工业巨头！
    </div>

    <h3>1.3 《生产方式详解（资源/农业/工业）》三期研讨会五条铁律</h3>
    <div class="table-wrap"><table class="data-table">
      <thead><tr><th style="width:18%">研讨专题</th><th>核心观点与社区实测结论（已结合 1.15.3 核验）</th></tr></thead>
      <tbody>
        <tr>
          <td><strong>① 闭环人均铁律</strong></td>
          <td><strong>绝不能只看单建筑利润或面板直接人均！</strong>若下游工厂绑着大量低效农业/橡胶人力，拉通产业链后人均 GDP 会被拖垮；反之若上游全是高产矿山，闭环人均反而极高。</td>
        </tr>
        <tr>
          <td><strong>② 八大稀缺资源瓶</strong></td>
          <td>在闭环人均旁必须并列看<strong>硫、煤、铁、铅、木、胶、油 + 1.15.3 新增「铜」</strong>每万闭环人口占用级数。<strong>关键洞见</strong>：橡胶园本身闭环仅 <code>31.8</code>，但橡胶/油/铅/铜是后期硬天花板——给它们开公司堆吞吐，本质不是赚采矿钱，而是<strong>解封下游汽车/工具/骨瓷的产能上限</strong>！</td>
        </tr>
        <tr>
          <td><strong>③ 资源篇精华</strong><br><span style="font-size:11px;color:var(--ink-muted)">BV1KMMW6eEc4</span></td>
          <td>• <strong>黄色炸药无死亡率</strong>（相比硝化甘油高死亡率，黄炸是质变必开，无脑拉满矿山产出）；<br>• <strong>渔业码头</strong>开满蒸汽拖网+冷藏/速冻极强（不占耕地、造价低、闭环 <code>56.8</code> 完爆农田牧场）；<br>• <strong>油井</strong>内燃机井架优先拉满（闭环 <code>105.3</code> 全游第一）；<strong>伐木营地</strong>电锯+链锯高效且前期造价神，软硬木按净需求配比避免砸盘。</td>
        </tr>
        <tr>
          <td><strong>④ 农业篇精华</strong><br><span style="font-size:11px;color:var(--ink-muted)">BV19RNL6EEKj</span></td>
          <td>• <strong>「丝绸削弱了我们的经济」</strong>：天然丝绸满配闭环仅 <code>43.3</code>，远低于合成尼龙（<code>61.6</code>），更致命的是在消费组抢瓷器/高档家具消费；<br>• <strong>主粮与种植园分化</strong>：旱地农场有压燃拖拉机把人力压到 <code>2,500</code>（黑麦烈酒 <code>47.6</code>），而<strong>水稻农场 <code>10,000</code> 坑位且无拖拉机</strong>，人均仅 <code>28.4</code> 垫底；棉花 <code>6,000</code> 人只产廉价织物（<code>30.4</code>），典型吸人黑洞；<strong>烟草 (69.5) 与鸦片 (60.5)</strong> 是农业唯二高产之光。</td>
        </tr>
        <tr>
          <td><strong>⑤ 工业篇精华</strong><br><span style="font-size:11px;color:var(--ink-muted)">BV1j4Nx6EEjR</span></td>
          <td>• <strong>「FW 电子厂」与电话机死刑判决</strong>：在通讯消费组中，<strong>1 单位电话 (£70) 等价替代 2.33 单位运力 (£30×2.33)</strong>，铁路运力闭环人均高达 <code>75.0</code>，而电话机仅 <code>46.0</code> 还狂吃 <code>0.54</code> 橡胶 + 1.15 新增 <code>0.17</code> 铜！<strong>结论：电话机能不造就不造，只供行政/军需底线！</strong><br>• <strong>艺术学院 (36.8) 与城镇中心 (21.7)</strong> 是高富人群 GDP 的头号漏水口；家具/纺织/玻璃的奢侈品线与食品厂真空包装是中后期必切转化器。</td>
        </tr>
      </tbody>
    </table></div>
  </section>

  <section class="mech-section">
    <h2>二、四维统一数学模型与 1.15.3 四大结构性巨变</h2>
    <span class="sec-en">4D Leontief Math &amp; 4 Major Structural Changes in Victoria 3 1.15.3 (vs 1.9–1.13)</span>
    <div class="formula-box">
      ① 列昂惕夫闭环求解：<code>x = M<sup>-1</sup> u<sub>k</sub></code> ｜ 闭环总人力 <code>L<sub>chain</sub> = L<sub>k</sub> + Σ x<sub>j</sub> L<sub>j</sub></code> ｜ 闭环人均年产值 <code>GDP<sub>cl</sub> = 52 × (p<sup>T</sup> y<sub>k</sub>) / L<sub>chain</sub></code><br>
      ② 前中期建力回报：<code>ROI<sub>100C</sub> = 52 × (p<sup>T</sup> y<sub>k</sub> - p<sup>T</sup> u<sub>k</sub>) / (C<sub>k</sub> / 100)</code><br>
      ③ 名贵工业吞吐杠杆：<code>Δτ<sub>down</sub> = (p<sub>g</sub> u<sub>down,g</sub> / Σ p<sub>i</sub> u<sub>down,i</sub>) × 20%</code>（<code>PRESTIGE_GOODS_INPUT_THROUGHPUT_BONUS = 0.2</code>）<br>
      ④ 名贵消费牛消费净值：<code>Δ<sub>hijack</sub>(g, N) = GDP<sub>cl</sub>(g) - 组内其余竞品按权重加权平均 GDP<sub>cl</sub></code>
    </div>

    <div class="table-wrap"><table class="data-table">
      <thead><tr><th style="width:20%">1.15.3 结构性巨变</th><th>相对 1.9 / 1.13 视频时期的精确源码变化与战略后果</th></tr></thead>
      <tbody>
        <tr>
          <td><strong>巨变 ①：第 8 大资源「铜」全面渗入，且无名贵铜！</strong></td>
          <td>新增 <strong>铜矿 (<code>building_copper_mine</code>，造价 400，满配 90 铜，闭环 <code>72.72</code>)</strong>。发电厂(4–5铜)、电力发动机(10铜)、电话(15铜)、弹药(5–10铜)、全部工业流水线/自动织机/自动面包房(1–2铜)、电焊建造部门(5铜)全部强制耗铜！<strong>致命战略爆点：1.15.3 全游戏没有任何一种「名贵铜」！</strong>因此同时覆盖铜矿的公司——如 <strong><code>金属矿业财团</code>（铁+铅+铜三矿合一）</strong>、<strong><code>住友</code>（铜+钢+化肥+精炼钢）</strong>、<code>布罗肯希尔矿业</code>——身价暴涨！</td>
        </tr>
        <tr>
          <td><strong>巨变 ②：电子厂由吃铅改为「铜+胶+50电」三重黑洞</strong></td>
          <td>电话改为 <code>20铁+20胶+15铜+15工具 → 60电话</code>，无线电追加 <code>50电+500人</code>；闭环人均仍仅 <code>45.98</code>（纯电话）与 <code>51.71</code>（无线电），<strong>依然稳坐全游戏第一工业毒瘤！</strong></td>
        </tr>
        <tr>
          <td><strong>巨变 ③：种植园 PM 重做，烟草登神、糖料翻身</strong></td>
          <td><strong>烟草种植园</strong>满配（自动灌溉+电动卷烟机+工厂收音机+铁路）仅 4,000 人产 70 烟草，闭环人均飙至 <strong><code>69.50</code></strong>（百建年净值 <code>£55,380</code>），一举超越炼钢厂与高档家具；<strong>糖料种植园</strong>新增离心分晶机 (-2000人, +30糖) 升至 <code>46.89</code>（百建 <code>£46,020</code>）摘掉垃圾帽；<strong>咖啡</strong>升至 <code>47.29</code>。</td>
        </tr>
        <tr>
          <td><strong>巨变 ④：消费名贵权重降至 ×1.5 &amp; 76 种名贵扩编</strong></td>
          <td><code>DEFAULT_PRESTIGE_GOODS_DEMAND_INCREASE = 0.5</code>：消费名贵替代权重加成从 1.9.2 的 <code>+100% (×2)</code> 调为 <strong><code>+50% (×1.5)</code></strong>（痴迷仍为 <code>×5</code>），<strong>投入品名贵的统治力进一步压倒纯消费名贵</strong>！同时军用造船厂移除（阿姆斯特朗船脱离民用链），名贵扩充至 41 大类 / 76 种，新增 <strong>西科斯基飞机、万字酱油、合作社黄油、和纸、俄罗斯铁、萨摩瓷器</strong>。</td>
        </tr>
      </tbody>
    </table></div>

    <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:14px">
      <button type="button" class="btn-pill primary" data-econ-jump="buildings">查看 Tab ②：61 产业建筑完整闭环榜单 →</button>
      <button type="button" class="btn-pill" data-econ-jump="prestige">查看 Tab ③：41 类 (76 种) 名贵商品评级 →</button>
      <button type="button" class="btn-pill" data-econ-jump="needs">查看 Tab ④：13 组牛消费矩阵 &amp; 烧油/选公司策略 →</button>
    </div>
  </section>
</div>

<div id="buildings" data-econ-panel="buildings" hidden>
  <div class="filter-bar">
    <select id="em-mode" class="select-ctrl">
      <option value="late_kpy" selected>模式：后期满电满化（工农电铁 2.45× / 资源 2.15×）</option>
      <option value="oilfree">模式：后期无油替代（电力发动机+燃煤电厂+电力机车）</option>
      <option value="base_1x">模式：纯基准 1.0× 零加成对照</option>
    </select>
    <select id="em-tier" class="select-ctrl">
      <option value="all">全部评级 (61 建筑链)</option>
      <option value="夯 (T0)">T0 · 夯（版本答案）</option>
      <option value="顶级 (T1)">T1 · 顶级（核心支柱）</option>
      <option value="人上人 (T2)">T2 · 人上人（强力优选）</option>
      <option value="NPC (T3)">T3 · NPC（中规中矩）</option>
      <option value="拉完了 (T4)">T4 · 拉完了（严控/尽量进口）</option>
      <option value="资源建筑">资源建筑（上游母体）</option>
    </select>
    <input id="em-search" class="input-ctrl" type="search" placeholder="搜索建筑、商品、PM 或资源关键词（如 钢、油、铜、汽车、工具、丝绸、电子）…">
    <span id="em-b-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
  </div>
  <div class="table-wrap"><table class="data-table">
    <thead>
      <tr>
        <th class="sortable" data-em-sort="rank">#</th>
        <th class="sortable" data-em-sort="label">建筑 / PM 路线</th>
        <th class="sortable" data-em-sort="tier">评级</th>
        <th class="sortable" data-em-sort="cl_val">闭环人均GDP(£/人·年)</th>
        <th class="sortable" data-em-sort="direct_gdp">直接人均GDP</th>
        <th class="sortable" data-em-sort="roi_100c">百建年净值(£/100CP)</th>
        <th class="sortable" data-em-sort="cost_c">单级建点</th>
        <th class="sortable" data-em-sort="wf">单级雇员</th>
        <th>每万人关键矿产耗用（油/铁/煤/铅/硫/胶/木/1.15铜）</th>
      </tr>
    </thead>
    <tbody id="em-b-tbody"></tbody>
  </table></div>
  <p style="font-size:12px;color:var(--ink-muted);margin-top:6px">提示：点击表头按任意指标排序；<strong>点击任意一行可展开三套模式对比、8 大矿产完整耗用（含无油替代铜/油变化）与建筑速查链接</strong>。</p>
</div>

<div id="prestige" data-econ-panel="prestige" hidden>
  <div class="filter-bar">
    <select id="em-p-tier" class="select-ctrl">
      <option value="all">全部评级 (41 类 / 76 变体)</option>
      <option value="夯 (T0)">T0 · 夯（必争五大神格）</option>
      <option value="顶级 (T1)">T1 · 顶级（强力核心）</option>
      <option value="人上人 (T2)">T2 · 人上人（功能/局部王牌）</option>
      <option value="NPC (T3)">T3 · NPC（白板/顺带产出）</option>
      <option value="拉完了 (T4)">T4 · 拉完了（负面倒牛，“从我家里出去”）</option>
    </select>
    <select id="em-p-track" class="select-ctrl">
      <option value="all">全部价值轨道</option>
      <option value="industrial">工业投入链 (+20% 吞吐核心)</option>
      <option value="consumer">消费替代链 (Δ 净拉升/倒牛)</option>
      <option value="both">工业 + 消费双轨兼备</option>
    </select>
    <input id="em-p-search" class="input-ctrl" type="search" placeholder="搜索名贵商品类别、公司名或变体（如 引擎、工具、钢、住友、波希米亚、西科斯基、电话）…">
    <span id="em-p-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
  </div>
  <div class="table-wrap"><table class="data-table">
    <thead>
      <tr>
        <th class="sortable" data-ep-sort="tier">评级</th>
        <th class="sortable" data-ep-sort="zh">基础商品类别</th>
        <th class="sortable" data-ep-sort="cl_gdp">闭环人均GDP</th>
        <th class="sortable" data-ep-sort="down_count">下游工业覆盖</th>
        <th>消费替代 Δ / 主要工业增益</th>
        <th class="sortable" data-ep-sort="vcount">1.15变体</th>
        <th>1.15.3 深度实评（点击展开全部变体、公司与版本演变）</th>
      </tr>
    </thead>
    <tbody id="em-p-tbody"></tbody>
  </table></div>
</div>

<div id="needs" data-econ-panel="needs" hidden>
  <section class="mech-section">
    <h2>13 类可替代人口需求包「牛消费」实证矩阵（1.15.3 实测）</h2>
    <span class="sec-en">Pop Need Substitution Groups &amp; Closed-Loop GDP Delta (Positive vs Negative Hijack)</span>
    <div class="table-wrap"><table class="data-table">
      <thead><tr><th>需求组</th><th>最强正牛商品 (Δ)</th><th>最毒负牛商品 (严禁开名贵!)</th><th>组内竞争商品明细（闭环人均 / 权重 / 上限 / Δ）</th></tr></thead>
      <tbody id="em-n-tbody"></tbody>
    </table></div>
  </section>

  <section class="mech-section">
    <h2>双周期核心策略、烧油 vs 省油灵敏度 &amp; 1.15.3 终极公司骨架</h2>
    <span class="sec-en">Early Construction ROI vs Late Oil/Copper Sensitivity &amp; 6–7 Slot Company Blueprint</span>
    <div class="two-col" style="margin-bottom:16px">
      <div class="card">
        <h3>① 前期（1836–1875，缺建造力）看「百建年净值」</h3>
        <ul style="font-size:13.5px;line-height:1.7">
          <li><strong>二级科技 1.0× 百建造力回报 TOP 7</strong>：<strong>烟草种植园 (<code>35,360</code>)</strong>、<strong>鸦片种植园 (<code>26,000</code>)</strong>、<strong>伐木营地·锯木厂 (<code>26,000</code>)</strong>、棉花种植园 (<code>23,400</code>)、糖料种植园 (<code>19,500</code>)、造船厂·蒸汽船 (<code>18,633</code>)、渔业码头 (<code>18,200</code>)。</li>
          <li><strong>轻重工业建力性价比</strong>：硫矿 (<code>16,900</code>)、武器厂 (<code>16,467</code>)、玻璃厂 (<code>16,467</code>)、纺织厂 (<code>15,600</code>)、钢工具 (<code>13,867</code>) 表现极佳；</li>
          <li><strong>前期避坑</strong>：炼钢 (<code>7,800</code>)、动力机械 (<code>5,850</code>)、化肥 (<code>5,200</code>) 造价 <code>800</code> 极贵，前期只建满足建材与产业链平衡的底线，切忌盲目猛堆！</li>
        </ul>
      </div>
      <div class="card">
        <h3>② 后期（1895+）「烧油 vs 省油（电发）」灵敏度实测</h3>
        <ul style="font-size:13.5px;line-height:1.7">
          <li>将动力机械厂从 <strong>柴油发动机</strong> 切为 <strong>电力发动机</strong> 后：
            <br>• <strong>油井占用骤降</strong>：汽车厂耗油 <code>0.36 → 0.26 (-28%)</code>、铁路电力机车 <code>0.18 → 0.06 (-67%)</code>、燃煤电厂 <code>0.21 → 0.09 (-57%)</code>；
            <br>• <strong>真实代价</strong>：全经济闭环人均下降 <strong><code>2.0 ~ 5.0</code> 点</strong>（汽车 <code>86.81 → 82.41</code>），且<strong>铜矿消耗直接翻倍</strong>（汽车铜耗 <code>0.03 → 0.07</code>，电发本身铜耗 <code>0.19</code>）！
          </li>
          <li><strong>路线结论</strong>：<strong>石油富国</strong>（美/俄/大清吃南洋/委内瑞拉）无脑「柴油发动机 + 燃油发电 + 内燃机车」冲极限人均 <code>85–95</code>；<strong>缺油国</strong>走「电力发动机 + 燃煤发电 + 电力机车」，但务必提前抢铜矿与煤矿！</li>
        </ul>
      </div>
    </div>

    <div class="two-col">
      <div class="card">
        <h3>③ 1.15.3 终极公司槽骨架（大经济通解 vs 外贸小国特解）</h3>
        <ul style="font-size:13.5px;line-height:1.7">
          <li><strong>大经济模型（高人口 / 球长 / 极限人均 GDP）6–7 槽骨架</strong>：
            <br>• <strong>必选 4 投入支柱</strong>：<strong>发动机</strong>（给油井/橡胶园各 +13.3%） + <strong>钢</strong>（强推 <strong><code>住友</code></strong> 兼管铜矿！） + <strong>工具</strong>（覆盖 35 建筑） + <strong>玻璃</strong>（波希米亚水晶，投入+家用双神）或 <strong>炸药</strong>（全 6 矿通用）；
            <br>• <strong>必选 2–3 消费/资源核弹</strong>：<strong>加工食品</strong>（万字酱油/合作社黄油，中底层双食品正牛） + <strong>轻武器 / 汽车</strong>（高富休闲/自由流动正牛） + <strong><code>金属矿业财团</code></strong>（铁+铅+铜三矿合一，专门破解 1.15.3 无名贵铜瓶颈！）。
          </li>
          <li><strong>外向型小国 / 贸易流特解</strong>：优先抢 <strong><code>商船</code>（白星班轮，贸易中心唯一投入吃满 +20% 吞吐！）</strong> + 任意高附加值正牛出口名贵（烟草/加工食品/骨瓷/轻武器/汽车），利用 <code>+100</code> 国际贸易优势把棉花/水稻/橡胶/丝绸外包给 AI，本国人口 100% 塞进闭环人均 <code>75–97</code> 顶级工业！</li>
        </ul>
      </div>
      <div class="card">
        <h3>④ 1.15.3 生产方式铁律速记与严禁事项</h3>
        <ul style="font-size:13.5px;line-height:1.7">
          <li><strong>全矿山（含铜矿）</strong>：无脑<strong>黄色炸药</strong>（零死亡率）+ 铁路；油富开柴油泵，油荒留冷凝泵。</li>
          <li><strong>轻工与食品</strong>：家具/纺织/玻璃中后期必切高档/骨瓷产线；食品厂必开真空包装+自动化面包房，把低效谷物/肉/水果转化为高产加工食品。</li>
          <li><strong>名贵常数锚点</strong>：工业投入最高 <code>+20% 吞吐</code>；消费替代权重 <code>×1.5 (+50%)</code>；痴迷生成 <code>×5.0</code>；SoL 最高 <code>+0.2</code>；出口贸易优势 <code>+100</code>（商船名贵整体 <code>×1.25</code>）。</li>
          <li><strong>☠ 严禁事项</strong>：切勿大建<strong>电子厂（电话/无线电）</strong>、<strong>艺术学院</strong>、<strong>丝绸/棉花/香蕉种植园</strong>，也<strong>绝不要为它们开启名贵商品</strong>！</li>
          <li><strong>配套阅读</strong>：<a href="ch04-buildings-finance.html#profit-flow">Ch04 建筑利润全链路</a> · <a href="ch01-pop-ledger.html#pop-needs-prestige">Ch01 需求包与名贵商品</a> · <a href="ledgers.html#prestige_goods">76 名贵商品速查表</a></li>
        </ul>
      </div>
    </div>
  </section>
</div>'''
    with open(os.path.join(DOCS_DIR, "econ-model.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("1.15.3大经济模型与名贵评测", "Victoria 3 1.15.3 鲲鹏鸭/研讨会大经济理论、61 建筑闭环从夯到拉与 41 类名贵商品深度重评", "econ-model.html", "econ-model", main_html, stats, scripts=("assets/econ-model-data.js",)))


def build_ledgers_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">DATA COMPENDIUM · 18 STRUCTURED LEDGERS · VIC3 1.15.3</div>
  <h1>18 大核心实战数据速查表（直采 1.15.3 源码）</h1>
  <p class="subtitle">完整收录 <strong>36 外交条约条款（含完整意愿分脚本）、48 人物意识形态（含权重与顺逆法律）、15 人口职业参数、76 名贵商品、54 商品、122 建筑、450 生产方式 PM（含州/国修正与污染）、231 公司、148 法律（含机构修正）、179 科技（含完整反查解锁）、8 利益集团、41 政治运动、18 法令、69 集团原则、57 外交行动、41 陆军与 1.15 舰船完整参数、243 州特质、127 人物特质</strong>。点击表头排序，<strong>点击任意行即可展开完整底层明细</strong>。</p>
</section>
<div id="ledger-tabs" class="tab-groups"></div>
<div class="filter-bar">
  <input id="ledger-search" class="input-ctrl" type="search" placeholder="输入中文名、英文名、ID、科技、修正或脚本关键词过滤…">
  <select id="ledger-subfilter" class="select-ctrl"></select>
  <span id="ledger-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
</div>
<div class="table-wrap"><table class="data-table"><thead id="ledger-thead"></thead><tbody id="ledger-tbody"></tbody></table></div>
<div id="ledger-pager" class="pager-bar" hidden></div>'''
    with open(os.path.join(DOCS_DIR, "ledgers.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("18大核心速查表", "Victoria 3 1.15.3 全量条约、意识形态、名贵商品、建筑、PM、法律、科技、公司、舰船速查表", "ledgers.html", "ledgers", main_html, stats))


def build_events_page(stats):
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">INTERACTIVE EVENT &amp; JOURNAL ENTRY GRAPH · VIC3 1.15.3</div>
  <h1>国家事件、日志条目与决议双向关联查看器</h1>
  <p class="subtitle">直采本地 Victoria 3 1.15.3 全部 <strong>{stats["jes"]} 条日志条目 (Journal Entries)</strong>、<strong>{stats["events"]:,} 个事件 (Events)</strong> 与 <strong>{stats["decisions"]} 项国家决议 (Decisions)</strong>，自动解析跨文件 <code>trigger_event</code>、新增日志 (<code>add_journal_entry</code>) 与条件引用/进度修改 (<code>has_journal_entry</code>)、脉冲事件、结局分支与 <code>on_actions</code> 反向索引，覆盖 <strong>{stats["countries"]} 个国家标签</strong>。</p>
</section>

<div id="ev-country-chips" class="country-chips"></div>

<div class="filter-bar">
  <select id="ev-country" class="select-ctrl" style="max-width:300px"></select>
  <select id="ev-kind" class="select-ctrl">
    <option value="all">全部类型 (日志+事件+决议)</option>
    <option value="je">仅日志条目 (JE · {stats["jes"]})</option>
    <option value="event">仅事件 (Event · {stats["events"]:,})</option>
    <option value="decision">仅国家决议 (Decision · {stats["decisions"]})</option>
  </select>
  <select id="ev-scope" class="select-ctrl">
    <option value="basic">搜索范围：标题 / ID / 简介</option>
    <option value="full">搜索范围：含条件/选项/效果全文</option>
  </select>
  <input id="ev-search" class="input-ctrl" type="search" placeholder="搜索中文名、英文名、ID、日志组（如 明治、鸦片、太平、坦志麦特、两个西班牙、acw）…">
  <label style="font-size:12.5px;display:inline-flex;align-items:center;gap:5px;white-space:nowrap"><input id="ev-linked-only" type="checkbox"> 仅看有关联链</label>
</div>

<div class="ev-viewer-layout">
  <div class="ev-list-pane">
    <div class="ev-list-head">
      <span id="ev-count">加载中…</span>
      <span>日志优先 · 按关联数排序</span>
    </div>
    <div id="ev-list" class="ev-list-scroll"></div>
    <div id="ev-pager" class="pager-bar" style="padding:8px 10px;border-top:1px solid var(--border)" hidden></div>
  </div>
  <div id="ev-inspector" class="ev-inspector">
    <p style="color:var(--ink-muted)">请在左侧点击任意日志条目、事件或决议查看详情与双向关联图。</p>
  </div>
</div>'''
    with open(os.path.join(DOCS_DIR, "events.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("国家事件与日志查看器", "Victoria 3 1.15.3 全量 449 日志与 2,407 事件双向关联查看器", "events.html", "events", main_html, stats, scripts=("assets/events-jes-data.js",)))


def build_pop_economy_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">POP &amp; SUBSISTENCE LEDGER · BUY PACKAGES 1–99 · VIC3 1.15.3</div>
  <h1>Pop 与自耕农收支账本实算器 · 99 级消费包与商品替代矩阵</h1>
  <p class="subtitle">透明化游戏内普通雇工与<strong>自耕农 (Peasants)</strong> Pop 账本的每一分钱：支持锁定劳动力或总人口、童工法三档预设 (<code>+30% / +15% / 0%</code>)、<code>-75%~+75%</code> 本地价、人头/土地税与 Wealth 1–99 全量消费包实算，并内置<strong>自耕农 vs 工厂劳工同条件对比</strong>。</p>
</section>

<div class="calc-card" style="margin-bottom:22px">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px">
    <h3 style="margin:0">★ Pop 收支账本逐项实算器（直读 15 职业源码参数）</h3>
    <div style="display:flex;gap:6px;flex-wrap:wrap" id="pl-presets">
      <button type="button" class="btn-pill" data-pl-preset="laborer">预设：标准劳工</button>
      <button type="button" class="btn-pill" data-pl-preset="peasant_free">预设：自耕农(非农奴)</button>
      <button type="button" class="btn-pill" data-pl-preset="peasant_serf">预设：农奴自耕农</button>
      <button type="button" class="btn-pill" data-pl-preset="capitalist">预设：金融区资本家</button>
      <button type="button" class="btn-pill" data-pl-preset="officer">预设：军官</button>
    </div>
  </div>
  <div class="two-col" style="margin-bottom:0">
    <div>
      <div class="calc-row"><label><span>选择职业 (自动加载 wage_weight / dependent_wage / consumption_mult)</span></label><select id="pl-prof" class="select-ctrl" style="width:100%"></select></div>
      <div class="calc-row"><label><span>人数锁定模式</span></label>
        <select id="pl-lockmode" class="select-ctrl" style="width:100%">
          <option value="workforce" selected>锁定劳动力 W（调劳动力占比时总人口随动）</option>
          <option value="total">锁定总人口 P（演示妇女权利：同样 40,000 人比例变化）</option>
        </select>
      </div>
      <div class="calc-row"><label><span id="pl-w-lbl">劳动力人数 (Workforce)</span><span id="pl-w-v">1,000</span></label><input id="pl-w" type="range" min="100" max="40000" step="100" value="1000"></div>
      <div class="calc-row"><label><span>劳动力占比 (默认25% / 妇女工作35% / 妇女选举40% / 奴隶50%)</span><span id="pl-wratio-v">25%</span></label><input id="pl-wratio" type="range" min="15" max="55" step="1" value="25"></div>
      <div class="calc-row"><label><span>所在建筑基础工资率 (£ / 万人·周，回退£500；自耕农常低至£200–£350)</span><span id="pl-wage-v">£500</span></label><input id="pl-wage" type="range" min="50" max="3000" step="25" value="500"></div>
    </div>
    <div>
      <div class="calc-row">
        <label><span>受抚养人口收入修正（童工 +30% / 限制童工 +15% / 强制初等教育 0%）</span><span id="pl-depmod-v">+0%</span></label>
        <input id="pl-depmod" type="range" min="-50" max="60" step="5" value="0">
      </div>
      <div class="calc-row"><label><span>每周分红 / 福利等其他收入 (£/周)</span><span id="pl-div-v">£0</span></label><input id="pl-div" type="range" min="0" max="2000" step="10" value="0"></div>
      <div class="calc-row"><label><span>本地综合商品物价偏差 (-75% ~ +75%)</span><span id="pl-price-v">+0%</span></label><input id="pl-price" type="range" min="-75" max="75" step="5" value="0"></div>
      <div class="calc-row"><label><span>所得税率（仅征工资，免征受抚养与自给产出） / 每万人人头或土地税 (£/周)</span><span id="pl-tax-v">15%</span></label>
        <div style="display:flex;gap:8px;align-items:center">
          <input id="pl-tax" type="range" min="0" max="50" step="5" value="15" style="flex:1">
          <input id="pl-headtax" type="number" class="input-ctrl" value="0" min="0" max="500" step="5" style="width:92px" title="人头税或土地税 (£/万人·周)">
        </div>
      </div>
      <div class="calc-row"><label><span>当前财富等级 (Wealth 1–99，也可点击下方矩阵任意行带入)</span><span id="pl-sol-v">Wealth 10</span></label>
        <div style="display:flex;gap:8px;align-items:center">
          <input id="pl-sol" type="range" min="1" max="99" step="1" value="10" style="flex:1">
          <input id="pl-sol-num" type="number" class="input-ctrl" value="10" min="1" max="99" style="width:76px">
        </div>
      </div>
    </div>
  </div>
  <div id="pl-out" class="calc-result"></div>
</div>

<section class="mech-section">
  <h2>15 类人口需求与商品替代权重表 (00_pop_needs.txt)</h2>
  <span class="sec-en">Pop Needs Goods Substitution Weights, Min/Max Supply Share Caps</span>
  <div class="table-wrap"><table class="data-table"><thead><tr><th>需求类别</th><th>默认保底商品</th><th>可替代商品与供给份额上下限</th></tr></thead><tbody id="pn-tbody"></tbody></table></div>
</section>

<section class="mech-section">
  <h2>Wealth 1–99 全量消费包基准额矩阵 (00_buy_packages.txt)</h2>
  <span class="sec-en">Per 10,000 Consumer Units Base Cost (£) &amp; Political Strength — Click Any Row to Load into Calculator</span>
  <div class="filter-bar"><input id="bp-search" class="input-ctrl" type="search" placeholder="输入精确财富等级（如 10、20、35）或需求名称（如 奢侈/高档、服务、交通/自由流动）筛选…"></div>
  <div class="table-wrap"><table class="data-table"><thead><tr><th>财富等级</th><th>基准包总额(£)</th><th>政治力量基数</th><th>各需求类别基准额明细（点击行带入上方实算器）</th></tr></thead><tbody id="bp-tbody"></tbody></table></div>
</section>'''
    with open(os.path.join(DOCS_DIR, "pop-economy.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("Pop收支账本与消费包", "Victoria 3 1.15.3 Pop与自耕农收支账本实算器与Wealth 1-99全量消费包矩阵", "pop-economy.html", "pop-economy", main_html, stats, scripts=("assets/pop-economy-data.js",)))


def build_treaty_calc_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">DIPLOMATIC TREATY ACCEPTANCE SIMULATOR · VIC3 1.15.3</div>
  <h1>外交条约意愿分模拟器 · 公平度、约束期、续签与海军威胁实算台</h1>
  <p class="subtitle">严格按照 1.15.3 <code>static_treaty_acceptance.txt</code>、<code>00_ai.txt</code>、<code>00_diplomacy_values.txt</code> 与 36 份 <code>treaty_articles/*.txt</code> 构建。实时校验<strong>空草案与互斥条款、新签公平度扣分（续签自动跳过）、各类主张上限 (cap_max)、5→15 年资金基准翻倍、≥50 年断崖、续签恶意惩罚 -(10+2Δ)、锁死条款与 1.15 海军威胁</strong>。</p>
</section>

<div class="treaty-sim-grid">
  <div class="calc-card">
    <h3>① 外交环境、公平度、约束期、续签与海军威胁设定</h3>
    <div class="two-col" style="margin-bottom:8px">
      <div class="calc-row"><label><span>AI 对我方态度</span></label>
        <select id="ts-att" class="select-ctrl" style="width:100%">
          <option value="20">友善 / 和解 / 效忠 (+20)</option>
          <option value="10" selected>合作 / 保护 (+10)</option>
          <option value="0">冷淡 / 无感 (0)</option>
          <option value="-10">谨慎 (-10)</option>
          <option value="-50">敌对 / 霸道 / 好战 / 叛逆 (-50)</option>
        </select>
      </div>
      <div class="calc-row"><label><span>外交关系档位</span></label>
        <select id="ts-rel" class="select-ctrl" style="width:100%">
          <option value="10">亲密 ≥80 (+10)</option>
          <option value="5" selected>友好 50–79 (+5)</option>
          <option value="0">低于 50 (0)</option>
        </select>
      </div>
      <div class="calc-row"><label><span>我方恶名档位</span></label>
        <select id="ts-inf" class="select-ctrl" style="width:100%">
          <option value="0" selected>正常 &lt;25 (0)</option>
          <option value="-10">臭名昭著 25–49 (-10)</option>
          <option value="-25">声名狼藉 50–99 (-25)</option>
          <option value="-50">众矢之的 ≥100 (-50)</option>
        </select>
      </div>
      <div class="calc-row"><label><span>列强位阶差</span></label>
        <select id="ts-rank" class="select-ctrl" style="width:100%">
          <option value="10" selected>我方位阶更高 (+10)</option>
          <option value="0">同等位阶 (0)</option>
          <option value="-10">我方位阶更低 (-10)</option>
        </select>
      </div>
    </div>
    <div class="calc-row"><label><span>陆海军力投射威慑合计 (陆[-10,+20] + 海[-15,+25])</span><span id="ts-mil-v">+10</span></label><input id="ts-mil" type="range" min="-25" max="45" value="10"></div>
    <div class="calc-row"><label><span>意识形态观点 ([-25, +10])</span><span id="ts-ideo-v">+0</span></label><input id="ts-ideo" type="range" min="-25" max="10" value="0"></div>
    <div class="calc-row"><label><span>双向游说团合计 (己方±15 + 对方±15)</span><span id="ts-lobby-v">+0</span></label><input id="ts-lobby" type="range" min="-30" max="30" value="0"></div>
    <div class="calc-row"><label><span>义务筹码 (Obligations)</span></label>
      <select id="ts-oblig" class="select-ctrl" style="width:100%">
        <option value="0" selected>无义务交换 (0)</option>
        <option value="30">我欠 AI 义务 / 兑现 AI 欠我义务 (+30)</option>
        <option value="15">同上，但我方近期曾背信义务 (+15)</option>
        <option value="-40">要求 AI 欠我义务 (-40)</option>
      </select>
    </div>
    <div class="calc-row"><label><span>约束期年限 (Binding Period：15年资金基准翻倍，≥50年全局断崖!)</span><span id="ts-years-v">10 年</span></label><input id="ts-years" type="range" min="5" max="99" value="10"></div>
    <div class="calc-row"><label><span>新签条约不公平度 ai_treaty_fairness（&lt;0 时扣 fairness/2 锁[-50,-1]，续签跳过）</span><span id="ts-fair-v">0 (无扣分)</span></label><input id="ts-fair" type="range" min="-100" max="0" step="2" value="0"></div>
    <div class="calc-row"><label><input id="ts-equal" type="checkbox"> 构成双方均获益的等值互换 (+30，需草案非空)</label></div>
    <hr style="border:none;border-top:1px solid var(--border);margin:12px 0">
    <div class="calc-row"><label><input id="ts-reneg" type="checkbox"> <strong>续签/重谈模式 (Renegotiation)</strong> — 跳过公平度、锁死 10 条不可改条款、检查恶意改约</label></div>
    <div class="calc-row"><label><span>恶意改约差值 (bad_faith_factor，仅续签改差时生效)</span><span id="ts-badfaith-v">0</span></label><input id="ts-badfaith" type="range" min="0" max="40" value="0"></div>
    <hr style="border:none;border-top:1px solid var(--border);margin:12px 0">
    <div class="calc-row"><label><input id="ts-naval" type="checkbox"> <strong>启用 1.15 海军威胁 (Threaten Naval Hostilities)</strong></label></div>
    <div class="calc-row"><label><span>对方海军脆弱度 (贸易+沿海GDP+海威)</span><span id="ts-nvuln-v">60%</span></label><input id="ts-nvuln" type="range" min="0" max="100" value="60"></div>
    <div class="calc-row"><label><input id="ts-nhist" type="checkbox" checked> 我方已有炮舰威慑历史战绩（无历史默认 1.0×，有历史按破坏分/65 缩至 0.1–1.5×）</label></div>
    <div class="calc-row"><label><span>我方历史炮舰平均破坏分 (65=1.0×，满97.5=1.5×，0=0.1×)</span><span id="ts-ndmg-v">65</span></label><input id="ts-ndmg" type="range" min="0" max="100" value="65"></div>
  </div>

  <div>
    <div class="calc-card" style="margin-bottom:16px">
      <h3>② 条约意愿总分与接受概率</h3>
      <div id="ts-alerts" style="margin-bottom:8px"></div>
      <div id="ts-score-box" class="score-meter"></div>
      <div style="display:flex;gap:8px;margin-bottom:10px">
        <select id="ts-add-article" class="select-ctrl" style="flex:1"></select>
        <button type="button" id="ts-add-btn" class="btn-pill primary">+ 添加条款</button>
      </div>
      <div id="ts-basket"></div>
    </div>
    <div class="calc-card">
      <h3>③ 逐项得分明细（1.15.3 源码逻辑）</h3>
      <div class="table-wrap"><table class="data-table"><thead><tr><th>计分项</th><th>意愿分</th></tr></thead><tbody id="ts-breakdown"></tbody></table></div>
      <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap">
        <a href="ledgers.html#treaty_articles" class="btn-pill">查看全部 36 条款源码表 →</a>
        <a href="ch07-treaties.html" class="btn-pill">阅读第七章深度解析 →</a>
      </div>
    </div>
  </div>
</div>'''
    with open(os.path.join(DOCS_DIR, "treaty-calc.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("外交条约意愿模拟器", "Victoria 3 1.15.3 外交条约接受度、公平度、约束期、续签与海军威胁交互模拟器", "treaty-calc.html", "treaty-calc", main_html, stats))


def build_lab_page(stats):
    n_red = len(GRAPH_BUNDLE["redlines"])
    n_ts = len(GRAPH_BUNDLE["troubleshoot"])
    p_opts = f'<option value="all">全部六大支柱 ({n_red} 条)</option>' + "".join(
        f'<option value="{p["id"]}">{escape(p["zh"])}</option>' for p in GRAPH_BUNDLE["pillars"]
    )
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">REDLINES · 4-IN-1 SIMULATORS · TROUBLESHOOTING · VIC3 1.15.3</div>
  <h1>红线常量墙 · 4 合 1 实算实验室 · {n_ts} 症状排障台</h1>
  <p class="subtitle">直采 Victoria 3 1.15.3 <code>00_defines.txt</code> 与 <code>00_ai.txt</code>。包含建筑调薪/满意度、人物意识形态 (+1000 运动压力)、条约违约恶名与 1.15 海战命中护航四大实算器。</p>
</section>

<div class="tab-bar">
  <button type="button" class="tab-btn active" data-lab-tab="redlines">{n_red} 条 1.15.3 红线常量墙</button>
  <button type="button" class="tab-btn" data-lab-tab="calc">4 合 1 实机常数计算器</button>
  <button type="button" class="tab-btn" data-lab-tab="troubleshoot">{n_ts} 大高频痛点排障台</button>
</div>

<div id="redlines" data-lab-panel="redlines">
  <div class="filter-bar">
    <input id="red-search" class="input-ctrl" type="search" placeholder="搜索红线数值或关键词（如 1000、102%、50年、75%、10%、0.67）…">
    <select id="red-pillar" class="select-ctrl">{p_opts}</select>
  </div>
  <div id="redline-grid" class="glossary-grid"></div>
</div>

<div id="calc" data-lab-panel="calc" hidden>
  <div class="calc-grid">
    <div class="calc-card">
      <h3>① 建筑调薪闭环 &amp; 工作满意度检定器</h3>
      <div class="calc-row"><label><span>建筑类型（决定利润率三红线与目标折减）</span></label>
        <select id="c1-btype" class="select-ctrl" style="width:100%">
          <option value="normal" selected>常规工业/资源/农业 (涨≥20% / 招≥15% / 降≤10%)</option>
          <option value="ownership">所有权建筑：金融区/庄园 (涨≥50% / 招≥50% / 降≤30% / 目标×0.75)</option>
          <option value="subsistence">自给农建筑 (涨≥70% / 降≤50%)</option>
        </select>
      </div>
      <div class="calc-row"><label><span>建筑当前毛利润率</span><span id="c1-margin-v">22%</span></label><input id="c1-margin" type="range" min="-20" max="85" value="22"></div>
      <div class="calc-row"><label><span>建筑当前雇佣率 (≤50% 可主动加薪抢人)</span><span id="c1-emp-v">45%</span></label><input id="c1-emp" type="range" min="5" max="100" value="45"></div>
      <div class="calc-row"><label><span>主要员工当前 SoL</span><span id="c1-sol-v">SoL 9</span></label><input id="c1-sol" type="range" min="3" max="30" value="9"></div>
      <div class="calc-row"><label><span>员工预期 SoL</span><span id="c1-expsol-v">预期 12</span></label><input id="c1-expsol" type="range" min="5" max="30" value="12"></div>
      <div class="calc-row"><label><span>外资持股占比 (满 100% 压低目标薪 -25%)</span><span id="c1-foreign-v">0%</span></label><input id="c1-foreign" type="range" min="0" max="100" step="10" value="0"></div>
      <div class="calc-row"><label><span>具备更高阶职业资格比例 (每 1% 扣 1 满意度)</span><span id="c1-hiqual-v">40%</span></label><input id="c1-hiqual" type="range" min="0" max="100" step="5" value="40"></div>
      <div class="calc-row"><label><input id="c1-afford" type="checkbox" checked> 员工能负担当前消费包与税收 (+1000 / 否则 -100)</label></div>
      <div id="c1-out" class="calc-result"></div>
    </div>

    <div class="calc-card">
      <h3>② 人物意识形态几率模拟器 (+1000 运动压力)</h3>
      <div class="calc-row"><label><span>意识形态系数预设（不同意识形态顺逆法律步长不同！）</span></label>
        <select id="c2-preset" class="select-ctrl" style="width:100%">
          <option value="trad" selected>传统主义者 (基础100 · 每条法律 ±17)</option>
          <option value="rep">共和主义者 (基础100 · 每条法律 ±25)</option>
          <option value="rad">激进主义者 (基础100 · 每组法律 ±9，最多6组)</option>
          <option value="mlib">市场自由派 (基础100 · 每条法律 ±7，需证券交易所)</option>
          <option value="mod">温和主义者 (基础50 · 法律±0，+100×效忠率)</option>
        </select>
      </div>
      <div class="calc-row"><label><span>目标意识形态脚本基础分</span><span id="c2-base-v">100</span></label><input id="c2-base" type="range" min="10" max="300" step="10" value="100"></div>
      <div class="calc-row"><label><span>现行「最反对法律」条数</span><span id="c2-dis-v">2 条</span></label><input id="c2-dis" type="range" min="0" max="8" value="2"></div>
      <div class="calc-row"><label><span>现行「最赞成法律」条数</span><span id="c2-fav-v">0 条</span></label><input id="c2-fav" type="range" min="0" max="6" value="0"></div>
      <div class="calc-row"><label><span>对应政治运动对该 IG 压力 (100% = +1,000!)</span><span id="c2-mv-v">30%</span></label><input id="c2-mv" type="range" min="0" max="100" step="5" value="30"></div>
      <div class="calc-row"><label><span>[仅IG领袖换届] 普通候选人总声望 / 历史人物总声望(×2.0)</span><span id="c2-prom-v">普 60 / 史 0</span></label>
        <div style="display:flex;gap:8px">
          <input id="c2-prom" type="range" min="0" max="200" step="10" value="60" style="flex:1">
          <input id="c2-hprom" type="range" min="0" max="200" step="10" value="0" style="flex:1">
        </div>
      </div>
      <div class="calc-row"><label><span>同 IG 其余候选总权重 (填 0 表示分母未知，仅看绝对权重)</span><span id="c2-other-v">250</span></label><input id="c2-other" type="range" min="0" max="1200" step="25" value="250"></div>
      <div id="c2-out" class="calc-result"></div>
    </div>

    <div class="calc-card">
      <h3>③ 外交条约中途撕毁违约恶名计算器</h3>
      <div class="calc-row"><label><span>条约类型</span></label>
        <select id="c3-type" class="select-ctrl" style="width:100%">
          <option value="alliance">同盟条约 (恶名 3×剩余年 锁 10–50，关系 -10~-80，撤约仍有12月停战)</option>
          <option value="defensive">共同防御条约 (恶名 2×剩余年 锁 5–35，关系 -10~-50，撤约仍有停战)</option>
          <option value="money">资金转让 (恶名 1×剩余年 锁 5–20，关系 -10)</option>
          <option value="other">一般双边持续条款</option>
        </select>
      </div>
      <div class="calc-row"><label><span>距离约束期到期剩余天数 (0 天 = 已到期免违约恶名)</span><span id="c3-rem-v">剩余 2,920 天 (8.0 年)</span></label><input id="c3-rem" type="range" min="0" max="9125" step="30" value="2920"></div>
      <div id="c3-out" class="calc-result"></div>
    </div>

    <div class="calc-card">
      <h3>④ 1.15.3 海战命中率 &amp; 护航屏蔽计算器</h3>
      <div class="calc-row"><label><span>目标舰船航速 (Speed)</span><span id="c4-spd-v">18</span></label><input id="c4-spd" type="range" min="4" max="35" value="18"></div>
      <div class="calc-row"><label><span>目标舰船可见度 (Visibility，÷15 抵消航速)</span><span id="c4-vis-v">60</span></label><input id="c4-vis" type="range" min="10" max="150" step="5" value="60"></div>
      <div class="calc-row"><label><span>攻击方舰炮精度 (Accuracy，×5 抵消航速)</span><span id="c4-acc-v">5</span></label><input id="c4-acc" type="range" min="1" max="12" step="0.5" value="5"></div>
      <div class="calc-row"><label><span>我方舰队总护航值 (Screening) vs 全队总易损度 (Fleet Vuln)</span><span id="c4-scr-v">护80 / 队易100</span></label>
        <div style="display:flex;gap:8px">
          <input id="c4-scr" type="range" min="0" max="400" step="5" value="80" style="flex:1">
          <input id="c4-vuln" type="range" min="10" max="400" step="5" value="100" style="flex:1">
        </div>
      </div>
      <div class="calc-row"><label><span>被集火单舰自身易损度 (如风帆战列舰 48，用于算无护航增伤)</span><span id="c4-svuln-v">48</span></label><input id="c4-svuln" type="range" min="5" max="100" step="1" value="48"></div>
      <div id="c4-out" class="calc-result"></div>
    </div>
  </div>
</div>

<div id="troubleshoot" data-lab-panel="troubleshoot" hidden>
  <div class="filter-bar"><input id="ts-search" class="input-ctrl" type="search" placeholder="输入痛点关键词（如 童工、比例锁、补贴、意识形态、条约、99年、海军、自耕农、运动）…"></div>
  <div id="troubleshoot-list"></div>
</div>'''
    with open(os.path.join(DOCS_DIR, "lab.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("红线墙与实算排障台", "Victoria 3 1.15.3 红线常量墙、4合1实算器与排障台", "lab.html", "lab", main_html, stats, scripts=("assets/graph-data.js",)))


def build_map_page(stats):
    p_opts = '<option value="all">显示全部六大支柱 (24 个核心枢纽)</option>' + "".join(
        f'<option value="{p["id"]}">仅突出：{escape(p["zh"])}</option>' for p in GRAPH_BUNDLE["pillars"]
    )
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">INTERACTIVE CAUSAL ATLAS · VIC3 1.15.3</div>
  <h1>维多利亚 3 核心机制交互因果星图 (24 节点)</h1>
  <p class="subtitle">点击图中任意概念卡片，即可高亮其<strong>所有直接上游决定因素（绿色）</strong>与<strong>直接下游受影响系统（红色）</strong>，查看 1.15.3 精确公式并直达精讲章节。</p>
</section>
<div class="filter-bar">
  <label for="map-pillar-filter" style="font-size:13px;font-weight:700">按系统支柱筛选：</label>
  <select id="map-pillar-filter" class="select-ctrl">{p_opts}</select>
</div>
<div class="map-layout">
  <div class="map-canvas-box"><svg id="map-svg" viewBox="0 0 1080 760" class="map-svg" role="img" aria-label="Victoria 3 核心概念星图"></svg></div>
  <aside id="map-detail" class="map-detail">
    <h3>因果星图使用说明</h3>
    <p style="font-size:13.5px;color:var(--ink-muted)">点击左侧任意节点（如 <strong>Pop 收支账本</strong>、<strong>建筑调薪闭环</strong>、<strong>人物意识形态几率</strong> 或 <strong>外交条约意愿引擎</strong>），右侧将立即展示它的 1.15.3 公式与上下游传导链。</p>
  </aside>
</div>'''
    with open(os.path.join(DOCS_DIR, "map.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("交互概念因果星图", "Victoria 3 1.15.3 24节点核心概念交互因果星图", "map.html", "map", main_html, stats, scripts=("assets/graph-data.js",)))


def build_glossary_page(stats):
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">BILINGUAL GAME CONCEPTS · VIC3 1.15.3</div>
  <h1>双语游戏百科词典（{stats["glossary"]} 条官方概念直采）</h1>
  <p class="subtitle">全部词条直采自 Victoria 3 1.15.3 <code>common/game_concepts</code> 及官方简中/英文本地化，已还原 <code>[GetDefine]</code> 与本地化宏，支持分页全量浏览与别称检索（如“受抚养/杠杆/接受度”）。</p>
</section>
<div class="filter-bar">
  <input id="gloss-search" class="input-ctrl" type="search" placeholder="输入中文概念、English 或 concept_id（如 权威、受抚养、条约、海峡、杠杆、接纳）…">
  <span id="gloss-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
</div>
<div id="gloss-grid" class="glossary-grid"></div>
<div id="gloss-pager" class="pager-bar" hidden></div>'''
    with open(os.path.join(DOCS_DIR, "glossary.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("双语百科词典", "Victoria 3 1.15.3 官方双语游戏概念百科词典", "glossary.html", "glossary", main_html, stats, scripts=("assets/glossary-data.js",)))


def build_metrics_page(stats, metrics_data):
    p_opts = '<option value="all">全部六大支柱 (14 项核心数值)</option>' + "".join(
        f'<option value="{p["id"]}">仅看：{escape(p["zh"])}</option>' for p in GRAPH_BUNDLE["pillars"]
    )
    quick_pills = "".join(
        f'<a href="#{m["id"]}" class="btn-pill" data-metric-jump="{m["id"]}">{escape(m["zh"].split(" (")[0])}</a>'
        for m in metrics_data["flagships"]
    )
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">CORE METRICS &amp; MODIFIER SOURCES REVERSE-LOOKUP · VIC3 1.15.3</div>
  <h1>核心数值与修正来源反查器</h1>
  <p class="subtitle">仿照 EU5 核心数值反查体系构建，直接扫描本地 Victoria 3 1.15.3 源码中的全部法律、科技、国家集团原则、州法令、公司繁荣、州特质、人物特质与生产方式。上篇拆解 <strong>{stats["flagships"]} 项战略核心数值</strong>（含基准值、完整公式与按类别汇总的精确来源），下篇提供 <strong>{stats["all_mods"]} 项全游戏修正词条</strong>（共 {stats["total_links"]:,} 条映射）的即时反查。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">{stats["flagships"]} 项核心数值全景拆解</span>
    <span class="meta-chip">{stats["all_mods"]} 项全游戏修正词条</span>
    <span class="meta-chip">{stats["total_links"]:,} 条法律/科技/原则/法令映射</span>
    <span class="meta-chip">支持 #trade_advantage 等锚点直达</span>
  </div>
</section>

<div class="card" style="margin-bottom:16px">
  <div style="font-size:12px;font-weight:700;color:var(--ink-muted);margin-bottom:8px">快速直达核心数值：</div>
  <div style="display:flex;flex-wrap:wrap;gap:6px">{quick_pills}</div>
</div>

<div class="tab-bar">
  <button type="button" class="tab-btn active" data-metrics-tab="flagships">① {stats["flagships"]} 项核心数值拆解与来源反查</button>
  <button type="button" class="tab-btn" data-metrics-tab="allmods">② 全游戏 {stats["all_mods"]} 项修正词条反查库</button>
</div>

<div id="metrics-flagships-panel" data-metrics-panel="flagships">
  <div class="filter-bar">
    <input id="met-search" class="input-ctrl" type="search" placeholder="检索核心数值、公式或具体来源（如 自由贸易、贸易优势、MAPI、公司槽、吞吐、再投资、自由渴望）…">
    <select id="met-pillar" class="select-ctrl">{p_opts}</select>
    <button type="button" class="btn-pill" id="met-expand-all">全部展开 / 收起</button>
    <span id="met-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
  </div>
  <div id="metrics-stack" class="metrics-stack"></div>
</div>

<div id="metrics-allmods-panel" data-metrics-panel="allmods" hidden>
  <div class="filter-bar">
    <input id="mod-search" class="input-ctrl" type="search" placeholder="输入中文词条名、英文 modifier_key 或来源名称（如 trade_advantage、throughput、legitimacy、自由贸易）…">
    <select id="mod-scope" class="select-ctrl">
      <option value="all">全部作用域 ({stats["all_mods"]} 项)</option>
      <option value="国家">国家级 (country_*)</option>
      <option value="州">州级 (state_*)</option>
      <option value="建筑">建筑级 (building_*)</option>
      <option value="军事">军事级 (unit_* / military_*)</option>
      <option value="人物/集团">人物与集团 (character_* / interest_group_*)</option>
      <option value="其他">其他作用域</option>
    </select>
    <span id="mod-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
  </div>
  <div class="table-wrap"><table class="data-table">
    <thead>
      <tr>
        <th style="width:26%">修正中文名</th>
        <th style="width:28%">底层修正键 (Modifier Key)</th>
        <th style="width:9%">作用域</th>
        <th style="width:9%">来源数</th>
        <th>来源分布预览（点击行展开完整清单）</th>
      </tr>
    </thead>
    <tbody id="mod-tbody"></tbody>
  </table></div>
  <div id="mod-pager" class="pager-bar" hidden></div>
</div>'''
    with open(os.path.join(DOCS_DIR, "metrics.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("核心数值与修正来源反查", "Victoria 3 1.15.3 14项核心数值拆解与763项修正词条全量反查器", "metrics.html", "metrics", main_html, stats, scripts=("assets/metrics-data.js",)))


def build_achievements_page(stats, ach_data):
    s = ach_data["summary"]
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">ACHIEVEMENT ROADMAP &amp; CAMPAIGN TRACKER · VIC3 1.15.3</div>
  <h1>全成就通关路线图（剩余 {s["remaining"]} 项 · {s["runs_full"]} 档 / S/L {s["runs_sl"]} 档）</h1>
  <p class="subtitle">基于本地 Steam 成就进度（<strong>{s["unlocked"]} / {s["total"]}</strong>，完成率 42.1%）与 10 份官方成就脚本交叉核验（0 遗漏、0 重复）。按“前期轻松爽局为主、后期逐步抬升难度、辅以加权随机扰动”编排全部 <strong>{s["runs_full"]} 档</strong>顺序，附 <strong>5 处天然中后期 S/L 分叉点</strong>与 <strong>{s["tweaks_strong"] + s["tweaks_optional"]} 项看脸/坐牢成就修改建议</strong>，支持勾选打卡并自动保存在本地浏览器。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">当前基准：{s["unlocked"]} / {s["total"]} 已解锁</span>
    <span class="meta-chip">剩余覆盖：{s["remaining"]} / {s["remaining"]} 成就</span>
    <span class="meta-chip">全独立 {s["runs_full"]} 档 · 5 处 S/L 省至 {s["runs_sl"]} 档</span>
    <span class="meta-chip">建议改条件：{s["tweaks_strong"]} 项强烈 + {s["tweaks_optional"]} 项可选</span>
  </div>
</section>

<div class="card" style="margin-bottom:16px">
  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:8px">
    <strong id="ach-progress-text" style="font-size:14.5px">正在加载本地打卡进度…</strong>
    <div style="display:flex;gap:8px;align-items:center">
      <span style="font-size:12px;color:var(--ink-muted)">勾选状态自动保存在本地浏览器 localStorage</span>
      <button type="button" class="btn-pill" id="ach-reset-btn">清空本地勾选</button>
    </div>
  </div>
  <div class="bar-track" style="height:16px">
    <div id="ach-bar-base" class="bar-seg" style="background:var(--accent-2);width:42.1%" title="既有已解锁 64 项"></div>
    <div id="ach-bar-new" class="bar-seg" style="background:#1a7a4c;width:0%" title="本路线图新完成"></div>
  </div>
</div>

<div class="tab-bar">
  <button type="button" class="tab-btn active" data-ach-tab="roadmap">① 47 档随机化游玩顺序表（含本地打卡）</button>
  <button type="button" class="tab-btn" data-ach-tab="progress">② DLC 进度总览、5 处 S/L 分叉与脚本避坑</button>
  <button type="button" class="tab-btn" data-ach-tab="tweaks">③ 建议修改条件清单（{s["tweaks_strong"] + s["tweaks_optional"]} 项）</button>
</div>

<div id="ach-panel-roadmap" data-ach-panel="roadmap">
  <div class="filter-bar">
    <input id="ach-search" class="input-ctrl" type="search" placeholder="搜索国家、Tag、成就中文名、成就 ID 或策略关键词（如 日本、福特、黄金神威、RUS、克拉科夫）…">
    <select id="ach-phase" class="select-ctrl">
      <option value="all">全部四阶段 (47 档 / 88 成就)</option>
      <option value="p1">第一阶段 #01~#14 · 暖手与高产爽局 (33 项)</option>
      <option value="p2">第二阶段 #15~#28 · 全球百花齐放 (31 项)</option>
      <option value="p3">第三阶段 #29~#38 · 区域霸权与扩张 (13 项)</option>
      <option value="p4">第四阶段 #39~#47 · 终极硬核殿堂 (11 项)</option>
    </select>
    <select id="ach-diff" class="select-ctrl">
      <option value="all">全部难度</option>
      <option value="1">★☆☆☆☆ (1 星)</option>
      <option value="2">★★☆☆☆ (2 星)</option>
      <option value="3">★★★☆☆ (3 星)</option>
      <option value="4">★★★★☆ (4 星)</option>
      <option value="5">★★★★★ (5 星)</option>
    </select>
    <select id="ach-flag" class="select-ctrl">
      <option value="all">全部筛选</option>
      <option value="todo">仅看未完成档</option>
      <option value="done">仅看已完成档</option>
      <option value="tweak">含建议改条件成就 (🔧)</option>
      <option value="sl">可前序 S/L 省档 (💾)</option>
    </select>
    <span id="ach-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
  </div>
  <div class="table-wrap"><table class="data-table">
    <thead>
      <tr>
        <th style="width:52px">完成</th>
        <th style="width:62px">顺位</th>
        <th style="width:92px">难度</th>
        <th style="width:170px">国家 / 路线</th>
        <th style="width:66px">时长</th>
        <th style="width:270px">本档打包成就（中文名 + ID）</th>
        <th>实操策略与避坑提示</th>
      </tr>
    </thead>
    <tbody id="ach-runs-tbody"></tbody>
  </table></div>
</div>

<div id="ach-panel-progress" data-ach-panel="progress" hidden>
  <section class="mech-section">
    <h2>10 份成就脚本进度总览（64 / 152）</h2>
    <span class="sec-en">Per-DLC Unlock Progress Verified Against Local Steam Cache</span>
    <div class="table-wrap"><table class="data-table">
      <thead><tr><th>DLC / 版本包</th><th>成就脚本文件</th><th>已解锁</th><th>总数</th><th>剩余未解锁</th><th>状态</th></tr></thead>
      <tbody id="ach-dlc-tbody"></tbody>
    </table></div>
  </section>

  <section class="mech-section">
    <h2>5 处天然路线分叉 S/L 点（47 档省至 42 档）</h2>
    <span class="sec-en">5 Natural Mid/Late-Game Branch Saves Saving 5 Full Campaigns</span>
    <div class="table-wrap"><table class="data-table">
      <thead><tr><th>国家</th><th>先玩路线（A 档）</th><th>后玩路线（B 档）</th><th>推荐分叉存档节点</th></tr></thead>
      <tbody id="ach-sl-tbody"></tbody>
    </table></div>
  </section>

  <section class="mech-section">
    <h2>关键脚本核验与避坑发现</h2>
    <span class="sec-en">Verified Script Edge Cases &amp; Shortcuts</span>
    <ol id="ach-findings-list" style="line-height:1.8"></ol>
  </section>
</div>

<div id="ach-panel-tweaks" data-ach-panel="tweaks" hidden>
  <div class="callout tip" style="margin-bottom:14px">
    <strong>说明</strong>：Victoria 3 允许在开启本地微调 Mod 的状态下正常解锁 Steam 成就。可新建本地 Mod 覆盖 <code>common/achievements/&lt;对应文件&gt;.txt</code>，微调下方成就的触发块，保留核心玩法体验、仅删去纯看脸随机或长时间挂机条件。
  </div>
  <div class="filter-bar">
    <input id="ach-tw-search" class="input-ctrl" type="search" placeholder="搜索成就名称、ID 或脚本文件名…">
    <select id="ach-tw-tier" class="select-ctrl">
      <option value="all">全部建议修改项 (13 项)</option>
      <option value="强烈建议（第一梯队）">第一梯队：强烈建议修改 (9 项)</option>
      <option value="可选修改（第二梯队）">第二梯队：嫌繁琐可选修改 (4 项)</option>
    </select>
  </div>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th style="width:48px">#</th><th style="width:120px">梯队</th><th style="width:170px">成就名与 ID</th><th style="width:190px">所属脚本文件</th><th>痛点原因（实查脚本）</th><th>建议改法</th></tr></thead>
    <tbody id="ach-tweaks-tbody"></tbody>
  </table></div>
</div>'''
    with open(os.path.join(DOCS_DIR, "achievements.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("全成就通关路线图", "Victoria 3 1.15.3 剩余 88 项 Steam 成就 47 档随机化通关顺序表与 13 项改条件清单", "achievements.html", "achievements", main_html, stats, scripts=("assets/achievements-data.js",)))


def main():
    treaty_articles = load_json("treaty_articles.json")
    pop_econ = load_json("pop_economy.json")
    ideo_igs = load_json("ideologies_igs.json")
    ledgers = load_json("ledgers.json")
    glossary = load_json("glossary.json")
    events_jes = load_json("events_jes.json")
    econ_model = load_json("econ_model.json")
    metrics_data = load_json("metrics.json")
    ach_data = load_json("achievements_roadmap.json")

    stats = {
        "jes": len(events_jes["jes"]),
        "events": len(events_jes["events"]),
        "decisions": len(events_jes["decisions"]),
        "events_total": len(events_jes["jes"]) + len(events_jes["events"]) + len(events_jes["decisions"]),
        "countries": len(events_jes["countries"]),
        "glossary": len(glossary),
        "flagships": metrics_data["stats"]["flagships"],
        "all_mods": metrics_data["stats"]["all_mods"],
        "total_links": metrics_data["stats"]["total_links"],
    }

    compile_assets(treaty_articles, pop_econ, ideo_igs, ledgers, glossary, events_jes, econ_model, metrics_data, ach_data)
    build_index(stats)
    build_metrics_page(stats, metrics_data)
    build_achievements_page(stats, ach_data)
    build_econ_model_page(stats)
    build_chapters(stats)
    build_ledgers_page(stats)
    build_events_page(stats)
    build_pop_economy_page(stats)
    build_treaty_calc_page(stats)
    build_lab_page(stats)
    build_map_page(stats)
    build_glossary_page(stats)

    with open(os.path.join(DOCS_DIR, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")
    print(f"SITE BUILD COMPLETE -> {DOCS_DIR} ({len(ALL_CHAPTERS)} chapters + 10 interactive hub pages)")


if __name__ == "__main__":
    main()
