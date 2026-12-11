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
ASSET_VER = "v=20261210b"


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
        ("events.html", f"★ 事件/日志关联器 ({stats['events_total']:,})", "#9b2c3d"),
        ("treaty-calc.html", "★ 外交条约意愿模拟器 (36款)", "var(--p-diplomacy)"),
        ("pop-economy.html", "★ Pop收支账本与消费包(1-99)", "var(--p-population)"),
        ("ledgers.html", f"17 大核心数据速查表", "var(--p-economy)"),
        ("lab.html", "红线墙 / 4合1实算 / 排障台", "var(--p-politics)"),
        ("map.html", "交互概念因果星图 (24节点)", "var(--accent-2)"),
        ("glossary.html", f"双语百科词典 ({stats['glossary']}词条)", "var(--p-culture)"),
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


def compile_assets(treaty_articles, pop_econ, ideo_igs, ledgers, glossary, events_jes):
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

    # Build Global Ctrl+K Search Index
    search = [
        {"title": "★ 国家事件与日志关联查看器 (449日志 / 2,407事件)", "sub": "按 193 个国家检索日志/事件/决议及双向触发链", "kind": "专属工具", "href": "events.html", "kw": "事件 日志 决议 国家 关联 明治 鸦片 太平天国 法国 美国 俄国"},
        {"title": "★ 外交条约意愿模拟器 (1.15.3 全公式)", "sub": "实时演练 36 条款意愿分、1/10/30 曲线、15年翻倍、50年断崖与续签", "kind": "专属工具", "href": "treaty-calc.html", "kw": "条约 意愿 接受度 续签 恶名 义务 海军威胁"},
        {"title": "★ Pop 收支账本实算器 & 消费包 1–99 矩阵", "sub": "精确逐行验算工资、受抚养人口年薪、消费包、五类税与 102%/98% 升降", "kind": "专属工具", "href": "pop-economy.html", "kw": "人口 收支 账本 受抚养 消费包 税收 wealth sol"},
        {"title": "17 大核心数据速查表", "sub": "36条约、48意识形态、122建筑、450PM、148法律、179科技、231公司等", "kind": "专属工具", "href": "ledgers.html", "kw": "速查表 建筑 法律 科技 商品 公司 兵种 舰船"},
        {"title": "红线墙 · 4合1实算实验室 · 排障台", "sub": "32 条 1.15.3 源码红线、调薪/意识形态概率/违约恶名/海战实算器", "kind": "专属工具", "href": "lab.html", "kw": "红线 实算器 排障 意识形态 1000 运动压力 工资"},
    ]
    for ch in ALL_CHAPTERS:
        search.append({"title": f"CH {ch['num']} · {ch['title']}", "sub": ch["subtitle"][:90], "kind": "深度章节", "href": ch["slug"], "kw": ch["en"]})
        for s in ch["sections"]:
            search.append({"title": s["title"], "sub": f"第 {ch['num']} 章 · {s['en']}", "kind": "章节小节", "href": f"{ch['slug']}#{s['id']}", "kw": ch["title"]})
    for a in treaty_articles:
        search.append({"title": f"条约条款：{a['zh']} ({a['en']})", "sub": f"影响力 {a['cost']} · {'可续签' if a['can_be_renegotiated'] else '续签锁死'}", "kind": "条约条款", "href": "ledgers.html#treaty_articles", "kw": a["id"]})
    for c in ideo_igs["character_ideologies"]:
        search.append({"title": f"人物意识形态：{c['zh']} ({c['en']})", "sub": f"基础权重 {c['base_weight']} · 关联 {'/'.join(c['valid_igs']) or '运动触发'}", "kind": "人物意识形态", "href": "ledgers.html#character_ideologies", "kw": c["id"]})
    for je in events_jes["jes"][:350]:
        search.append({"title": f"日志：{je['zh']}", "sub": f"{je['id']} · {'/'.join(je['countries']) or '通用'}", "kind": "国家日志", "href": f"events.html#je%3A{je['id']}", "kw": f"{je['en']} {je['group']}"})
    for r in GRAPH_BUNDLE["redlines"]:
        search.append({"title": f"红线 {r['val']} · {r['title']}", "sub": r["desc"], "kind": "红线常数", "href": "lab.html", "kw": r["key"]})
    write_js(os.path.join(ASSETS_DIR, "search-index.js"), "window.__VIC3_SEARCH__=", search)
    print(f"[assets] Built 17 ledger chunks + events_jes + pop_economy + glossary + graph + search({len(search)} items)")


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
        ("① Pop 收支账本 & 受抚养人口收入怎么算？", "ch01-pop-ledger.html#pop-income-ledger"),
        ("② 建筑工资调整、10%比例锁与工作满意度公式", "ch02-wages-hiring.html#wage-adjustment"),
        ("③ 人物意识形态几率 (+1000 运动压力 / 声望)", "ch06-character-ideology.html#ideology-formula"),
        ("④ 外交条约 36 条款意愿分与续签影响", "ch07-treaties.html#article-scores"),
        ("⑤ 193 国事件/日志/决议双向关联查看器", "events.html"),
        ("⚠ 1.15.3 版本甄别：破除 8 大老攻略误区", "ch10-culture-versions.html#version-audit"),
    ]
    hot_pills = "".join(f'<a href="{h}" class="btn-pill">{escape(q)}</a>' for q, h in hot_qs)

    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">VICTORIA 3 · MECHANICS COMPENDIUM · 1.15.3 (IVAN-CHAI)</div>
  <h1>维多利亚 3 · 系统图谱与全量数据速查典</h1>
  <p class="subtitle">仿照《欧陆风云 V 系统图谱与速查典》架构，直采本地 <strong>Victoria 3 1.15.3 (Ivan-Chai)</strong> 游戏源码（<code>00_defines</code>、<code>00_ai</code>、<code>static_treaty_acceptance</code>、全部 36 份条约条款、48 种人物意识形态、99 级消费包与 449 日志 / 2,407 事件）编写，并结合社区讨论完成版本甄别。深度解答 <strong>Pop 收支账本、工资与雇佣、人物意识形态几率、外交条约意愿分与续签、以及国家事件日志关联查询</strong>五大硬核痛点。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">基准版本：1.15.3 (Ivan-Chai)</span>
    <span class="meta-chip">2,717 条源码 Defines 校验</span>
    <span class="meta-chip">17 大精排数据速查表</span>
    <span class="meta-chip">449 日志 + 2,407 事件 + 62 决议关联器</span>
    <span class="meta-chip">621 双语百科词条 + 5 大实算器</span>
  </div>
</section>

<div class="four-col">
  <a href="events.html" class="card" style="border-top:4px solid #9b2c3d;text-decoration:none;color:inherit">
    <h3>★ 国家事件/日志关联查看器</h3>
    <p>覆盖 193 个国家、449 日志、2,407 事件与 62 决议。支持按国筛选、查条件/选项，一键点亮上游触发源与下游事件链。</p>
  </a>
  <a href="treaty-calc.html" class="card" style="border-top:4px solid var(--p-diplomacy);text-decoration:none;color:inherit">
    <h3>★ 外交条约意愿模拟器</h3>
    <p>还原 1.15.3 静态底分、36 条款分值与叠加上限、1/10/30 接受曲线、15 年翻倍、50 年断崖、续签恶意扣分与海军威胁。</p>
  </a>
  <a href="pop-economy.html" class="card" style="border-top:4px solid var(--p-population);text-decoration:none;color:inherit">
    <h3>★ Pop 收支账本与消费包</h3>
    <p>实算 15 职业的工资、受抚养人口年薪 (D×w/52)、分红、消费单位 (W+0.5D)/1万 与 Wealth 1–99 全量需求包矩阵。</p>
  </a>
  <a href="ledgers.html" class="card" style="border-top:4px solid var(--p-economy);text-decoration:none;color:inherit">
    <h3>★ 17 大全量精排速查表</h3>
    <p>36 条约、48 意识形态、122 建筑、450 PM、54 商品、148 法律、179 科技、231 公司、41 运动与 1.15 舰船全表。</p>
  </a>
</div>

<section class="diagram-card">
  <figcaption class="diagram-head">
    <span>全局结构图 · 六大支柱机制传导</span>
    <strong>《维多利亚 3 (1.15.3)》核心系统流转总图</strong>
  </figcaption>
  <div class="diagram-scroll">{build_home_svg()}</div>
</section>

<div class="card" style="margin-bottom:22px">
  <h3 style="margin-bottom:10px">五大核心专题 &amp; 版本甄别一秒直达</h3>
  <div style="display:flex;flex-wrap:wrap;gap:8px">{hot_pills}</div>
</div>

<h2 style="font-family:var(--font-serif);margin:0 0 14px">六大支柱 · 十章深度因果精讲</h2>
<div class="chapter-grid">{"".join(ch_cards)}</div>'''
    with open(os.path.join(DOCS_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("全景总览", "Victoria 3 1.15.3 (Ivan-Chai) 系统图谱、核心数值公式与国家事件日志查看器", "index.html", "home", main_html, stats))


def build_ledgers_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">DATA COMPENDIUM · 17 STRUCTURED LEDGERS · VIC3 1.15.3</div>
  <h1>17 大核心实战数据速查表（直采 1.15.3 源码）</h1>
  <p class="subtitle">完整收录 <strong>36 外交条约条款（含完整意愿分脚本）、48 人物意识形态（含权重与顺逆法律）、15 人口职业参数、54 商品、122 建筑、450 生产方式 PM、231 公司、148 法律、179 科技、8 利益集团、41 政治运动、18 法令、69 集团原则、57 外交行动、41 陆军与 1.15 舰型、243 州特质、127 人物特质</strong>。点击表头排序，<strong>点击任意行即可展开完整底层明细与原始脚本</strong>。</p>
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
        f.write(wrap_page("17大核心速查表", "Victoria 3 1.15.3 全量条约、意识形态、建筑、PM、法律、科技、公司、舰船速查表", "ledgers.html", "ledgers", main_html, stats))


def build_events_page(stats):
    main_html = f'''
<section class="hero-banner">
  <div class="eyebrow">INTERACTIVE EVENT &amp; JOURNAL ENTRY GRAPH · VIC3 1.15.3</div>
  <h1>国家事件、日志条目与决议双向关联查看器</h1>
  <p class="subtitle">直采本地 Victoria 3 1.15.3 全部 <strong>{stats["jes"]} 条日志条目 (Journal Entries)</strong>、<strong>{stats["events"]:,} 个事件 (Events)</strong> 与 <strong>{stats["decisions"]} 项国家决议 (Decisions)</strong>，自动解析跨文件 <code>trigger_event</code> / <code>add_journal_entry</code> / 脉冲事件 / 结局分支与 <code>on_actions</code> 反向索引，覆盖 <strong>{stats["countries"]} 个国家标签</strong>。点选任意关联节点即可顺藤摸瓜追踪整条历史任务链！</p>
</section>

<div id="ev-country-chips" class="country-chips"></div>

<div class="filter-bar">
  <select id="ev-country" class="select-ctrl" style="max-width:320px"></select>
  <select id="ev-kind" class="select-ctrl">
    <option value="all">全部类型 (日志+事件+决议)</option>
    <option value="je">仅日志条目 (JE · {stats["jes"]})</option>
    <option value="event">仅事件 (Event · {stats["events"]:,})</option>
    <option value="decision">仅国家决议 (Decision · {stats["decisions"]})</option>
  </select>
  <input id="ev-search" class="input-ctrl" type="search" placeholder="搜索中文名、英文名、ID、日志组（如 明治、鸦片、太平、坦志麦特、两个西班牙、acw）…">
  <label style="font-size:12.5px;display:inline-flex;align-items:center;gap:5px;white-space:nowrap"><input id="ev-linked-only" type="checkbox"> 仅看有关联链</label>
</div>

<div class="ev-viewer-layout">
  <div class="ev-list-pane">
    <div class="ev-list-head">
      <span id="ev-count">加载中…</span>
      <span>按日志优先 &amp; 关联数排序</span>
    </div>
    <div id="ev-list" class="ev-list-scroll"></div>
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
  <div class="eyebrow">POP INCOME/EXPENSE LEDGER &amp; BUY PACKAGES 1–99 · VIC3 1.15.3</div>
  <h1>Pop 收支账本逐项实算器 · 99 级消费包与商品替代矩阵</h1>
  <p class="subtitle">彻底透明化游戏内 Pop 收支账本的每一分钱：实时演练 15 种职业的<strong>工资收入、受抚养人口年薪 (D×dependent_wage/52，免所得税)、分红收入、消费单位 (W+0.5D)/10,000、市场价波动与 102%/98% 财富升降判定</strong>，下方附 1.15.3 全量 Wealth 1–99 消费包与 15 类需求替代权重表。</p>
</section>

<div class="calc-card" style="margin-bottom:22px">
  <h3>★ Pop 收支账本逐项实算器（直读 15 职业源码参数）</h3>
  <div class="two-col" style="margin-bottom:0">
    <div>
      <div class="calc-row"><label><span>选择职业 (自动加载 wage_weight / dependent_wage / consumption_mult)</span></label><select id="pl-prof" class="select-ctrl" style="width:100%"></select></div>
      <div class="calc-row"><label><span>劳动力人数 (Workforce)</span><span id="pl-w-v">1,000</span></label><input id="pl-w" type="range" min="100" max="20000" step="100" value="1000"></div>
      <div class="calc-row"><label><span>劳动力占比 (默认25% / 妇女选举权40% / 奴隶50%)</span><span id="pl-wratio-v">25%</span></label><input id="pl-wratio" type="range" min="15" max="55" step="1" value="25"></div>
      <div class="calc-row"><label><span>所在建筑基础工资率 (£ / 万人·周，默认回退500)</span><span id="pl-wage-v">£500</span></label><input id="pl-wage" type="range" min="100" max="3000" step="25" value="500"></div>
    </div>
    <div>
      <div class="calc-row"><label><span>受抚养人口收入修正 (童工+30% / 义务教育-30%)</span><span id="pl-depmod-v">+0%</span></label><input id="pl-depmod" type="range" min="-60" max="60" step="5" value="0"></div>
      <div class="calc-row"><label><span>每周分红 / 福利等其他收入 (£/周)</span><span id="pl-div-v">£0</span></label><input id="pl-div" type="range" min="0" max="1000" step="10" value="0"></div>
      <div class="calc-row"><label><span>本地综合商品物价偏差 (-75% ~ +75%)</span><span id="pl-price-v">+0%</span></label><input id="pl-price" type="range" min="-50" max="75" step="5" value="0"></div>
      <div class="calc-row"><label><span>所得税率 (仅征工资，不征受抚养收入)</span><span id="pl-tax-v">15%</span></label><input id="pl-tax" type="range" min="0" max="50" step="5" value="15"></div>
      <div class="calc-row"><label><span>当前财富等级 (Wealth 1–40)</span><span id="pl-sol-v">Wealth 10</span></label><input id="pl-sol" type="range" min="1" max="40" step="1" value="10"></div>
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
  <span class="sec-en">Per 10,000 Consumer Units Base Cost (£) &amp; Political Strength</span>
  <div class="filter-bar"><input id="bp-search" class="input-ctrl" type="search" placeholder="输入财富等级（如 10、15、25）或需求名称（如 奢侈、服务、交通）筛选…"></div>
  <div class="table-wrap"><table class="data-table"><thead><tr><th>财富等级</th><th>基准包总额(£)</th><th>政治力量基数</th><th>各需求类别基准额明细</th></tr></thead><tbody id="bp-tbody"></tbody></table></div>
</section>'''
    with open(os.path.join(DOCS_DIR, "pop-economy.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("Pop收支账本与消费包", "Victoria 3 1.15.3 Pop收支账本实算器与Wealth 1-99全量消费包矩阵", "pop-economy.html", "pop-economy", main_html, stats, scripts=("assets/pop-economy-data.js",)))


def build_treaty_calc_page(stats):
    main_html = '''
<section class="hero-banner">
  <div class="eyebrow">DIPLOMATIC TREATY ACCEPTANCE SIMULATOR · VIC3 1.15.3</div>
  <h1>外交条约意愿分模拟器 · 约束期、续签与海军威胁实算台</h1>
  <p class="subtitle">严格按照 1.15.3 <code>static_treaty_acceptance.txt</code>、<code>00_ai.txt</code>、<code>00_diplomacy_values.txt</code> 与 36 份 <code>treaty_articles/*.txt</code> 构建。实时演练<strong>基础底分、各类主张上限 (cap_max)、5→15 年资金翻倍、≥50 年断崖扣分、续签恶意惩罚 -(10+2Δ)、锁死条款提醒与 1.15 海军威胁加成</strong>。</p>
</section>

<div class="treaty-sim-grid">
  <div class="calc-card">
    <h3>① 外交环境、约束期、续签与海军威胁设定</h3>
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
    <div class="calc-row"><label><span>约束期年限 (Binding Period：15年资金翻倍，≥50年断崖!)</span><span id="ts-years-v">10 年</span></label><input id="ts-years" type="range" min="5" max="99" value="10"></div>
    <div class="calc-row"><label><input id="ts-equal" type="checkbox"> 构成双方均获益的等值互换 (+30)</label></div>
    <hr style="border:none;border-top:1px solid var(--border);margin:12px 0">
    <div class="calc-row"><label><input id="ts-reneg" type="checkbox"> <strong>续签/重谈模式 (Renegotiation)</strong> — 跳过公平度但检查恶意改约</label></div>
    <div class="calc-row"><label><span>恶意改约差值 (bad_faith_factor，仅续签改差时生效)</span><span id="ts-badfaith-v">0</span></label><input id="ts-badfaith" type="range" min="0" max="40" value="0"></div>
    <hr style="border:none;border-top:1px solid var(--border);margin:12px 0">
    <div class="calc-row"><label><input id="ts-naval" type="checkbox"> <strong>启用 1.15 海军威胁 (Threaten Naval Hostilities)</strong></label></div>
    <div class="calc-row"><label><span>对方海军脆弱度 (贸易+沿海GDP+海威)</span><span id="ts-nvuln-v">60%</span></label><input id="ts-nvuln" type="range" min="0" max="100" value="60"></div>
    <div class="calc-row"><label><span>我方历史炮舰平均破坏分 (65=1.0×，满97.5=1.5×)</span><span id="ts-ndmg-v">65</span></label><input id="ts-ndmg" type="range" min="0" max="100" value="65"></div>
  </div>

  <div>
    <div class="calc-card" style="margin-bottom:16px">
      <h3>② 条约意愿总分与接受概率</h3>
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
        f.write(wrap_page("外交条约意愿模拟器", "Victoria 3 1.15.3 外交条约接受度、约束期、续签与海军威胁交互模拟器", "treaty-calc.html", "treaty-calc", main_html, stats))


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

<div data-lab-panel="redlines">
  <div class="filter-bar">
    <input id="red-search" class="input-ctrl" type="search" placeholder="搜索红线数值或关键词（如 1000、102%、50年、75%、10%、0.67）…">
    <select id="red-pillar" class="select-ctrl">{p_opts}</select>
  </div>
  <div id="redline-grid" class="glossary-grid"></div>
</div>

<div data-lab-panel="calc" hidden>
  <div class="calc-grid">
    <div class="calc-card">
      <h3>① 建筑调薪闭环 &amp; 工作满意度检定器</h3>
      <div class="calc-row"><label><span>建筑当前毛利润率 (涨薪≥20% / 扩招≥15% / 降薪≤10%)</span><span id="c1-margin-v">22%</span></label><input id="c1-margin" type="range" min="-20" max="60" value="22"></div>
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
      <div class="calc-row"><label><span>目标意识形态脚本基础分 (主流100 / 温和50)</span><span id="c2-base-v">100</span></label><input id="c2-base" type="range" min="10" max="300" step="10" value="100"></div>
      <div class="calc-row"><label><span>现行「最反对法律」条数 (每条 +17)</span><span id="c2-dis-v">2 条</span></label><input id="c2-dis" type="range" min="0" max="8" value="2"></div>
      <div class="calc-row"><label><span>现行「最赞成法律」条数 (每条 -17)</span><span id="c2-fav-v">0 条</span></label><input id="c2-fav" type="range" min="0" max="6" value="0"></div>
      <div class="calc-row"><label><span>对应政治运动对该 IG 压力 (100% = +1,000!)</span><span id="c2-mv-v">30%</span></label><input id="c2-mv" type="range" min="0" max="100" step="5" value="30"></div>
      <div class="calc-row"><label><span>[仅IG领袖换届] 现存同意识形态候选人总声望</span><span id="c2-prom-v">60</span></label><input id="c2-prom" type="range" min="0" max="200" step="10" value="60"></div>
      <div class="calc-row"><label><input id="c2-hist" type="checkbox"> 候选人为历史人物 (声望权重 ×2.0)</label></div>
      <div class="calc-row"><label><span>同 IG 其余候选意识形态总权重</span><span id="c2-other-v">250</span></label><input id="c2-other" type="range" min="50" max="1200" step="25" value="250"></div>
      <div id="c2-out" class="calc-result"></div>
    </div>

    <div class="calc-card">
      <h3>③ 外交条约中途撕毁违约恶名计算器</h3>
      <div class="calc-row"><label><span>条约类型</span></label>
        <select id="c3-type" class="select-ctrl" style="width:100%">
          <option value="alliance">同盟条约 (恶名 3×剩余年 锁 10–50，关系 -10~-80)</option>
          <option value="money">资金转让 (恶名 1×剩余年 锁 5–20，关系 -10)</option>
          <option value="other">一般双边持续条款</option>
        </select>
      </div>
      <div class="calc-row"><label><span>距离约束期到期剩余年数 (0 = 已到期免费撤约)</span><span id="c3-rem-v">剩余 8 年</span></label><input id="c3-rem" type="range" min="0" max="25" value="8"></div>
      <div id="c3-out" class="calc-result"></div>
    </div>

    <div class="calc-card">
      <h3>④ 1.15.3 海战命中率 &amp; 护航屏蔽计算器</h3>
      <div class="calc-row"><label><span>目标舰船航速 (Speed)</span><span id="c4-spd-v">18</span></label><input id="c4-spd" type="range" min="5" max="35" value="18"></div>
      <div class="calc-row"><label><span>目标舰船可见度 (Visibility，÷15 抵消航速)</span><span id="c4-vis-v">60</span></label><input id="c4-vis" type="range" min="10" max="150" step="5" value="60"></div>
      <div class="calc-row"><label><span>攻击方舰炮精度 (Accuracy，×5 抵消航速)</span><span id="c4-acc-v">3</span></label><input id="c4-acc" type="range" min="1" max="10" step="0.5" value="3"></div>
      <div class="calc-row"><label><span>我方舰队总护航值 (Screening)</span><span id="c4-scr-v">80</span></label><input id="c4-scr" type="range" min="0" max="200" step="5" value="80"></div>
      <div class="calc-row"><label><span>我方舰队总易损度 (Vulnerability)</span><span id="c4-vuln-v">100</span></label><input id="c4-vuln" type="range" min="10" max="200" step="5" value="100"></div>
      <div id="c4-out" class="calc-result"></div>
    </div>
  </div>
</div>

<div data-lab-panel="troubleshoot" hidden>
  <div class="filter-bar"><input id="ts-search" class="input-ctrl" type="search" placeholder="输入痛点关键词（如 童工、比例锁、补贴、意识形态、条约、99年、海军、战争支持度）…"></div>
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
  <p class="subtitle">全部词条直采自 Victoria 3 1.15.3 <code>common/game_concepts</code> 及官方简中/英文本地化，已自动清理嵌套宏标记。</p>
</section>
<div class="filter-bar">
  <input id="gloss-search" class="input-ctrl" type="search" placeholder="输入中文概念、English 或 concept_id（如 权威、受抚养、条约、海峡、杠杆）…">
  <span id="gloss-count" style="font-size:12.5px;color:var(--ink-muted)"></span>
</div>
<div id="gloss-grid" class="glossary-grid"></div>'''
    with open(os.path.join(DOCS_DIR, "glossary.html"), "w", encoding="utf-8") as f:
        f.write(wrap_page("双语百科词典", "Victoria 3 1.15.3 621条官方双语游戏概念百科词典", "glossary.html", "glossary", main_html, stats, scripts=("assets/glossary-data.js",)))


def main():
    treaty_articles = load_json("treaty_articles.json")
    pop_econ = load_json("pop_economy.json")
    ideo_igs = load_json("ideologies_igs.json")
    ledgers = load_json("ledgers.json")
    glossary = load_json("glossary.json")
    events_jes = load_json("events_jes.json")

    stats = {
        "jes": len(events_jes["jes"]),
        "events": len(events_jes["events"]),
        "decisions": len(events_jes["decisions"]),
        "events_total": len(events_jes["jes"]) + len(events_jes["events"]) + len(events_jes["decisions"]),
        "countries": len(events_jes["countries"]),
        "glossary": len(glossary),
    }

    compile_assets(treaty_articles, pop_econ, ideo_igs, ledgers, glossary, events_jes)
    build_index(stats)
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
    print(f"SITE BUILD COMPLETE -> {DOCS_DIR} (10 chapters + 7 interactive hub pages)")


if __name__ == "__main__":
    main()
