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
ASSET_VER = "v=20261225a"


def load_json(name):
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def write_js(path, prefix, obj):
    with open(path, "w", encoding="utf-8") as f:
        f.write(prefix)
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")


def build_sidebar(active_slug, stats):
    tools = [
        ("index.html", "总览与导览 · Overview", "var(--accent)"),
        ("econ-model.html", "★ 建筑闭环与名贵商品评测 (1.15.3)", "#b45309"),
        ("events.html", f"★ 事件/日志关联器 ({stats['events_total']:,})", "#9b2c3d"),
        ("treaty-calc.html", "★ 外交条约意愿模拟器 (36款)", "var(--p-diplomacy)"),
        ("pop-economy.html", "★ Pop/自耕农账本与消费包(1-99)", "var(--p-population)"),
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
    <div class="nav-caption">六大支柱 · 十章深度精讲</div>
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


def compile_assets(treaty_articles, pop_econ, ideo_igs, ledgers, glossary, events_jes, econ_model):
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
    write_js(os.path.join(LEDGERS_JS_DIR, "treaty_articles.js"), 'window.__VIC3_LEDGER_REGISTER__("treaty_articles",', ta_rows)

    ci_rows = []
    for c in ideo_igs["character_ideologies"]:
        ci_rows.append({
            **c,
            "valid_igs_s": "、".join(c["valid_igs"]) or "运动/事件触发",
            "req_techs_s": "、".join(c["req_techs"]) or "无",
            "stances": (c["stances"][:140] + "…") if len(c["stances"]) > 140 else (c["stances"] or "无特殊法律立场"),
        })
    write_js(os.path.join(LEDGERS_JS_DIR, "character_ideologies.js"), 'window.__VIC3_LEDGER_REGISTER__("character_ideologies",', ci_rows)

    pt_rows = [{**p, "paid_lbl": "私营发薪" if p["paid_private_wage"] else "纯分红/无薪"} for p in pop_econ["pop_types"]]
    write_js(os.path.join(LEDGERS_JS_DIR, "pop_types.js"), 'window.__VIC3_LEDGER_REGISTER__("pop_types",', pt_rows)

    ig_rows = [{
        "id": g["id"], "zh": g["zh"], "en": g["en"],
        "ideologies_s": "、".join(g["ideologies"]),
        "char_ideos_s": "、".join(g["character_ideologies"]),
        "traits_s": "、".join(g["traits"]),
    } for g in ideo_igs["interest_groups"]]
    write_js(os.path.join(LEDGERS_JS_DIR, "interest_groups.js"), 'window.__VIC3_LEDGER_REGISTER__("interest_groups",', ig_rows)

    for k, rows in ledgers.items():
        write_js(os.path.join(LEDGERS_JS_DIR, f"{k}.js"), f'window.__VIC3_LEDGER_REGISTER__("{k}",', rows)

    write_js(os.path.join(ASSETS_DIR, "pop-economy-data.js"), "window.__VIC3_POP_ECONOMY__=", pop_econ)
    write_js(os.path.join(ASSETS_DIR, "glossary-data.js"), "window.__VIC3_GLOSSARY__=", glossary)
    write_js(os.path.join(ASSETS_DIR, "graph-data.js"), "window.__VIC3_GRAPH__=", GRAPH_BUNDLE)
    write_js(os.path.join(ASSETS_DIR, "events-jes-data.js"), "window.__VIC3_EVENTS_JES__=", events_jes)
    write_js(os.path.join(ASSETS_DIR, "econ-model-data.js"), "window.__VIC3_ECON_MODEL__=", econ_model)

    # Build Rich Global Ctrl+K Search Index with exact-row deep links & Chinese aliases
    search = [
        {"title": "★ 1.15.3 建筑闭环产出与名贵商品评测 (鲲鹏鸭列昂惕夫模型)", "sub": "61 建筑闭环人均 + 8大稀缺资源(含铜) + 41大类/76种名贵商品双轨梯队", "kind": "专属工具", "href": "econ-model.html", "kw": "鲲鹏鸭 菜鸡仓鼠轮 大经济模型 建筑产出 闭环 人均GDP 名贵商品 威望商品 铜矿 电子厂 汽车 武器厂 烟草 牛消费"},
        {"title": "★ 国家事件与日志关联查看器 (449日志 / 2,407事件)", "sub": "按 193 个国家检索日志/事件/决议及双向触发链与条件引用", "kind": "专属工具", "href": "events.html", "kw": "事件 日志 决议 国家 关联 明治 鸦片 太平天国 法国 美国 俄国 义和团"},
        {"title": "★ 外交条约意愿模拟器 (1.15.3 全公式)", "sub": "实时演练草案校验、互斥检查、15年资金基数增量、50年断崖、续签与海军威胁", "kind": "专属工具", "href": "treaty-calc.html", "kw": "条约 意愿 接受度 续签 恶名 义务 海军威胁 公平度 杠杆"},
        {"title": "★ Pop / 自耕农收支账本实算器 & 消费包 1–99 矩阵", "sub": "精确对比自耕农与普通雇工家庭账本、受扶养/受抚养收入、需求包替代与 102%/98% 升降", "kind": "专属工具", "href": "pop-economy.html", "kw": "人口 收支 账本 自耕农 受抚养 受扶养 消费包 需求包 税收 wealth_10 wealth_20 sol 工资"},
        {"title": "18 大核心数据速查表", "sub": "36条约、48意识形态、15职业、54商品、122建筑、450PM、148法律、179科技、231公司、76名贵等", "kind": "专属工具", "href": "ledgers.html", "kw": "速查表 建筑 法律 科技 商品 公司 兵种 舰船 名贵商品 集团原则"},
        {"title": "红线墙 · 4合1实算实验室 · 排障台", "sub": "1.15.3 源码红线、调薪/分系意识形态/违约/海战实算器与14大症状排障", "kind": "专属工具", "href": "lab.html", "kw": "红线 实算器 排障 意识形态 1000 运动压力 工资 招不到人 补贴 违约"},
        {"title": "交互概念因果星图 (24节点)", "sub": "食品涨价、采矿扩张、教育改革、战争封锁等系统级因果传导图", "kind": "专属工具", "href": "map.html", "kw": "星图 因果 MAPI 食物 教育 封锁"},
        {"title": "官方游戏概念词典 (621 词条)", "sub": "双语标题索引 + 中文释义，覆盖接纳地位、征税能力、杠杆、粮食安全、同化", "kind": "专属工具", "href": "glossary.html", "kw": "词典 概念 同化 皈依 杠杆 影响优势 受扶养 受抚养 接纳度 接受度"},
    ]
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
        toc_links.append('<a href="#discussion-box">实战排障专栏</a>')

        redlines_html = "".join(
            f'<div class="redline-item"><div class="redline-val">{escape(v)}</div><h4>{escape(t)}</h4><p>{escape(d)}</p></div>'
            for v, t, d in ch["redlines"]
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
<section id="discussion-box" class="discussion-card"><h2>{escape(ch["discussion"]["title"])}</h2>{ch["discussion"]["html"]}</section>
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
        ("④ 政治运动全周期与叛乱/影响阶层", "ch05-politics-laws.html#movements-civilwar"),
        ("⑤ 1.15.3 闭环建筑与名贵商品评级", "econ-model.html"),
        ("⑥ 工资雇佣、意识形态与条约续签", "ch07-treaties.html#renegotiation-renewal"),
        ("⑦ 193 国事件/日志/决议关联查看器", "events.html"),
        ("⚠ 1.15.3 版本甄别：破除 8 大老误区", "ch10-culture-versions.html#version-audit"),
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

<h2 style="font-family:var(--font-serif);margin:0 0 14px">六大支柱 · 十章深度因果精讲</h2>
<div class="chapter-grid">{"".join(ch_cards)}</div>'''
    with open(os.path.join(DOCS_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("全景总览", "Victoria 3 1.15.3 (Ivan-Chai) 系统图谱、闭环经济模型、核心公式与国家事件日志查看器", "index.html", "home", main_html, stats))


def build_econ_model_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">LEONTIEF CLOSED-LOOP ECONOMIC MODEL &amp; PRESTIGE GOODS · VIC3 1.15.3</div>
  <h1>1.15.3 全产业建筑闭环模型（从夯到拉）与 41 类名贵商品深度评级</h1>
  <p class="subtitle">基于 B 站 <strong>鲲鹏鸭 &amp; 菜鸡仓鼠轮</strong> 的《大经济模型》《全产业建筑从夯到拉》《生产方式详解》《名贵商品 上/中/下》核心建模思想，直采本地 <strong>Victoria 3 1.15.3 (Ivan-Chai)</strong> 全部建筑/PM/商品/需求包源码重算：引入 <strong>Leontief 闭环投入产出矩阵</strong>（把电、铁、煤、钢、工具、引擎、橡胶、油与 <strong>1.15.3 新增铜/有色金属链</strong> 的上游建造力与人力全部打包折算），并对 41 类（76 种具体变体）名贵商品进行<strong>工业吞吐链 vs 消费 SoL 链</strong>双轨实评。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">61 条核心产业链闭环重算</span>
    <span class="meta-chip">3 套实机情境：后期满电满化 / 无油替代 / 基准对照</span>
    <span class="meta-chip">41 类（76 种）名贵商品 T0–T4 评级</span>
    <span class="meta-chip">13 类消费需求包替代权重矩阵</span>
  </div>
</section>

<div class="card" style="margin-bottom:18px">
  <h3 style="margin:0 0 8px">方法论速览：为什么不能只看面板“人均年产值 / 利润”？</h3>
  <div class="two-col" style="margin-bottom:0">
    <div>
      <p style="margin:0 0 6px;font-size:13.5px"><strong>1. 建造力与人力双约束的 Leontief 闭环（生产端）</strong>：面板上发电厂/汽车厂利润高，往往是因为你没把给它配套造的煤矿、钢厂、工具厂、油井与铁路的<strong>建造点（CP）与雇员</strong>算进分母。设建筑净产出向量为 <code>A</code>，解线性方程组得到每 1 单位终端商品实际吞噬的<strong>闭环总建造点</strong>与<strong>闭环总人力</strong>，进而算得<strong>闭环建力附加值（£/100CP·周）</strong>与<strong>闭环人均产出（£/万人·周）</strong>。</p>
      <p style="margin:0;font-size:13.5px"><strong>2. 1.15.3 关键版本变化</strong>：旧 1.7–1.9 视频里不存在 <code>copper</code>（铜/有色金属）与独立舰船建造体系；1.15.3 电气、电话、收音机、精密工具与高端军工链引入铜约束，部分高能耗重工与军工的闭环资源瓶颈发生迁移。</p>
    </div>
    <div>
      <p style="margin:0 0 6px;font-size:13.5px"><strong>3. 消费品不能只看供给侧，必须叠加需求包替代与价格弹性</strong>：食品、衣物、家具、酒、咖啡、茶、瓷器等消费品通过 <code>00_pop_needs.txt</code> 相互竞争份额——同一需求组内谁权重高、无上限卡死、且能在低→中→高 SoL 持续放量，谁就不怕产能过剩。</p>
      <p style="margin:0;font-size:13.5px"><strong>4. 名贵商品（Prestige Goods）双轨价值机制</strong>：① <strong>工业投入轨</strong>：投入品按基准价占比最高提供 <code>+20% 吞吐</code>（无视规模上限，直接放大整条下游链利润与公司繁荣度）；② <strong>消费与外贸轨</strong>：需求包购买权重 <code>×1.5 (+50%)</code>、痴迷生成率最高 <code>×5</code>、出口贸易优势 <code>+100</code>、消费 SoL 最高 <code>+0.2</code>（线性缩放 <code>0.4×</code>）。</p>
    </div>
  </div>
</div>

<div class="tab-bar">
  <button type="button" class="tab-btn active" data-econ-tab="buildings">① 61 产业建筑闭环评级（从夯到拉）</button>
  <button type="button" class="tab-btn" data-econ-tab="prestige">② 41 类 (76 种) 名贵商品双轨评级</button>
  <button type="button" class="tab-btn" data-econ-tab="needs">③ 消费需求替代矩阵 &amp; 1.15.3 公司选型</button>
</div>

<div id="buildings" data-econ-panel="buildings">
  <div class="filter-bar">
    <select id="em-mode" class="select-ctrl">
      <option value="late_kpy" selected>模式：后期满电满化（全自动/石油链）</option>
      <option value="oilfree">模式：后期无油替代（缺油大国实操）</option>
      <option value="base_1x">模式：早中期基准 PM（1× 基础对照）</option>
    </select>
    <select id="em-tier" class="select-ctrl">
      <option value="all">全部评级 (61 建筑链)</option>
      <option value="夯 (T0)">T0 · 夯（版本答案）</option>
      <option value="顶级 (T1)">T1 · 顶级（核心支柱）</option>
      <option value="人上人 (T2)">T2 · 人上人（强力优选）</option>
      <option value="NPC (T3)">T3 · NPC（中规中矩）</option>
      <option value="拉完了 (T4)">T4 · 拉完了（谨慎/仅刚需）</option>
      <option value="资源建筑">资源建筑（上游母体）</option>
    </select>
    <input id="em-search" class="input-ctrl" type="search" placeholder="搜索建筑、商品、PM 或资源关键词（如 钢、油、铜、汽车、工具、丝绸）…">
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
        <th class="sortable" data-em-sort="roi_100c">建力年回报(£/100CP)</th>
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
      <option value="夯 (T0)">T0 · 夯（必争神格）</option>
      <option value="顶级 (T1)">T1 · 顶级（强力核心）</option>
      <option value="人上人 (T2)">T2 · 人上人（优质专精）</option>
      <option value="NPC (T3)">T3 · NPC（特定流派）</option>
      <option value="拉完了 (T4)">T4 · 拉完了（警惕倒牛/毒王）</option>
    </select>
    <select id="em-p-track" class="select-ctrl">
      <option value="all">全部价值轨道</option>
      <option value="industrial">工业投入链 (+20% 吞吐核心)</option>
      <option value="consumer">消费替代链 (Δ 净拉升/倒牛)</option>
      <option value="both">工业 + 消费双轨兼备</option>
    </select>
    <input id="em-p-search" class="input-ctrl" type="search" placeholder="搜索名贵商品类别、公司名或变体（如 工具、钢、引擎、克虏伯、住友、万字、飞机、电话）…">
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
        <th>1.15.3 实评与演变（点击展开全部变体与公司）</th>
      </tr>
    </thead>
    <tbody id="em-p-tbody"></tbody>
  </table></div>
</div>

<div id="needs" data-econ-panel="needs" hidden>
  <div class="two-col" style="margin-bottom:18px">
    <div class="card">
      <h3>1.15.3 建筑与公司选型五大实战结论</h3>
      <ul style="font-size:13.5px;line-height:1.7">
        <li><strong>① 工业上游名贵商品 &gt; 消费端名贵商品（滚雪球期）</strong>：引擎、工具、玻璃、钢、炸药的 <code>+20% 吞吐</code> 直接放大全国下游工厂并突破规模上限；尤其 1.15.3 住友（铜矿+精炼钢）堪称版本之子。</li>
        <li><strong>② 消费端名贵商品是双刃剑（正牛 vs 倒牛）</strong>：在可替代需求组里，名贵商品凭 <code>×1.5</code> 权重抢份额——如果该商品本身闭环人均远高于同组竞品（如玻璃、瓷器、轻武器、汽车、烟草、加工食品），则产生巨额正向 Δ；反之（电话、无线电、丝绸、艺术品、水果、布料、普通家具）会把高产消费“倒牛”回低效产业！</li>
        <li><strong>③ 建力回报与闭环人均必须分阶段看</strong>：前期缺建造力优先看<strong>建力年回报 (£/100CP·年)</strong>；后期缺人力全面转向<strong>闭环人均 GDP</strong>最高的武器/玻璃瓷器/汽车/机械工具/烟草/食品厂。</li>
        <li><strong>④ 1.15.3 缺油 &amp; 缺铜大国避坑</strong>：切换到「后期无油替代」模式可见燃油发电、化肥/橡胶与高能耗链条变化；同时 1.15.3 新增<strong>铜矿</strong>成为电话、收音机、发电与精密工业的新硬瓶颈。</li>
        <li><strong>⑤ 配套阅读</strong>：想进一步弄清“建筑赚到的钱怎么进储备/分红/投资池”与“自耕农/消费包怎么算”，请直达 <a href="ch04-buildings-finance.html#profit-flow">Ch04 建筑利润全链路</a> 与 <a href="ch01-pop-ledger.html#pop-needs-prestige">Ch01 需求包与名贵商品机制</a>。</li>
      </ul>
    </div>
    <div class="card">
      <h3>名贵商品核心数值锚点（1.15.3 源码实锤）</h3>
      <table class="data-table">
        <thead><tr><th>机制维度</th><th>1.15.3 精确常数</th><th>实战意义</th></tr></thead>
        <tbody>
          <tr><td>工业投入吞吐加成</td><td>最高 <code>+20%</code></td><td>按投入品中名贵商品基准价占比线性缩放（<code>PRESTIGE_GOODS_INPUT_THROUGHPUT_BONUS = 0.2</code>）。</td></tr>
          <tr><td>消费包替代权重</td><td><code>×1.5 (+50%)</code></td><td>同需求组内天然比普通商品多抢 50% 购买份额，高产正牛、低产倒牛！</td></tr>
          <tr><td>消费 SoL 提升</td><td>最高 <code>+0.2</code>（缩放 <code>0.4×</code>）</td><td>消费包 50% 为名贵商品即吃满 +0.2 SoL，属于锦上添花而非主价值来源。</td></tr>
          <tr><td>文化痴迷生成率</td><td>最高 <code>×5.0</code> (1 + 4.0)</td><td><code>OBSESSION_SPAWN_CHANCE_PRESTIGE_GOODS_MULT = 4.0</code>，极易把本国/全球喂出对应痴迷！</td></tr>
          <tr><td>出口贸易优势</td><td>最高 <code>+100</code></td><td>1.15 世界市场出口溢价极强；商船为名贵商品时贸易优势更享整体 <code>×1.25</code>！</td></tr>
          <tr><td>激活与失活条件</td><td>公司繁荣 <code>100 / 75</code></td><td>必须公司繁荣度满 100 才产出，跌破 75 停产；优先选易满繁荣的工业/资源大公司。</td></tr>
        </tbody>
      </table>
    </div>
  </div>
  <section class="mech-section">
    <h2>13 类可替代人口需求包与竞争结构表（正牛 vs 倒牛 Δ）</h2>
    <span class="sec-en">Pop Need Substitution Groups &amp; Closed-Loop GDP Delta (1.15.3)</span>
    <div class="table-wrap"><table class="data-table">
      <thead><tr><th>需求组</th><th>最优正牛商品 (Δ)</th><th>最差倒牛商品 (Δ)</th><th>组内竞争商品明细（闭环人均 / 权重 / 上限 / Δ）</th></tr></thead>
      <tbody id="em-n-tbody"></tbody>
    </table></div>
  </section>
</div>'''
    with open(os.path.join(DOCS_DIR, "econ-model.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("1.15.3建筑与名贵商品评估", "Victoria 3 1.15.3 Leontief 闭环建筑从夯到拉评级与 41 类名贵商品双轨评估", "econ-model.html", "econ-model", main_html, stats, scripts=("assets/econ-model-data.js",)))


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


def main():
    treaty_articles = load_json("treaty_articles.json")
    pop_econ = load_json("pop_economy.json")
    ideo_igs = load_json("ideologies_igs.json")
    ledgers = load_json("ledgers.json")
    glossary = load_json("glossary.json")
    events_jes = load_json("events_jes.json")
    econ_model = load_json("econ_model.json")

    stats = {
        "jes": len(events_jes["jes"]),
        "events": len(events_jes["events"]),
        "decisions": len(events_jes["decisions"]),
        "events_total": len(events_jes["jes"]) + len(events_jes["events"]) + len(events_jes["decisions"]),
        "countries": len(events_jes["countries"]),
        "glossary": len(glossary),
    }

    compile_assets(treaty_articles, pop_econ, ideo_igs, ledgers, glossary, events_jes, econ_model)
    build_index(stats)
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
    print(f"SITE BUILD COMPLETE -> {DOCS_DIR} (10 chapters + 8 interactive hub pages)")


if __name__ == "__main__":
    main()
