(() => {
  "use strict";
  const esc = (s) => (window.vic3EscapeHtml ? window.vic3EscapeHtml(s) : String(s ?? ""));
  const expandGroups = (q) =>
    window.vic3ExpandTermGroups ? window.vic3ExpandTermGroups(q) : String(q || "").trim().toLowerCase().split(/\s+/).filter(Boolean).map((t) => [t]);

  const ledgerCache = {};
  const scriptPromises = {};
  window.__VIC3_LEDGER_REGISTER__ = (id, rows) => {
    ledgerCache[id] = rows || [];
  };

  function loadScriptOnce(src) {
    if (scriptPromises[src]) return scriptPromises[src];
    scriptPromises[src] = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src;
      s.async = true;
      s.onload = () => resolve();
      s.onerror = () => reject(new Error("Failed to load " + src));
      document.head.appendChild(s);
    });
    return scriptPromises[src];
  }

  function sortRows(rows, key, dir, isNumeric) {
    const mult = dir === "desc" ? -1 : 1;
    return [...rows].sort((a, b) => {
      const va = typeof key === "function" ? key(a) : a[key];
      const vb = typeof key === "function" ? key(b) : b[key];
      if (isNumeric) {
        const na = parseFloat(String(va ?? "").replace(/[^0-9.\-]/g, ""));
        const nb = parseFloat(String(vb ?? "").replace(/[^0-9.\-]/g, ""));
        const fa = Number.isFinite(na) ? na : -Infinity;
        const fb = Number.isFinite(nb) ? nb : -Infinity;
        if (fa !== fb) return (fa - fb) * mult;
      }
      return String(va ?? "").localeCompare(String(vb ?? ""), "zh-Hans-CN", { numeric: true }) * mult;
    });
  }

  function renderMdLinks(text) {
    return esc(text).replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" style="color:var(--accent-1);font-weight:600">$1</a>');
  }

  // ============================================================
  // 0. 1.15.3 CLOSED-LOOP ECON MODEL & PRESTIGE GOODS (econ-model.html)
  // ============================================================
  function initEconModel() {
    const data = window.__VIC3_ECON_MODEL__;
    if (!data) return;

    function activateTab(tgt, pushHash = true) {
      const valid = ["theory", "buildings", "prestige", "needs"].includes(tgt) ? tgt : "theory";
      document.querySelectorAll("[data-econ-tab]").forEach((b) => b.classList.toggle("active", b.getAttribute("data-econ-tab") === valid));
      document.querySelectorAll("[data-econ-panel]").forEach((p) => (p.hidden = p.getAttribute("data-econ-panel") !== valid));
      if (pushHash) history.replaceState(null, "", "#" + valid);
    }
    document.querySelectorAll("[data-econ-tab]").forEach((b) => b.addEventListener("click", () => activateTab(b.getAttribute("data-econ-tab"))));
    document.querySelectorAll("[data-econ-jump]").forEach((b) =>
      b.addEventListener("click", () => {
        activateTab(b.getAttribute("data-econ-jump"));
        window.scrollTo({ top: 0, behavior: "smooth" });
      })
    );
    window.addEventListener("hashchange", () => {
      const h = location.hash.replace(/^#/, "");
      if (h) activateTab(h, false);
    });
    const initH = location.hash.replace(/^#/, "");
    if (initH) activateTab(initH, false);

    // --- Tab 1: 61 Building Chains ---
    const modeSel = document.getElementById("em-mode");
    const tierSel = document.getElementById("em-tier");
    const searchEl = document.getElementById("em-search");
    const countEl = document.getElementById("em-b-count");
    const bTbody = document.getElementById("em-b-tbody");
    let bSortKey = "cl_val";
    let bSortDir = "desc";

    const TIER_ORD = { "夯 (T0)": 0, "顶级 (T1)": 1, "人上人 (T2)": 2, "NPC (T3)": 3, "拉完了 (T4)": 4, "资源建筑": 5 };
    const RES_LABELS = [
      ["oil", "油"],
      ["iron", "铁"],
      ["coal", "煤"],
      ["lead", "铅"],
      ["sulfur", "硫"],
      ["rubber", "胶"],
      ["wood", "木"],
      ["copper", "铜(1.15)"],
    ];

    function tierBadge(t) {
      const cls = t.includes("T0") ? "ok" : t.includes("T1") ? "je" : t.includes("T4") ? "locked" : "";
      return `<span class="tag-pill ${cls}">${esc(t)}</span>`;
    }

    function renderBuildings() {
      if (!bTbody) return;
      const mode = modeSel?.value || "late_kpy";
      const tf = tierSel?.value || "all";
      const groups = expandGroups(searchEl?.value || "");

      const enriched = data.buildings.map((r) => {
        const cl_val = mode === "oilfree" ? r.cl_gdp_oilfree : mode === "base_1x" ? r.cl_gdp_1x : r.cl_gdp;
        return { ...r, cl_val };
      });
      // Compute rank in current mode
      const rankedByVal = [...enriched].sort((a, b) => b.cl_val - a.cl_val);
      const rankMap = new Map(rankedByVal.map((r, i) => [r.label, i + 1]));
      enriched.forEach((r) => (r.rank = rankMap.get(r.label)));

      let rows = enriched.filter((r) => {
        if (tf !== "all" && r.tier !== tf) return false;
        if (!groups.length) return true;
        const hay = `${r.label} ${r.bid} ${r.main_good} ${r.tier}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });

      const numCols = new Set(["rank", "cl_val", "direct_gdp", "roi_100c", "cost_c", "wf"]);
      if (bSortKey === "tier") {
        rows = sortRows(rows, (r) => TIER_ORD[r.tier] ?? 9, bSortDir, true);
      } else {
        rows = sortRows(rows, bSortKey, bSortDir, numCols.has(bSortKey));
      }

      if (countEl) countEl.textContent = `显示 ${rows.length} / 共 ${data.buildings.length} 条产业链`;
      document.querySelectorAll("th[data-em-sort]").forEach((th) => {
        th.classList.remove("sort-asc", "sort-desc");
        if (th.getAttribute("data-em-sort") === bSortKey) th.classList.add(`sort-${bSortDir}`);
      });

      bTbody.innerHTML = rows
        .map((r, idx) => {
          const resPills = RES_LABELS.map(([k, zh]) => {
            const v = mode === "oilfree" && k === "oil" ? r.oil_of : mode === "oilfree" && k === "copper" ? r.copper_of : r.res?.[k] || 0;
            if (v < 0.03) return "";
            const style = k === "copper" ? ' style="border:1px solid #b06c1d;color:#b06c1d;font-weight:700"' : k === "oil" && v >= 0.3 ? ' style="border:1px solid #9b2c3d;color:#9b2c3d"' : "";
            return `<span class="tag-pill"${style}>${zh} ${v.toFixed(2)}</span>`;
          })
            .filter(Boolean)
            .join(" ");
          return `<tr class="row-expandable" data-bidx="${idx}">
            <td class="num">${r.rank}</td>
            <td><span class="row-toggle-mark">▸</span><strong>${esc(r.label)}</strong><div style="font-size:11px;color:var(--ink-muted)"><code>${esc(r.bid)}</code></div></td>
            <td>${tierBadge(r.tier)}</td>
            <td class="num"><strong>£${r.cl_val.toFixed(2)}</strong></td>
            <td class="num">£${r.direct_gdp.toFixed(2)}</td>
            <td class="num">£${r.roi_100c.toLocaleString()}</td>
            <td class="num">${r.cost_c}</td>
            <td class="num">${r.wf.toLocaleString()}</td>
            <td>${resPills || "<span style='color:var(--ink-muted)'>极低矿耗</span>"}</td>
          </tr>`;
        })
        .join("");

      bTbody.querySelectorAll("tr.row-expandable").forEach((tr) => {
        tr.addEventListener("click", () => {
          const next = tr.nextElementSibling;
          const mark = tr.querySelector(".row-toggle-mark");
          if (next && next.classList.contains("detail-row")) {
            next.remove();
            if (mark) mark.textContent = "▸";
            return;
          }
          const r = rows[parseInt(tr.getAttribute("data-bidx"), 10)];
          const resStr = RES_LABELS.map(([k, zh]) => `${zh}: <strong>${(r.res?.[k] || 0).toFixed(3)}</strong>`).join(" ｜ ");
          const dr = document.createElement("tr");
          dr.className = "detail-row";
          dr.innerHTML = `<td colspan="9"><dl class="detail-dl">
            <div><dt>三套实机模式闭环人均 GDP 对比</dt><dd>满电满化 (late_kpy): <strong>£${r.cl_gdp.toFixed(2)}</strong><br>后期无油替代 (oilfree): <strong>£${r.cl_gdp_oilfree.toFixed(2)}</strong><br>基准 1.0× (base_1x): <strong>£${r.cl_gdp_1x.toFixed(2)}</strong> ｜ 面板直接人均: £${r.direct_gdp.toFixed(2)}</dd></div>
            <div><dt>建力效率与无油矿耗迁移</dt><dd>单级建造点: <code>${r.cost_c}</code> · 建力年回报: <strong>£${r.roi_100c.toLocaleString()} / 100CP·年</strong><br>无油替代下每万人耗油 <code>${r.oil_of.toFixed(3)}</code> / 耗铜 <code>${r.copper_of.toFixed(3)}</code><br><a href="ledgers.html?row=${encodeURIComponent(r.bid)}#buildings" class="btn-pill" style="margin-top:6px;display:inline-block">在 18 大速查表中查看该建筑源码 →</a></dd></div>
            <div class="full-span"><dt>满电满化每万人闭环 8 大稀缺资源耗用</dt><dd>${resStr}</dd></div>
          </dl></td>`;
          tr.after(dr);
          if (mark) mark.textContent = "▾";
        });
      });
    }

    document.querySelectorAll("th[data-em-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const k = th.getAttribute("data-em-sort");
        if (bSortKey === k) bSortDir = bSortDir === "asc" ? "desc" : "asc";
        else {
          bSortKey = k;
          bSortDir = k === "rank" || k === "tier" || k === "label" ? "asc" : "desc";
        }
        renderBuildings();
      });
    });
    modeSel?.addEventListener("change", renderBuildings);
    tierSel?.addEventListener("change", renderBuildings);
    searchEl?.addEventListener("input", renderBuildings);
    renderBuildings();

    // --- Tab 2: 41 Prestige Good Categories ---
    const pTierSel = document.getElementById("em-p-tier");
    const pTrackSel = document.getElementById("em-p-track");
    const pSearchEl = document.getElementById("em-p-search");
    const pCountEl = document.getElementById("em-p-count");
    const pTbody = document.getElementById("em-p-tbody");
    let pSortKey = "tier";
    let pSortDir = "asc";

    function renderPrestige() {
      if (!pTbody) return;
      const tf = pTierSel?.value || "all";
      const trk = pTrackSel?.value || "all";
      const groups = expandGroups(pSearchEl?.value || "");

      let rows = data.prestige_goods.map((p) => ({ ...p, vcount: (p.variants || []).length })).filter((p) => {
        if (tf !== "all" && p.tier !== tf) return false;
        if (trk === "industrial" && !(p.down_count > 0)) return false;
        if (trk === "consumer" && !(p.hijack && p.hijack.length > 0)) return false;
        if (trk === "both" && !(p.down_count > 0 && p.hijack && p.hijack.length > 0)) return false;
        if (!groups.length) return true;
        const hay = `${p.zh} ${p.base_good} ${p.tier} ${p.reason} ${(p.variants || []).join(" ")} ${(p.companies || []).join(" ")}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });

      if (pSortKey === "tier") {
        rows = sortRows(rows, (r) => (TIER_ORD[r.tier] ?? 9) * 1000 - r.cl_gdp, pSortDir, true);
      } else {
        rows = sortRows(rows, pSortKey, pSortDir, ["cl_gdp", "down_count", "vcount"].includes(pSortKey));
      }

      if (pCountEl) pCountEl.textContent = `显示 ${rows.length} / 共 ${data.prestige_goods.length} 类名贵商品`;
      document.querySelectorAll("th[data-ep-sort]").forEach((th) => {
        th.classList.remove("sort-asc", "sort-desc");
        if (th.getAttribute("data-ep-sort") === pSortKey) th.classList.add(`sort-${pSortDir}`);
      });

      pTbody.innerHTML = rows
        .map((p, idx) => {
          const hj = (p.hijack || []).map((h) => `<span class="tag-pill ${h.includes("+") ? "ok" : "locked"}">${esc(h)}</span>`).join(" ");
          const td = (p.top_down || []).slice(0, 2).map((d) => `<span class="tag-pill">${esc(d)}</span>`).join(" ");
          return `<tr class="row-expandable" data-pidx="${idx}">
            <td>${tierBadge(p.tier)}</td>
            <td><span class="row-toggle-mark">▸</span><strong>${esc(p.zh)}</strong><div style="font-size:11px;color:var(--ink-muted)"><code>${esc(p.base_good)}</code> · £${p.price}</div></td>
            <td class="num">£${p.cl_gdp.toFixed(1)}</td>
            <td class="num">${p.down_count} 建筑</td>
            <td>${hj || td || "<span style='color:var(--ink-muted)'>—</span>"}</td>
            <td class="num">${p.vcount} 种</td>
            <td style="font-size:12.5px">${esc(p.reason)}</td>
          </tr>`;
        })
        .join("");

      pTbody.querySelectorAll("tr.row-expandable").forEach((tr) => {
        tr.addEventListener("click", () => {
          const next = tr.nextElementSibling;
          const mark = tr.querySelector(".row-toggle-mark");
          if (next && next.classList.contains("detail-row")) {
            next.remove();
            if (mark) mark.textContent = "▸";
            return;
          }
          const p = rows[parseInt(tr.getAttribute("data-pidx"), 10)];
          const dr = document.createElement("tr");
          dr.className = "detail-row";
          dr.innerHTML = `<td colspan="7"><dl class="detail-dl">
            <div><dt>1.15.3 具体名贵变体 (${p.vcount})</dt><dd>${(p.variants || []).map((v) => `<span class="tag-pill je">${esc(v)}</span>`).join(" ") || "—"}</dd></div>
            <div><dt>主要产出的公司</dt><dd>${(p.companies || []).map((c) => `<span class="tag-pill">${esc(c)}</span>`).join(" ") || "通用/事件"}<br><span style="font-size:12px;color:var(--ink-muted)">版本演变：${esc(p.trend)}</span></dd></div>
            <div><dt>核心工业下游吞吐增益</dt><dd>${(p.top_down || []).join(" ｜ ") || "无工业投入下游"}</dd></div>
            <div><dt>消费需求包替代净值 Δ</dt><dd>${(p.hijack || []).join(" ｜ ") || "无消费包替代竞争"}</dd></div>
          </dl></td>`;
          tr.after(dr);
          if (mark) mark.textContent = "▾";
        });
      });
    }

    document.querySelectorAll("th[data-ep-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const k = th.getAttribute("data-ep-sort");
        if (pSortKey === k) pSortDir = pSortDir === "asc" ? "desc" : "asc";
        else {
          pSortKey = k;
          pSortDir = k === "tier" || k === "zh" ? "asc" : "desc";
        }
        renderPrestige();
      });
    });
    pTierSel?.addEventListener("change", renderPrestige);
    pTrackSel?.addEventListener("change", renderPrestige);
    pSearchEl?.addEventListener("input", renderPrestige);
    renderPrestige();

    // --- Tab 3: 13 Need Substitution Groups ---
    const nTbody = document.getElementById("em-n-tbody");
    if (nTbody && data.need_groups) {
      nTbody.innerHTML = data.need_groups
        .map((ng) => {
          const pills = (ng.items || [])
            .map((it) => {
              const cls = it.delta >= 5 ? "ok" : it.delta <= -5 ? "locked" : "";
              return `<span class="tag-pill ${cls}">${esc(it.zh)} £${it.cl_gdp} (权${it.weight}/上限${Math.round(it.max_share * 100)}%, Δ${it.delta >= 0 ? "+" : ""}${it.delta})</span>`;
            })
            .join(" ");
          return `<tr>
            <td><strong>${esc(ng.zh)}</strong><div style="font-size:11px;color:var(--ink-muted)"><code>${esc(ng.id)}</code></div></td>
            <td><span class="pos">${esc(ng.best)}</span></td>
            <td><span class="neg">${esc(ng.worst)}</span></td>
            <td>${pills}</td>
          </tr>`;
        })
        .join("");
    }
  }

  // ============================================================
  // 1. LEDGERS PAGE (18 Structured Tables with Deep-Link & Drawer)
  // ============================================================
  function initLedgers() {
    const tabsEl = document.getElementById("ledger-tabs");
    const searchEl = document.getElementById("ledger-search");
    const subEl = document.getElementById("ledger-subfilter");
    const countEl = document.getElementById("ledger-count");
    const thead = document.getElementById("ledger-thead");
    const tbody = document.getElementById("ledger-tbody");
    const pagerEl = document.getElementById("ledger-pager");
    if (!tabsEl || !thead || !tbody) return;

    const GROUPS = [
      {
        label: "核心专题",
        tabs: [
          { id: "treaty_articles", label: "★ 外交条约条款 (36)", subKey: "kind", cols: [
            { k: "zh", t: "条款名称" }, { k: "kind", t: "方向" }, { k: "cost", t: "影响力", num: true },
            { k: "reneg_lbl", t: "可续签修改" }, { k: "cap_lbl", t: "叠加上限" }, { k: "factors_brief", t: "核心意愿分项（点击展开全脚本）" }
          ]},
          { id: "character_ideologies", label: "★ 人物意识形态 (48)", subKey: "file", cols: [
            { k: "zh", t: "意识形态" }, { k: "base_weight", t: "基础权", num: true },
            { k: "valid_igs_s", t: "默认关联 IG" }, { k: "req_techs_s", t: "前置/条件科技" }, { k: "stances", t: "法律立场摘要（点击展开全权重）" }
          ]},
          { id: "pop_types", label: "★ 人口职业收支 (15)", subKey: "paid_lbl", cols: [
            { k: "zh", t: "职业" }, { k: "wage_weight", t: "工资权重", num: true }, { k: "dependent_wage", t: "受抚养年薪(£)", num: true },
            { k: "working_adult_ratio", t: "劳动力比", num: true }, { k: "start_sol", t: "起始SoL", num: true },
            { k: "consumption_mult", t: "消费倍率", num: true }, { k: "qualifications_desc", t: "晋升资格说明" }
          ]},
          { id: "prestige_goods", label: "★ 名贵商品全表 (76)", subKey: "base_good", cols: [
            { k: "zh", t: "名贵商品" }, { k: "base_good", t: "基础商品" }, { k: "base_price", t: "基准价(£)", num: true },
            { k: "prestige_bonus", t: "威望加成", num: true }, { k: "companies", t: "产出公司" }
          ]},
        ],
      },
      {
        label: "经济与建筑",
        tabs: [
          { id: "goods", label: "商品基准价 (54)", subKey: "category_zh", cols: [
            { k: "zh", t: "商品" }, { k: "category_zh", t: "分类" }, { k: "cost", t: "基准价(£)", num: true },
            { k: "traded_quantity", t: "基础贸易量", num: true }, { k: "prestige_factor", t: "威望系数", num: true },
            { k: "consumption_tax_cost", t: "消费税权威", num: true }, { k: "convoy_mult", t: "运力倍率", num: true }
          ]},
          { id: "buildings", label: "建筑全表 (122)", subKey: "group", cols: [
            { k: "zh", t: "建筑名称" }, { k: "group", t: "建筑组" }, { k: "construction", t: "建造点", num: true },
            { k: "ownership", t: "所有权" }, { k: "techs", t: "解锁科技" }, { k: "pmgs", t: "生产方式组" }
          ]},
          { id: "production_methods", label: "生产方式 PM (450)", subKey: "file", cols: [
            { k: "zh", t: "生产方式" }, { k: "file", t: "类别文件" }, { k: "techs", t: "解锁科技" },
            { k: "inputs", t: "投入商品" }, { k: "outputs", t: "产出商品" }, { k: "employment", t: "雇佣岗位" }, { k: "effects", t: "建筑/州/国修正与污染" }
          ]},
          { id: "company_types", label: "公司与繁荣 (231)", subKey: "category", cols: [
            { k: "zh", t: "公司名称" }, { k: "category", t: "类型" }, { k: "buildings", t: "核心行业" },
            { k: "prestige_goods", t: "名贵商品" }, { k: "prosperity_modifier", t: "100繁荣度全国奖励" }
          ]},
        ],
      },
      {
        label: "政治与科技",
        tabs: [
          { id: "laws", label: "法律全表 (148)", subKey: "group", cols: [
            { k: "zh", t: "法律名称" }, { k: "group", t: "法律组" }, { k: "progressiveness", t: "进步度", num: true },
            { k: "institution", t: "关联机构" }, { k: "techs", t: "前置科技" }, { k: "modifier", t: "直接效果（点击查机构修正）" }
          ]},
          { id: "technologies", label: "科技树 (179)", subKey: "category", cols: [
            { k: "zh", t: "科技名称" }, { k: "category", t: "领域" }, { k: "era", t: "时代", num: true },
            { k: "prereqs", t: "前置科技" }, { k: "unlocks", t: "1.15.3 精确解锁内容" }, { k: "modifier", t: "主要修正" }
          ]},
          { id: "interest_groups", label: "利益集团 (8)", subKey: "", cols: [
            { k: "zh", t: "利益集团" }, { k: "ideologies_s", t: "固有意识形态" },
            { k: "char_ideos_s", t: "默认人物意识形态池" }, { k: "traits_s", t: "三大集团特质" }
          ]},
          { id: "political_movements", label: "政治运动 (41)", subKey: "category", cols: [
            { k: "zh", t: "政治运动" }, { k: "category", t: "分类" }, { k: "ideology", t: "运动意识形态" },
            { k: "char_ideologies", t: "施压催生的人物意识形态 (+1000)" }, { k: "min_support", t: "创建支持门槛" }
          ]},
          { id: "decrees", label: "州法令 (18)", subKey: "", cols: [
            { k: "zh", t: "法令" }, { k: "cost", t: "权威消耗", num: true }, { k: "techs", t: "解锁科技" }, { k: "modifier", t: "修正效果" }
          ]},
        ],
      },
      {
        label: "外交、军事与特质",
        tabs: [
          { id: "power_bloc_principles", label: "集团原则 (69)", subKey: "level", cols: [
            { k: "zh", t: "原则名称" }, { k: "level", t: "等级", num: true }, { k: "effects", t: "领袖 / 全员效果" }
          ]},
          { id: "diplomatic_actions", label: "外交行动 (57)", subKey: "requires_approval", cols: [
            { k: "zh", t: "外交行动" }, { k: "requires_approval", t: "需批准" }, { k: "cost", t: "影响力", num: true }, { k: "desc", t: "说明" }
          ]},
          { id: "military_units", label: "陆军与1.15舰船 (41)", subKey: "kind", cols: [
            { k: "zh", t: "单位/舰型" }, { k: "kind", t: "类型" }, { k: "group", t: "分组" },
            { k: "techs", t: "解锁科技" }, { k: "stats", t: "战斗/舰船参数" }, { k: "upkeep", t: "维护/船员" }
          ]},
          { id: "state_traits", label: "州特质 (243)", subKey: "", cols: [
            { k: "zh", t: "州特质" }, { k: "en", t: "English" }, { k: "modifier", t: "效果修正" }
          ]},
          { id: "character_traits", label: "人物特质 (127)", subKey: "type", cols: [
            { k: "zh", t: "特质" }, { k: "type", t: "类别" }, { k: "value", t: "分值", num: true }, { k: "modifier", t: "修正效果" }
          ]},
        ],
      },
    ];

    const ALL_TABS = GROUPS.flatMap((g) => g.tabs);
    let curTab = ALL_TABS[0];
    let sortKey = null;
    let sortDir = "asc";
    let page = 1;
    let pendingRowId = new URLSearchParams(location.search).get("row") || "";
    const PAGE_SIZE = 60;

    tabsEl.innerHTML = GROUPS.map(
      (g) => `<div class="tab-group-row"><span class="tab-group-label">${esc(g.label)}</span>${g.tabs
        .map((t) => `<button type="button" class="tab-btn" data-tab="${esc(t.id)}">${esc(t.label)}</button>`)
        .join("")}</div>`
    ).join("");

    function renderDetailHtml(tabId, row) {
      if (tabId === "treaty_articles") {
        const inhList = (row.inherent_factors || [])
          .map((f) => `<li><code>${esc(f.op)}</code> <strong>${esc(f.desc_zh)}</strong>：<code>${esc(f.detail)}</code></li>`)
          .join("");
        const ctxList = (row.contextual_factors || [])
          .map((f) => `<li><code>${esc(f.op)}</code> <strong>${esc(f.desc_zh)}</strong>：<code>${esc(f.detail)}</code></li>`)
          .join("");
        return `<dl class="detail-dl">
          <div><dt>基础元数据</dt><dd>ID: <code>${esc(row.id)}</code> · 英文: ${esc(row.en)}<br>维护支付方: <code>${esc(row.maintenance_paid_by || "双方")}</code> · 所需输入: <code>${esc((row.required_inputs || []).join(", ") || "无")}</code><br>解锁科技: ${esc((row.unlocked_by_technologies || []).join("、") || "开局")}</dd></div>
          <div><dt>续签 / 违约 / 标记</dt><dd>可续签修改: <strong>${row.can_be_renegotiated ? "是" : "否（续签时锁死！）"}</strong> · 一次性条款: <strong>${row.is_one_time ? "是" : "否"}</strong><br>支持海军威胁: ${row.naval_threat ? "是" : "否"} · 不履约后果: ${esc(row.non_fulfillment)}<br>撕毁/退出惩罚: ${esc(row.break_notes)}<br>条款修正: ${esc(row.modifiers)}</dd></div>
          <div class="full-span"><dt>固有接受度分项 (inherent_accept_score)</dt><dd>${inhList ? `<ul style="margin:4px 0;padding-left:18px">${inhList}</ul>` : "无固定分项"}</dd></div>
          ${ctxList ? `<div class="full-span"><dt>上下文/约束期接受度分项 (contextual_accept_score)</dt><dd><ul style="margin:4px 0;padding-left:18px">${ctxList}</ul></dd></div>` : ""}
          ${row.inherent_raw ? `<div class="full-span"><dt>1.15.3 原始脚本（inherent_accept_score）</dt><dd><pre class="script-pre">${esc(row.inherent_raw)}</pre></dd></div>` : ""}
          ${row.contextual_raw ? `<div class="full-span"><dt>1.15.3 原始脚本（contextual_accept_score）</dt><dd><pre class="script-pre">${esc(row.contextual_raw)}</pre></dd></div>` : ""}
        </dl>`;
      }
      if (tabId === "character_ideologies") {
        const fl = (row.ig_factors || [])
          .map((f) => `<li><code>${esc(f.op)}</code> <strong>${esc(f.desc_zh)}</strong>：<code>${esc(f.detail)}</code></li>`)
          .join("");
        return `<dl class="detail-dl">
          <div><dt>身份与触发</dt><dd>ID: <code>${esc(row.id)}</code> · 英文: ${esc(row.en)}<br>关联 IG 池: ${esc(row.valid_igs_s || "运动/触发型")}<br>科技条件: ${esc(row.req_techs_s || "无")}</dd></div>
          <div><dt>顺逆法律动态加减权 (ideology_values)</dt><dd><strong>已实行则减权 (Favoured)</strong>：${esc((row.favoured_laws || []).join("、") || "无")}<br><strong>已实行则加权 (Disfavoured)</strong>：${esc((row.disfavoured_laws || []).join("、") || "无")}</dd></div>
          <div class="full-span"><dt>全部法律立场</dt><dd>${esc(row.stances || "—")}</dd></div>
          ${fl ? `<div class="full-span"><dt>IG 领袖权重解析</dt><dd><ul style="margin:4px 0;padding-left:18px">${fl}</ul></dd></div>` : ""}
          ${row.ig_weight_raw ? `<div class="full-span"><dt>1.15.3 原始脚本（interest_group_leader_weight）</dt><dd><pre class="script-pre">${esc(row.ig_weight_raw)}</pre></dd></div>` : ""}
        </dl>`;
      }
      const pairs = Object.entries(row).filter(([k, v]) => !k.endsWith("_raw") && v !== null && v !== "" && !(Array.isArray(v) && !v.length));
      return `<dl class="detail-dl">${pairs
        .map(([k, v]) => {
          const valStr = Array.isArray(v) ? v.join("、") : typeof v === "object" ? JSON.stringify(v) : String(v);
          const fullCls = valStr.length > 90 ? ' class="full-span"' : "";
          return `<div${fullCls}><dt>${esc(k)}</dt><dd>${esc(valStr)}</dd></div>`;
        })
        .join("")}</dl>`;
    }

    function renderTable() {
      const rawRows = ledgerCache[curTab.id] || [];
      const groups = expandGroups(searchEl.value || "");
      const sf = subEl.value || "all";

      let rows = rawRows.filter((r) => {
        if (sf !== "all" && curTab.subKey && String(r[curTab.subKey] ?? "") !== sf) return false;
        if (!groups.length) return true;
        const hay = Object.values(r)
          .map((v) => (Array.isArray(v) ? v.join(" ") : typeof v === "string" || typeof v === "number" ? String(v) : ""))
          .join(" ")
          .toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });

      if (sortKey) {
        const colDef = curTab.cols.find((c) => c.k === sortKey);
        rows = sortRows(rows, sortKey, sortDir, !!(colDef && colDef.num));
      }

      // If deep-linked via ?row=<id>, jump to the page containing it!
      let targetIdxInRows = -1;
      if (pendingRowId) {
        targetIdxInRows = rows.findIndex((r) => String(r.id) === pendingRowId);
        if (targetIdxInRows >= 0) {
          page = Math.floor(targetIdxInRows / PAGE_SIZE) + 1;
        }
      }

      const total = rows.length;
      const maxPage = Math.max(1, Math.ceil(total / PAGE_SIZE));
      if (page > maxPage) page = maxPage;
      const startOffset = (page - 1) * PAGE_SIZE;
      const slice = rows.slice(startOffset, startOffset + PAGE_SIZE);
      countEl.textContent = `显示 ${slice.length} / 共 ${total} 条`;

      thead.innerHTML =
        "<tr>" +
        curTab.cols
          .map((c) => {
            const cls = sortKey === c.k ? `sortable sort-${sortDir}` : "sortable";
            return `<th class="${cls}" data-sort="${esc(c.k)}">${esc(c.t)}</th>`;
          })
          .join("") +
        "</tr>";

      thead.querySelectorAll("th[data-sort]").forEach((th) => {
        th.addEventListener("click", () => {
          const k = th.getAttribute("data-sort");
          if (sortKey === k) sortDir = sortDir === "asc" ? "desc" : "asc";
          else {
            sortKey = k;
            sortDir = "asc";
          }
          renderTable();
        });
      });

      if (!slice.length) {
        tbody.innerHTML = `<tr><td colspan="${curTab.cols.length}" style="text-align:center;padding:24px;color:var(--ink-muted)">无匹配条目</td></tr>`;
        pagerEl.hidden = true;
        return;
      }

      tbody.innerHTML = slice
        .map((r, idx) => {
          const tds = curTab.cols
            .map((c, ci) => {
              let val = r[c.k] ?? "—";
              if (ci === 0) {
                const sub = r.en && r.en !== r.zh ? `<div style="font-size:11.5px;color:var(--ink-muted)">${esc(r.en)}</div>` : "";
                return `<td><span class="row-toggle-mark">▸</span><strong>${esc(val)}</strong>${sub}</td>`;
              }
              return `<td class="${c.num ? "num" : ""}">${esc(val)}</td>`;
            })
            .join("");
          return `<tr class="row-expandable" data-ridx="${idx}" data-rid="${esc(r.id || "")}">${tds}</tr>`;
        })
        .join("");

      function toggleRow(tr) {
        const next = tr.nextElementSibling;
        const mark = tr.querySelector(".row-toggle-mark");
        if (next && next.classList.contains("detail-row")) {
          next.remove();
          if (mark) mark.textContent = "▸";
          return;
        }
        const r = slice[parseInt(tr.getAttribute("data-ridx"), 10)];
        const dr = document.createElement("tr");
        dr.className = "detail-row";
        dr.innerHTML = `<td colspan="${curTab.cols.length}">${renderDetailHtml(curTab.id, r)}</td>`;
        tr.after(dr);
        if (mark) mark.textContent = "▾";
      }

      tbody.querySelectorAll("tr.row-expandable").forEach((tr) => tr.addEventListener("click", () => toggleRow(tr)));

      if (pendingRowId && targetIdxInRows >= 0) {
        const matchedTr = tbody.querySelector(`tr[data-rid="${CSS.escape(pendingRowId)}"]`);
        pendingRowId = "";
        if (matchedTr) {
          matchedTr.style.outline = "2px solid var(--accent-2)";
          toggleRow(matchedTr);
          setTimeout(() => matchedTr.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
        }
      }

      if (maxPage > 1) {
        pagerEl.hidden = false;
        pagerEl.innerHTML = `
          <span>第 ${page} / ${maxPage} 页（共 ${total} 条）</span>
          <div style="display:flex;gap:8px">
            <button type="button" class="btn-pill" id="pg-prev" ${page <= 1 ? "disabled" : ""}>← 上一页</button>
            <button type="button" class="btn-pill" id="pg-next" ${page >= maxPage ? "disabled" : ""}>下一页 →</button>
          </div>`;
        pagerEl.querySelector("#pg-prev")?.addEventListener("click", () => { page--; renderTable(); });
        pagerEl.querySelector("#pg-next")?.addEventListener("click", () => { page++; renderTable(); });
      } else {
        pagerEl.hidden = true;
      }
    }

    async function switchTab(tabId, updateUrl = true) {
      const found = ALL_TABS.find((t) => t.id === tabId) || ALL_TABS[0];
      curTab = found;
      sortKey = null;
      page = 1;
      tabsEl.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-tab") === curTab.id));
      if (updateUrl) history.replaceState(null, "", (pendingRowId ? `?row=${encodeURIComponent(pendingRowId)}` : location.pathname.split("/").pop()) + "#" + curTab.id);

      if (!ledgerCache[curTab.id]) {
        tbody.innerHTML = `<tr><td colspan="${curTab.cols.length}" style="text-align:center;padding:24px;color:var(--ink-muted)">正在加载分片数据…</td></tr>`;
        await loadScriptOnce(`assets/ledgers/${curTab.id}.js?v=20261226c`);
      }

      const rawRows = ledgerCache[curTab.id] || [];
      if (curTab.subKey) {
        const vals = Array.from(new Set(rawRows.map((r) => String(r[curTab.subKey] ?? "")).filter(Boolean))).sort();
        subEl.hidden = false;
        subEl.innerHTML = `<option value="all">全部分类 (${vals.length})</option>` + vals.map((v) => `<option value="${esc(v)}">${esc(v)}</option>`).join("");
      } else {
        subEl.hidden = true;
        subEl.innerHTML = `<option value="all">全部</option>`;
      }
      renderTable();
    }

    tabsEl.querySelectorAll(".tab-btn").forEach((b) =>
      b.addEventListener("click", () => {
        pendingRowId = "";
        switchTab(b.getAttribute("data-tab"));
      })
    );
    searchEl.addEventListener("input", () => { page = 1; renderTable(); });
    subEl.addEventListener("change", () => { page = 1; renderTable(); });
    window.addEventListener("hashchange", () => {
      const h = location.hash.replace(/^#/, "");
      if (h && h !== curTab.id && ALL_TABS.some((t) => t.id === h)) switchTab(h, false);
    });

    const initHash = location.hash.replace(/^#/, "");
    switchTab(initHash || ALL_TABS[0].id, false);
  }

  // ============================================================
  // 2. EVENT & JOURNAL ENTRY RELATIONSHIP VIEWER (events.html!)
  // ============================================================
  function initEventsViewer() {
    const listEl = document.getElementById("ev-list");
    const inspEl = document.getElementById("ev-inspector");
    const searchEl = document.getElementById("ev-search");
    const scopeSel = document.getElementById("ev-scope");
    const ctrySel = document.getElementById("ev-country");
    const kindSel = document.getElementById("ev-kind");
    const linkedOnlyEl = document.getElementById("ev-linked-only");
    const countEl = document.getElementById("ev-count");
    const chipsEl = document.getElementById("ev-country-chips");
    const pagerEl = document.getElementById("ev-pager");
    if (!listEl || !inspEl) return;

    const data = window.__VIC3_EVENTS_JES__;
    if (!data) return;

    const ctryNameMap = new Map(data.countries.map((c) => [c.tag, `${c.zh}(${c.tag})`]));

    const allItems = [
      ...data.jes.map((x) => ({ ...x, _key: "je:" + x.id })),
      ...data.events.map((x) => ({ ...x, _key: "event:" + x.id })),
      ...data.decisions.map((x) => ({ ...x, _key: "decision:" + x.id })),
    ];
    const itemByKey = new Map(allItems.map((x) => [x._key, x]));

    const FEATURED = ["USA", "GBR", "FRA", "PRU", "RUS", "AUS", "TUR", "CHI", "JAP", "SPA", "BRZ", "BIC", "ITA", "SWE", "EGY", "PER", "CUB"];
    ctrySel.innerHTML =
      `<option value="ALL">全部国家与通用 (${allItems.length} 条)</option>` +
      `<option value="GENERIC">仅通用 / 未绑定特定国家</option>` +
      data.countries
        .map((c) => `<option value="${esc(c.tag)}">${esc(c.zh)} (${esc(c.tag)}) · ${c.je}日志 / ${c.event}事件 / ${c.decision}决议</option>`)
        .join("");

    chipsEl.innerHTML =
      `<button type="button" class="country-chip active" data-ctry="ALL">全部</button>` +
      FEATURED.filter((t) => ctryNameMap.has(t))
        .map((t) => `<button type="button" class="country-chip" data-ctry="${esc(t)}">${esc(ctryNameMap.get(t))}</button>`)
        .join("");

    let activeKey = null;
    let evPage = 1;
    const EV_PAGE_SIZE = 50;
    const navHistory = [];

    function getLinkCount(it) {
      return (
        (it.events_in?.length || 0) +
        (it.jes_in?.length || 0) +
        (it.decisions_in?.length || 0) +
        (it.on_actions_in?.length || 0) +
        (it.events_out?.length || 0) +
        (it.jes_out?.length || 0) +
        (it.jes_checked?.length || 0)
      );
    }

    function getFullText(it) {
      if (it._fullHay) return it._fullHay;
      const parts = [it.zh, it.en, it.id, it.group, it.file, it.desc];
      const pushArr = (a) => {
        if (Array.isArray(a)) parts.push(a.join(" "));
        else if (typeof a === "string") parts.push(a);
      };
      pushArr(it.shown);
      pushArr(it.possible);
      pushArr(it.trigger);
      pushArr(it.immediate);
      pushArr(it.is_shown);
      pushArr(it.when_taken);
      (it.outcomes || []).forEach((o) => {
        parts.push(o.header);
        pushArr(o.trigger);
        pushArr(o.effect);
      });
      (it.options || []).forEach((o) => {
        parts.push(o.zh, o.en);
        pushArr(o.trigger);
        pushArr(o.effects);
      });
      it._fullHay = parts.filter(Boolean).join(" ").toLowerCase();
      return it._fullHay;
    }

    function selectCountry(tag) {
      ctrySel.value = tag;
      evPage = 1;
      chipsEl.querySelectorAll(".country-chip").forEach((b) => b.classList.toggle("active", b.getAttribute("data-ctry") === tag));
      renderList();
    }

    function openItem(key, pushHist = true) {
      const it = itemByKey.get(key);
      if (!it) return;
      if (pushHist && activeKey && activeKey !== key) {
        navHistory.push(activeKey);
        if (navHistory.length > 30) navHistory.shift();
      }
      activeKey = key;
      history.replaceState(null, "", "#" + encodeURIComponent(key));
      listEl.querySelectorAll(".ev-row").forEach((r) => r.classList.toggle("active", r.getAttribute("data-key") === key));
      renderInspector(it);
    }

    function renderNodeBtn(refKey, roleHint) {
      const target = itemByKey.get(refKey);
      if (!target) {
        return `<div class="ev-rel-node" style="opacity:0.65;cursor:default"><code>${esc(refKey)}</code> (${esc(roleHint)})</div>`;
      }
      const badge = target.kind === "je" ? "日志" : target.kind === "event" ? "事件" : "决议";
      return `<button type="button" class="ev-rel-node" data-jump-key="${esc(refKey)}">
        <span class="tag-pill ${esc(target.kind)}">${badge}</span><strong>${esc(target.zh)}</strong>
        <div style="font-size:11px;color:var(--ink-muted)"><code>${esc(target.id)}</code> · ${esc(roleHint)}</div>
      </button>`;
    }

    function renderInspector(it) {
      const kindLbl = it.kind === "je" ? "日志条目 (Journal Entry)" : it.kind === "event" ? "事件 (Event)" : "国家决议 (Decision)";
      const ctryBadges = (it.countries || []).length
        ? it.countries
            .map((t) => `<button type="button" class="country-chip" data-filter-ctry="${esc(t)}" style="padding:2px 8px;font-size:11.5px">${esc(ctryNameMap.get(t) || t)}</button>`)
            .join("")
        : `<span class="tag-pill">通用 / 动态触发</span>`;

      const upNodes = [];
      (it.decisions_in || []).forEach((d) => upNodes.push(renderNodeBtn("decision:" + d, "由决议触发")));
      (it.jes_in || []).forEach((j) => upNodes.push(renderNodeBtn("je:" + j, "由日志触发/脉冲")));
      (it.events_in || []).forEach((e) => upNodes.push(renderNodeBtn("event:" + e, "由前置事件触发")));
      (it.on_actions_in || []).forEach((oa) => upNodes.push(`<div class="ev-rel-node" style="cursor:default"><span class="tag-pill">引擎钩子 OnAction</span> <code>${esc(oa)}</code></div>`));

      const downNodes = [];
      (it.jes_out || []).forEach((j) => downNodes.push(renderNodeBtn("je:" + j, "直接激活/新增日志")));
      (it.events_out || []).forEach((e) => downNodes.push(renderNodeBtn("event:" + e, it.pulse_events?.includes(e) ? "脉冲事件" : "触发事件")));
      (it.jes_checked || []).forEach((j) => downNodes.push(renderNodeBtn("je:" + j, "条件引用/进度修改")));

      function renderClauses(lines, raw, emptyMsg = "") {
        const arr = Array.isArray(lines) ? lines : lines ? [lines] : [];
        if (!arr.length && !raw) return emptyMsg ? `<div style="font-size:12.5px;color:var(--ink-muted)">${esc(emptyMsg)}</div>` : "";
        const itemsHtml = arr
          .map((ln) => {
            const lead = (ln.match(/^(\s*)/) || ["", ""])[1].length;
            const depth = Math.min(4, Math.floor(lead / 2));
            const clean = ln.trim().replace(/^[•◦]\s*/, "");
            const formatted = esc(clean).replace(/【([^】]+)】/g, '<strong class="clause-hl">【$1】</strong>');
            return `<li class="clause-item depth-${depth}">${formatted}</li>`;
          })
          .join("");
        const rawToggle = raw ? `<details class="raw-toggle"><summary>查看原始脚本</summary><pre class="script-pre">${esc(raw)}</pre></details>` : "";
        return (itemsHtml ? `<ul class="clause-list">${itemsHtml}</ul>` : "") + rawToggle;
      }

      let bodyHtml = "";
      if (it.kind === "je") {
        const outCards = (it.outcomes || [])
          .map((o) => {
            const oLinks = [
              ...(o.jes || []).map((j) => renderNodeBtn("je:" + j, "结局激活日志")),
              ...(o.events || []).map((e) => renderNodeBtn("event:" + e, "结局触发事件")),
            ].join("");
            return `<div class="ev-option-card">
              <strong style="font-size:14px">${esc(o.header)}</strong>
              ${o.trigger?.length || o.trigger_raw ? `<div class="clause-sec"><div class="clause-label">触发条件</div>${renderClauses(o.trigger, o.trigger_raw)}</div>` : ""}
              ${o.effect?.length || o.effect_raw ? `<div class="clause-sec"><div class="clause-label">执行效果</div>${renderClauses(o.effect, o.effect_raw)}</div>` : ""}
              ${oLinks ? `<div style="margin-top:8px">${oLinks}</div>` : ""}
            </div>`;
          })
          .join("");
        bodyHtml = `
          ${it.group ? `<p style="margin:6px 0;font-size:13px"><strong>所属日志组：</strong>${esc(it.group)} (<code>${esc(it.group_id)}</code>)</p>` : ""}
          ${it.buttons?.length ? `<p style="margin:6px 0;font-size:13px"><strong>内置脚本按钮：</strong>${it.buttons.map((b) => `<span class="tag-pill je">${esc(b)}</span>`).join(" ")}</p>` : ""}
          ${it.shown?.length || it.shown_raw ? `<h4>显示条件（未激活时可见）</h4>${renderClauses(it.shown, it.shown_raw)}` : ""}
          ${it.possible?.length || it.possible_raw ? `<h4>激活条件（满足后正式开启）</h4>${renderClauses(it.possible, it.possible_raw)}` : ""}
          ${outCards ? `<h4>完成 / 失败 / 超时结局分支</h4>${outCards}` : ""}
        `;
      } else if (it.kind === "event") {
        const optCards = (it.options || [])
          .map((o, idx) => {
            const oLinks = [
              ...(o.jes_out || []).map((j) => renderNodeBtn("je:" + j, "此选项激活日志")),
              ...(o.events_out || []).map((e) => renderNodeBtn("event:" + e, "此选项触发事件")),
            ].join("");
            return `<div class="ev-option-card">
              <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:6px">
                <strong>选项 ${idx + 1}：${esc(o.zh)}</strong>
                <div>${o.default ? `<span class="tag-pill ok">默认选项</span>` : ""}${o.ai_base ? `<span class="tag-pill">AI 权重 ${esc(o.ai_base)}</span>` : ""}</div>
              </div>
              ${o.en && o.en !== o.zh ? `<div style="font-size:11.5px;color:var(--ink-muted);margin-bottom:4px">${esc(o.en)}</div>` : ""}
              ${o.trigger?.length ? `<div class="clause-sec"><div class="clause-label">选项出现条件</div>${renderClauses(o.trigger, "")}</div>` : ""}
              <div class="clause-sec"><div class="clause-label">选项效果</div>${renderClauses(o.effects, o.effects_raw, "无额外直接效果（仅叙事或内部标记）")}</div>
              ${oLinks ? `<div style="margin-top:8px">${oLinks}</div>` : ""}
            </div>`;
          })
          .join("");
        bodyHtml = `
          ${it.trigger?.length || it.trigger_raw ? `<h4>事件触发条件</h4>${renderClauses(it.trigger, it.trigger_raw)}` : ""}
          ${it.immediate?.length ? `<h4>触发瞬间自动效果 (Immediate)</h4>${renderClauses(it.immediate, "")}` : ""}
          ${optCards ? `<h4>事件选项与分支 (${it.options.length})</h4>${optCards}` : `<p style="color:var(--ink-muted);font-size:13px">隐藏事件或纯后台效果事件（无交互选项）</p>`}
        `;
      } else {
        bodyHtml = `
          ${it.is_shown?.length || it.is_shown_raw ? `<h4>决议显示条件</h4>${renderClauses(it.is_shown, it.is_shown_raw)}` : ""}
          ${it.possible?.length || it.possible_raw ? `<h4>决议执行条件</h4>${renderClauses(it.possible, it.possible_raw)}` : ""}
          ${it.when_taken?.length || it.when_taken_raw ? `<h4>执行效果</h4>${renderClauses(it.when_taken, it.when_taken_raw)}` : ""}
        `;
      }

      inspEl.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px">
          <div>
            <span class="tag-pill ${esc(it.kind)}">${kindLbl}</span>
            <code>${esc(it.id)}</code>
            <span style="font-size:12px;color:var(--ink-muted);margin-left:6px">${esc(it.file)}</span>
          </div>
          ${navHistory.length ? `<button type="button" class="btn-pill" id="ev-back-btn">← 返回上一条目 (${navHistory.length})</button>` : ""}
        </div>
        <h2 style="margin:0 0 4px;font-family:var(--font-serif)">${esc(it.zh)}</h2>
        ${it.en && it.en !== it.zh ? `<div style="font-size:13px;color:var(--ink-muted);margin-bottom:10px">${esc(it.en)}</div>` : ""}
        <div style="margin-bottom:10px"><strong>关联国家：</strong>${ctryBadges}</div>
        ${it.desc ? `<div class="callout" style="margin:10px 0">${esc(it.desc)}</div>` : ""}

        <div class="ev-rel-graph">
          <div class="ev-rel-col">
            <h5>↑ 上游触发源 (${upNodes.length})</h5>
            ${upNodes.length ? upNodes.join("") : `<div style="font-size:12px;color:var(--ink-muted)">无显式上游脚本引用（开局激活 / 条件自动满足）</div>`}
          </div>
          <div class="ev-rel-col">
            <h5>● 当前查看节点</h5>
            <div class="ev-rel-node center">
              <span class="tag-pill ${esc(it.kind)}">${it.kind === "je" ? "日志" : it.kind === "event" ? "事件" : "决议"}</span>
              <strong>${esc(it.zh)}</strong>
              <div style="font-size:11px;color:var(--ink-muted);margin-top:4px"><code>${esc(it.id)}</code><br>上游 ${upNodes.length} 条 · 下游/引用 ${downNodes.length} 条</div>
            </div>
          </div>
          <div class="ev-rel-col">
            <h5>↓ 下游触发与引用 (${downNodes.length})</h5>
            ${downNodes.length ? downNodes.join("") : `<div style="font-size:12px;color:var(--ink-muted)">终端节点（不直接触发或引用后续条目）</div>`}
          </div>
        </div>
        ${bodyHtml}
      `;

      inspEl.querySelector("#ev-back-btn")?.addEventListener("click", () => {
        const prev = navHistory.pop();
        if (prev) openItem(prev, false);
      });
      inspEl.querySelectorAll("[data-jump-key]").forEach((btn) => {
        btn.addEventListener("click", () => openItem(btn.getAttribute("data-jump-key"), true));
      });
      inspEl.querySelectorAll("[data-filter-ctry]").forEach((btn) => {
        btn.addEventListener("click", () => selectCountry(btn.getAttribute("data-filter-ctry")));
      });
    }

    function renderList() {
      const ctry = ctrySel.value;
      const kind = kindSel.value;
      const scope = scopeSel?.value || "basic";
      const linkedOnly = linkedOnlyEl.checked;
      const groups = expandGroups(searchEl.value || "");

      const filtered = allItems.filter((it) => {
        if (kind !== "all" && it.kind !== kind) return false;
        if (ctry === "GENERIC" && (it.countries || []).length > 0) return false;
        if (ctry !== "ALL" && ctry !== "GENERIC" && !(it.countries || []).includes(ctry)) return false;
        if (linkedOnly && getLinkCount(it) === 0) return false;
        if (groups.length) {
          const hay = scope === "full" ? getFullText(it) : `${it.zh} ${it.en} ${it.id} ${it.group || ""} ${it.file || ""} ${it.desc || ""}`.toLowerCase();
          if (!groups.every((alts) => alts.some((a) => hay.includes(a)))) return false;
        }
        return true;
      });

      filtered.sort((a, b) => {
        const ko = { je: 0, decision: 1, event: 2 };
        if (ko[a.kind] !== ko[b.kind]) return ko[a.kind] - ko[b.kind];
        return getLinkCount(b) - getLinkCount(a);
      });

      const total = filtered.length;
      const maxPage = Math.max(1, Math.ceil(total / EV_PAGE_SIZE));
      if (evPage > maxPage) evPage = maxPage;
      const shown = filtered.slice((evPage - 1) * EV_PAGE_SIZE, evPage * EV_PAGE_SIZE);
      countEl.textContent = `匹配 ${total} 条（第 ${evPage}/${maxPage} 页）`;

      if (!shown.length) {
        listEl.innerHTML = `<div style="padding:20px;text-align:center;color:var(--ink-muted)">当前筛选条件下无匹配条目</div>`;
        if (pagerEl) pagerEl.hidden = true;
        if (activeKey && !filtered.some((x) => x._key === activeKey)) {
          inspEl.innerHTML = `<p style="color:var(--ink-muted)">当前筛选无匹配结果，请调整国家或搜索关键词。</p>`;
        }
        return;
      }

      listEl.innerHTML = shown
        .map((it) => {
          const badge = it.kind === "je" ? "日志" : it.kind === "event" ? "事件" : "决议";
          const links = getLinkCount(it);
          const cStr = (it.countries || []).slice(0, 3).map((t) => ctryNameMap.get(t)?.split("(")[0] || t).join("·");
          return `<button type="button" class="ev-row${it._key === activeKey ? " active" : ""}" data-key="${esc(it._key)}">
            <div class="ev-row-top">
              <span><span class="tag-pill ${esc(it.kind)}">${badge}</span>${esc(it.zh)}</span>
              ${links ? `<span class="tag-pill ok">${links}链</span>` : ""}
            </div>
            <div class="ev-row-meta"><code>${esc(it.id)}</code>${cStr ? `<span>· ${esc(cStr)}</span>` : ""}</div>
          </button>`;
        })
        .join("");

      listEl.querySelectorAll(".ev-row").forEach((b) => {
        b.addEventListener("click", () => openItem(b.getAttribute("data-key"), true));
      });

      if (pagerEl) {
        if (maxPage > 1) {
          pagerEl.hidden = false;
          pagerEl.innerHTML = `
            <span style="font-size:12px">${evPage} / ${maxPage}</span>
            <div style="display:flex;gap:6px">
              <button type="button" class="btn-pill" style="padding:3px 9px;font-size:12px" id="ev-prev" ${evPage <= 1 ? "disabled" : ""}>←</button>
              <button type="button" class="btn-pill" style="padding:3px 9px;font-size:12px" id="ev-next" ${evPage >= maxPage ? "disabled" : ""}>→</button>
            </div>`;
          pagerEl.querySelector("#ev-prev")?.addEventListener("click", () => { evPage--; renderList(); });
          pagerEl.querySelector("#ev-next")?.addEventListener("click", () => { evPage++; renderList(); });
        } else {
          pagerEl.hidden = true;
        }
      }

      if (!activeKey || !filtered.some((x) => x._key === activeKey)) {
        openItem(shown[0]._key, false);
      }
    }

    chipsEl.querySelectorAll(".country-chip").forEach((b) => b.addEventListener("click", () => selectCountry(b.getAttribute("data-ctry"))));
    ctrySel.addEventListener("change", () => selectCountry(ctrySel.value));
    kindSel.addEventListener("change", () => { evPage = 1; renderList(); });
    scopeSel?.addEventListener("change", () => { evPage = 1; renderList(); });
    linkedOnlyEl.addEventListener("change", () => { evPage = 1; renderList(); });
    searchEl.addEventListener("input", () => { evPage = 1; renderList(); });

    const hashKey = decodeURIComponent(location.hash.replace(/^#/, ""));
    if (hashKey && itemByKey.has(hashKey)) {
      activeKey = hashKey;
      renderList();
      openItem(hashKey, false);
    } else {
      renderList();
    }
  }

  // ============================================================
  // 3. POP & SUBSISTENCE ECONOMY CALCULATOR (pop-economy.html)
  // ============================================================
  function initPopEconomy() {
    const data = window.__VIC3_POP_ECONOMY__;
    if (!data) return;

    const profSel = document.getElementById("pl-prof");
    const outEl = document.getElementById("pl-out");
    const solRange = document.getElementById("pl-sol");
    const solNum = document.getElementById("pl-sol-num");

    if (profSel && outEl) {
      profSel.innerHTML = data.pop_types
        .map((p) => `<option value="${esc(p.id)}">${esc(p.zh)} (${esc(p.en)}) · 薪权 ${p.wage_weight} / 受抚养年薪 £${p.dependent_wage} / 市场消费 ${Math.round(p.consumption_mult * 100)}%</option>`)
        .join("");
      profSel.value = "laborers";

      const bpByW = new Map(data.buy_packages.map((b) => [b.wealth, b]));

      // Quick Presets
      const PRESETS = {
        laborer: { prof: "laborers", lock: "workforce", w: 1000, wratio: 25, wage: 500, depmod: 0, div: 0, price: 0, tax: 15, headtax: 0, sol: 10 },
        peasant_free: { prof: "peasants", lock: "workforce", w: 1000, wratio: 25, wage: 250, depmod: 0, div: 0, price: 0, tax: 0, headtax: 20, sol: 8 },
        peasant_serf: { prof: "peasants", lock: "workforce", w: 1000, wratio: 25, wage: 150, depmod: 0, div: 0, price: 10, tax: 0, headtax: 40, sol: 6 },
        capitalist: { prof: "capitalists", lock: "workforce", w: 1000, wratio: 25, wage: 500, depmod: 0, div: 1200, price: 0, tax: 0, headtax: 0, sol: 30 },
        officer: { prof: "officers", lock: "workforce", w: 1000, wratio: 25, wage: 600, depmod: 0, div: 0, price: 0, tax: 15, headtax: 0, sol: 16 },
      };

      document.querySelectorAll("[data-pl-preset]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const cfg = PRESETS[btn.getAttribute("data-pl-preset")];
          if (!cfg) return;
          profSel.value = cfg.prof;
          document.getElementById("pl-lockmode").value = cfg.lock;
          document.getElementById("pl-w").value = cfg.w;
          document.getElementById("pl-wratio").value = cfg.wratio;
          document.getElementById("pl-wage").value = cfg.wage;
          document.getElementById("pl-depmod").value = cfg.depmod;
          document.getElementById("pl-div").value = cfg.div;
          document.getElementById("pl-price").value = cfg.price;
          document.getElementById("pl-tax").value = cfg.tax;
          document.getElementById("pl-headtax").value = cfg.headtax;
          solRange.value = cfg.sol;
          solNum.value = cfg.sol;
          recalcPopLedger();
        });
      });

      solRange?.addEventListener("input", () => {
        if (solNum) solNum.value = solRange.value;
        recalcPopLedger();
      });
      solNum?.addEventListener("input", () => {
        const v = Math.max(1, Math.min(99, parseInt(solNum.value, 10) || 1));
        if (solRange) solRange.value = v;
        recalcPopLedger();
      });

      function recalcPopLedger() {
        const p = data.pop_types.find((x) => x.id === profSel.value) || data.pop_types[0];
        const lockMode = document.getElementById("pl-lockmode")?.value || "workforce";
        const sliderPop = parseFloat(document.getElementById("pl-w").value);
        const wRatio = parseFloat(document.getElementById("pl-wratio").value) / 100;
        const wageRate = parseFloat(document.getElementById("pl-wage").value);
        const depMod = parseFloat(document.getElementById("pl-depmod").value) / 100;
        const divWk = parseFloat(document.getElementById("pl-div").value);
        const priceMod = parseFloat(document.getElementById("pl-price").value) / 100;
        const incTax = parseFloat(document.getElementById("pl-tax").value) / 100;
        const headTaxPer10k = Math.max(0, parseFloat(document.getElementById("pl-headtax")?.value) || 0);
        const curW = Math.max(1, Math.min(99, parseInt(solRange.value, 10) || 10));

        let W, D;
        if (lockMode === "total") {
          W = Math.round(sliderPop * wRatio);
          D = Math.max(0, Math.round(sliderPop - W));
          document.getElementById("pl-w-lbl").textContent = "总人口规模 (Total Pop P)";
          document.getElementById("pl-w-v").textContent = `${sliderPop.toLocaleString()} 总人口 (W=${W.toLocaleString()})`;
        } else {
          W = sliderPop;
          D = Math.round(W * ((1 - wRatio) / Math.max(0.05, wRatio)));
          document.getElementById("pl-w-lbl").textContent = "劳动力人数 (Workforce W)";
          document.getElementById("pl-w-v").textContent = `${W.toLocaleString()} 劳动力`;
        }

        document.getElementById("pl-wratio-v").textContent = `${Math.round(wRatio * 100)}% 劳 / ${Math.round((1 - wRatio) * 100)}% 受抚养`;
        document.getElementById("pl-wage-v").textContent = `£${wageRate} / 万人·周`;
        document.getElementById("pl-depmod-v").textContent = `${depMod >= 0 ? "+" : ""}${Math.round(depMod * 100)}%`;
        document.getElementById("pl-div-v").textContent = `£${divWk} / 周`;
        document.getElementById("pl-price-v").textContent = `${priceMod >= 0 ? "+" : ""}${Math.round(priceMod * 100)}% 市场价`;
        document.getElementById("pl-tax-v").textContent = `${Math.round(incTax * 100)}% 所得税 + £${headTaxPer10k}/万`;
        document.getElementById("pl-sol-v").textContent = `Wealth ${curW}`;

        const consumerUnits = (W + 0.5 * D) / 10000;
        const wageIncome = p.paid_private_wage ? (W / 10000) * wageRate * p.wage_weight : 0;
        const depIncome = (D * p.dependent_wage / 52) * (1 + depMod);
        const totalIncome = wageIncome + depIncome + divWk;

        const incTaxPaid = wageIncome * incTax;
        const headTaxPaid = (W / 10000) * headTaxPer10k;
        const taxPaid = incTaxPaid + headTaxPaid;

        const curBP = bpByW.get(curW) || { total: 355 };
        const nextBP = curW < 99 ? bpByW.get(curW + 1) : null;
        const goodsCostCur = consumerUnits * curBP.total * p.consumption_mult * (1 + priceMod);
        const totalExpCur = goodsCostCur + taxPaid;
        const goodsCostNext = nextBP ? consumerUnits * nextBP.total * p.consumption_mult * (1 + priceMod) : null;
        const totalExpNext = goodsCostNext !== null ? goodsCostNext + taxPaid : null;

        const ratioCur = totalExpCur > 0 ? (totalIncome / totalExpCur) * 100 : 999;
        const ratioNext = totalExpNext && totalExpNext > 0 ? (totalIncome / totalExpNext) * 100 : null;

        let verdict;
        if (curW >= 99) {
          verdict = ratioCur < 98
            ? `<span class="neg">▼ 财富下跌 → 跌向 Wealth 98</span>（覆盖当级 ${ratioCur.toFixed(1)}% &lt; 98%）`
            : `<span class="pos">★ 已达 Wealth 99 顶级上限</span>（覆盖当级 ${ratioCur.toFixed(1)}%）`;
        } else if (ratioNext >= 102) {
          verdict = `<span class="pos">▲ 财富上升 → 迈向 Wealth ${curW + 1}！</span>（覆盖下级支出 ${ratioNext.toFixed(1)}% ≥ 102%）`;
        } else if (ratioCur < 98) {
          verdict = curW <= 1
            ? `<span class="neg">▼ 处于 Wealth 1 谷底且严重入不敷出</span>（仅覆盖当级 ${ratioCur.toFixed(1)}% &lt; 98%，触发饥荒！）`
            : `<span class="neg">▼ 财富下跌 → 跌向 Wealth ${curW - 1}！</span>（仅覆盖当级支出 ${ratioCur.toFixed(1)}% &lt; 98%，按 5× 赤字倍率掉级）`;
        } else {
          const gap = totalExpNext * 1.02 - totalIncome;
          verdict = `<span class="pos">● 稳定维持 Wealth ${curW}</span>（覆盖当级 <strong>${ratioCur.toFixed(1)}%</strong> ≥ 98%；距离升至 Wealth ${curW + 1} 还差 <strong>£${gap.toFixed(2)}/周</strong>，当前占下级 ${ratioNext.toFixed(1)}%）`;
        }

        const depShare = totalIncome > 0 ? (depIncome / totalIncome) * 100 : 0;
        const peasantNote =
          p.id === "peasants"
            ? `<div style="margin-top:6px;padding:6px 8px;background:rgba(29,107,110,0.08);border-radius:6px;font-size:12px"><strong>自耕农机制提示：</strong>自耕农市场消费倍率仅 <code>5%</code>；另有每名劳动力每年 <strong>£4（农奴/劳役 £3，本周折算 £${((W * 4) / 52).toFixed(2)}）</strong>的非货币自给实物产出（不归属建筑营收、免征所得税），且仅缴土地税、识字率预期 SoL 仅 ×0.25。</div>`
            : "";

        outEl.innerHTML = `
          <div><strong>人群结构</strong>：<code>${W.toLocaleString()}</code> 劳动力 + <code>${D.toLocaleString()}</code> 受抚养 = 总计 <code>${(W + D).toLocaleString()}</code> 人 → <strong>有效消费单位 = <code>${consumerUnits.toFixed(3)}</code></strong> 份标准包（市场消费倍率 <code>${Math.round(p.consumption_mult * 100)}%</code>）</div>
          <hr style="border:none;border-top:1px solid var(--border);margin:8px 0">
          <div><strong>周总收入 = £${totalIncome.toFixed(2)}</strong></div>
          <div style="font-size:12.5px;color:var(--ink-muted)">
            • 工资收入：<code>£${wageIncome.toFixed(2)}</code> ${!p.paid_private_wage ? "（该职业私营无工资，纯靠分红）" : ""}<br>
            • 受抚养人口收入：<code>£${depIncome.toFixed(2)}</code>（占总收入 <strong>${depShare.toFixed(1)}%</strong>，且<strong>免征所得税</strong>！）<br>
            • 分红/其他收入：<code>£${divWk.toFixed(2)}</code>
          </div>
          <div style="margin-top:8px"><strong>当前 Wealth ${curW} 周总支出 = £${totalExpCur.toFixed(2)}</strong>（商品 £${goodsCostCur.toFixed(2)} + 所得税 £${incTaxPaid.toFixed(2)}${headTaxPaid > 0 ? ` + 人头/土地税 £${headTaxPaid.toFixed(2)}` : ""}）</div>
          ${nextBP ? `<div style="font-size:12.5px;color:var(--ink-muted)">下级 Wealth ${curW + 1} 基准包 £${nextBP.total}（增量 +£${nextBP.total - curBP.total}）→ 升档所需周收入(×1.02) = <code>£${(totalExpNext * 1.02).toFixed(2)}</code></div>` : ""}
          <div style="margin-top:8px;font-size:14px"><strong>判定结论</strong>：${verdict}</div>
          ${peasantNote}
        `;
      }

      ["pl-prof", "pl-lockmode", "pl-w", "pl-wratio", "pl-wage", "pl-depmod", "pl-div", "pl-price", "pl-tax", "pl-headtax"].forEach((id) => {
        document.getElementById(id)?.addEventListener("input", recalcPopLedger);
        document.getElementById(id)?.addEventListener("change", recalcPopLedger);
      });
      recalcPopLedger();
    }

    // 3B. Buy Packages Matrix (1-99) — click row to load + exact-number match + alias
    const bpBody = document.getElementById("bp-tbody");
    const bpFilter = document.getElementById("bp-search");
    const needMap = new Map(data.pop_needs.map((n) => [n.id, n.zh]));
    function renderBP() {
      if (!bpBody) return;
      const raw = (bpFilter?.value || "").trim().toLowerCase();
      const isExactNum = /^\d{1,2}$/.test(raw);
      const groups = expandGroups(raw);
      const rows = data.buy_packages.filter((b) => {
        if (!raw) return true;
        if (isExactNum) return String(b.wealth) === raw;
        const txt = `wealth_${b.wealth} wealth ${b.wealth} ${b.total} ` + Object.keys(b.goods).map((k) => `${needMap.get(k) || ""} ${k}`).join(" ");
        const hay = txt.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });
      bpBody.innerHTML = rows
        .map((b) => {
          const items = Object.entries(b.goods)
            .map(([k, v]) => `<span class="tag-pill">${esc(needMap.get(k) || k)} £${v}</span>`)
            .join(" ");
          return `<tr class="row-expandable" data-bp-w="${b.wealth}" title="点击带入上方实算器"><td class="num"><strong>Wealth ${b.wealth}</strong></td><td class="num">£${b.total}</td><td class="num">${b.political_strength}</td><td>${items}</td></tr>`;
        })
        .join("");

      bpBody.querySelectorAll("tr[data-bp-w]").forEach((tr) => {
        tr.addEventListener("click", () => {
          const w = parseInt(tr.getAttribute("data-bp-w"), 10);
          if (solRange) solRange.value = w;
          if (solNum) solNum.value = w;
          solRange?.dispatchEvent(new Event("input"));
          document.getElementById("pl-out")?.scrollIntoView({ behavior: "smooth", block: "center" });
        });
      });
    }
    bpFilter?.addEventListener("input", renderBP);
    renderBP();

    // 3C. Pop Needs Substitution Table
    const pnBody = document.getElementById("pn-tbody");
    if (pnBody) {
      pnBody.innerHTML = data.pop_needs
        .map((n) => {
          const ents = n.entries
            .map((e) => `<span class="tag-pill">${esc(e.zh)} (权重 ${e.weight}, 上限 ${Math.round(e.max_supply_share * 100)}%${e.min_supply_share > 0 ? `, 下限 ${Math.round(e.min_supply_share * 100)}%` : ""})</span>`)
            .join(" ");
          return `<tr><td><strong>${esc(n.zh)}</strong><div style="font-size:11.5px;color:var(--ink-muted)">${esc(n.en)}</div></td><td>${esc(n.default_zh)}</td><td>${ents}</td></tr>`;
        })
        .join("");
    }
  }

  // ============================================================
  // 4. TREATY ACCEPTANCE SIMULATOR (treaty-calc.html)
  // ============================================================
  function initTreatySim() {
    const scoreBox = document.getElementById("ts-score-box");
    const alertsEl = document.getElementById("ts-alerts");
    const addSel = document.getElementById("ts-add-article");
    const basketEl = document.getElementById("ts-basket");
    const breakEl = document.getElementById("ts-breakdown");
    if (!scoreBox || !addSel || !basketEl) return;

    const PRESET_ARTICLES = [
      { id: "money_transfer_give", label: "我方向 AI 支付资金转让 (AI 受惠)", cap: null, reneg: true, kind: "money_recv", unique: true },
      { id: "money_transfer_take", label: "要求 AI 向我方支付资金 (AI 付出)", cap: null, reneg: true, kind: "money_pay", unique: true },
      { id: "goods_transfer_give", label: "我方向 AI 输送商品 (AI 受惠，上限+25)", cap: "goods_pos", capMax: 25, reneg: true, score: 20 },
      { id: "goods_transfer_take", label: "要求 AI 向我方输送商品 (AI 付出，下限-500)", cap: "goods_neg", capMin: -500, reneg: true, score: -35 },
      { id: "investment_give", label: "给予 AI 在我国的投资权 (AI 获权 +50)", cap: null, reneg: true, score: 50, unique: true },
      { id: "investment_take", label: "要求在 AI 国内的投资权 (AI 放权 -10)", cap: null, reneg: true, score: -10, unique: true },
      { id: "trade_priv_give", label: "给予 AI 贸易特权 (AI 获益 +25)", cap: null, reneg: true, score: 25, unique: true },
      { id: "trade_priv_take", label: "要求 AI 给予贸易特权 (AI 付出 -25)", cap: null, reneg: true, score: -25, unique: true },
      { id: "no_tariffs_take", label: "要求 AI 取消关税 (上限+20/付出-25)", cap: "tariffs", capMax: 20, reneg: true, score: -25 },
      { id: "law_commit_take", label: "要求 AI 立法承诺 (续签锁死！)", cap: null, reneg: false, score: -45, unique: true },
      { id: "law_commit_give", label: "我方承诺立法 (续签锁死！)", cap: null, reneg: false, score: 25, unique: true },
      { id: "treaty_port_take", label: "索取 AI 条约港 (续签锁死！)", cap: null, reneg: false, score: -65 },
      { id: "guarantee_give", label: "我方保证 AI 独立 (AI 受惠 +20，超5年+1/年上限+25)", cap: null, reneg: true, kind: "commit_recv", score: 20, unique: true },
      { id: "guarantee_take", label: "要求 AI 保证我方独立 (AI 付出 -10，超5年-2/年上限-50)", cap: null, reneg: true, kind: "commit_pay", score: -10, unique: true },
      { id: "alliance_mut", label: "缔结同盟 (双向基础 -10，与共防互斥)", cap: null, reneg: true, score: -10, unique: true, mutex: "defensive_mut" },
      { id: "defensive_mut", label: "共同防御条约 (双向基础 -10，与同盟互斥)", cap: null, reneg: true, score: -10, unique: true, mutex: "alliance_mut" },
      { id: "monopoly_take", label: "要求 AI 授予公司垄断 (上限+50)", cap: "monopoly", capMax: 50, reneg: true, score: -40 },
      { id: "ship_transfer_give", label: "向 AI 转让军舰 (一次性，上限+100)", cap: "ship", capMax: 100, reneg: false, score: 45 },
      { id: "strait_toll_take", label: "1.15 要求 AI 豁免海峡通行费 (-10~-35)", cap: null, reneg: true, score: -25 },
      { id: "non_piracy_take", label: "1.15 要求 AI 放弃海盗行为 (-25~-125)", cap: null, reneg: true, score: -55, unique: true },
      { id: "protectorate_take", label: "1.15 要求 AI 成为受保护国 (一次性 -200 起)", cap: null, reneg: false, score: -200, unique: true },
    ];

    addSel.innerHTML = PRESET_ARTICLES.map((a, i) => `<option value="${i}">${esc(a.label)}</option>`).join("");
    const basket = [
      { ...PRESET_ARTICLES[0], qty: 5000 },
      { ...PRESET_ARTICLES[5], qty: 1 },
    ];
    let flashMsg = "";

    document.getElementById("ts-add-btn")?.addEventListener("click", () => {
      const idx = parseInt(addSel.value, 10);
      const tmpl = PRESET_ARTICLES[idx];
      if (!tmpl) return;
      flashMsg = "";
      if (tmpl.unique && basket.some((b) => b.id === tmpl.id)) {
        flashMsg = `⚠ 条款「${tmpl.label.split(" (")[0]}」在单份条约中不可重复添加！`;
      } else if (tmpl.mutex && basket.some((b) => b.id === tmpl.mutex)) {
        flashMsg = `⚠ 「同盟」与「共同防御条约」互斥，请先移除冲突条款！`;
      } else {
        basket.push({ ...tmpl, qty: tmpl.kind?.startsWith("money") ? 3000 : 1 });
      }
      recalc();
    });

    function recalc() {
      const att = parseInt(document.getElementById("ts-att").value, 10);
      const rel = parseInt(document.getElementById("ts-rel").value, 10);
      const inf = parseInt(document.getElementById("ts-inf").value, 10);
      const rank = parseInt(document.getElementById("ts-rank").value, 10);
      const mil = parseInt(document.getElementById("ts-mil").value, 10);
      const ideo = parseInt(document.getElementById("ts-ideo").value, 10);
      const lobby = parseInt(document.getElementById("ts-lobby").value, 10);
      const oblig = parseInt(document.getElementById("ts-oblig").value, 10);
      const years = parseInt(document.getElementById("ts-years").value, 10);
      const fair = parseInt(document.getElementById("ts-fair")?.value || "0", 10);
      const isReneg = document.getElementById("ts-reneg").checked;
      const badFaith = parseInt(document.getElementById("ts-badfaith").value, 10);
      const equalEx = document.getElementById("ts-equal").checked;
      const navalOn = document.getElementById("ts-naval").checked;
      const navalVuln = parseFloat(document.getElementById("ts-nvuln").value) / 100;
      const navalHasHist = document.getElementById("ts-nhist")?.checked ?? true;
      const navalDmg = parseFloat(document.getElementById("ts-ndmg").value);

      document.getElementById("ts-mil-v").textContent = `${mil >= 0 ? "+" : ""}${mil}`;
      document.getElementById("ts-ideo-v").textContent = `${ideo >= 0 ? "+" : ""}${ideo}`;
      document.getElementById("ts-lobby-v").textContent = `${lobby >= 0 ? "+" : ""}${lobby}`;
      document.getElementById("ts-years-v").textContent = `${years} 年 (${years * 365} 天)`;
      if (document.getElementById("ts-fair-v")) {
        document.getElementById("ts-fair-v").textContent = isReneg ? `${fair}（续签模式自动跳过）` : fair < 0 ? `${fair} → 扣 ${Math.max(-50, Math.min(-1, Math.round(fair / 2)))} 分` : "0 (无扣分)";
      }
      document.getElementById("ts-badfaith-v").textContent = `${badFaith} 分差值`;
      document.getElementById("ts-nvuln-v").textContent = `${Math.round(navalVuln * 100)}%`;
      document.getElementById("ts-ndmg-v").textContent = navalHasHist ? `${navalDmg} 分` : "无历史 (默认 1.0×)";

      const alerts = [];
      if (flashMsg) alerts.push(flashMsg);

      if (basket.length === 0) {
        if (alertsEl) alertsEl.innerHTML = `<div class="callout warn" style="margin:0;padding:8px 10px;font-size:12.5px">⚠ 当前条约草案为空！游戏引擎禁止提交空条约（等值互换与接受度均不生效），请先添加至少 1 项条款。</div>`;
        basketEl.innerHTML = `<p style="color:var(--ink-muted);font-size:13px;text-align:center;padding:12px 0">暂无条款，请点击上方「+ 添加条款」</p>`;
        scoreBox.innerHTML = `<div class="score-big">—</div><div style="font-weight:700;margin-top:4px">草案为空 · 无法提交</div>`;
        breakEl.innerHTML = `<tr><td colspan="2" style="text-align:center;color:var(--ink-muted)">请先添加条款</td></tr>`;
        return;
      }

      const lines = [];
      lines.push(["基础底分 (DIPLOMATIC_ACCEPTANCE_BASE)", -10]);
      if (att !== 0) lines.push(["外交态度 (Attitude)", att]);
      if (rel !== 0) lines.push(["外交关系档位 (Relations)", rel]);
      if (inf !== 0) lines.push(["我方恶名档位 (Infamy)", inf]);
      if (rank !== 0) lines.push(["列强位阶差 (Rank)", rank]);
      if (mil !== 0) lines.push(["陆海军力投射对比", mil]);
      if (ideo !== 0) lines.push(["意识形态观点", ideo]);
      if (lobby !== 0) lines.push(["双向国内游说团 (最高±30)", lobby]);
      if (oblig !== 0) lines.push(["义务筹码 (Obligation)", oblig]);
      if (equalEx) lines.push(["等值互换奖励 (Equal Exchange)", 30]);

      // Fairness penalty: ONLY for new treaties, skipped on renegotiation!
      if (!isReneg && fair < 0) {
        const fp = Math.max(-50, Math.min(-1, Math.round(fair / 2)));
        lines.push([`新签不公平度惩罚 clamp(${fair}/2, -50, -1)`, fp]);
      } else if (isReneg && fair < 0) {
        lines.push(["续签模式跳过新签公平度惩罚 (ai_treaty_fairness)", 0]);
      }

      // Binding period >= 50 years cliff (global once per treaty!)
      if (years >= 50) {
        const pen = -(25 + Math.min(150, years));
        lines.push([`全局超长约束期断崖惩罚 (${years}年 ≥ 50年，整约仅扣一次)`, pen]);
      }

      if (isReneg && badFaith > 0) {
        lines.push([`续签恶意改约惩罚 -(10 + 2×${badFaith})`, -(10 + 2 * badFaith)]);
      }

      if (navalOn) {
        const baseN = 20;
        const vMult = 0.1 + 1.9 * navalVuln;
        const dMult = navalHasHist ? Math.max(0.1, Math.min(1.5, navalDmg / 65)) : 1.0;
        const nScore = Math.round(baseN * vMult * dMult);
        lines.push([`1.15 海军威胁加成 (脆弱×${vMult.toFixed(2)}, 历史×${dMult.toFixed(2)})`, nScore]);
      }

      // Basket articles with bidirectional cap tracking
      const capBuckets = {};
      const lockedNames = [];
      basketEl.innerHTML = basket
        .map((it, i) => {
          let sc = it.score || 0;
          if (it.kind === "money_recv") {
            const B = Math.min(75, Math.round(it.qty / 100));
            const durBonus = years > 5 ? Math.round(B * Math.min(1, (years - 5) / 10)) : 0;
            sc = B + durBonus;
          } else if (it.kind === "money_pay") {
            const B = -Math.round(it.qty / 25);
            const durBonus = years > 5 ? Math.round(B * Math.min(1, (years - 5) / 10)) : 0;
            sc = B + durBonus;
          } else if (it.kind === "commit_recv") {
            sc = it.score + (years > 5 ? Math.min(25, years - 5) : 0);
          } else if (it.kind === "commit_pay") {
            sc = it.score + (years > 5 ? Math.max(-50, (years - 5) * -2) : 0);
          }
          const shortLbl = it.label.split(" (")[0];
          if (!it.reneg) lockedNames.push(shortLbl);

          if (it.cap && ((it.capMax && sc > 0) || (it.capMin && sc < 0))) {
            capBuckets[it.cap] = {
              sum: (capBuckets[it.cap]?.sum || 0) + sc,
              max: it.capMax,
              min: it.capMin,
              label: shortLbl,
            };
          } else {
            lines.push([`条款：${shortLbl}`, sc]);
          }
          const qtyCtrl = it.kind?.startsWith("money")
            ? `<input type="number" min="100" max="50000" step="500" value="${it.qty}" data-qty="${i}" class="input-ctrl" style="flex:0;min-width:95px;width:95px;padding:4px 6px"> £/周`
            : "";
          const lockedRm = isReneg && !it.reneg;
          return `<div class="article-basket-item">
            <div><strong>${esc(shortLbl)}</strong> ${!it.reneg ? `<span class="tag-pill locked">${lockedRm ? "🔒 续签锁死不可删" : "续签锁死"}</span>` : ""}</div>
            <div style="display:flex;align-items:center;gap:8px">${qtyCtrl}<span class="${sc >= 0 ? "pos" : "neg"} num">${sc >= 0 ? "+" : ""}${sc}</span><button type="button" class="btn-pill" style="padding:2px 7px" data-rm="${i}" ${lockedRm ? "disabled title='续签模式下不可移除锁死条款'" : ""}>✕</button></div>
          </div>`;
        })
        .join("");

      Object.values(capBuckets).forEach((b) => {
        let eff = b.sum;
        let note = "";
        if (b.max !== undefined && b.sum > b.max) {
          eff = b.max;
          note = `（触及正向硬上限 +${b.max}！）`;
        }
        if (b.min !== undefined && b.sum < b.min) {
          eff = b.min;
          note = `（触及负向硬下限 ${b.min}！）`;
        }
        lines.push([`条款组：${b.label}${note}`, eff]);
      });

      if (alertsEl) {
        alertsEl.innerHTML = alerts.length
          ? `<div class="callout warn" style="margin:0;padding:8px 10px;font-size:12.5px">${alerts.map(esc).join("<br>")}</div>`
          : "";
      }

      basketEl.querySelectorAll("[data-rm]").forEach((btn) =>
        btn.addEventListener("click", () => {
          flashMsg = "";
          basket.splice(parseInt(btn.getAttribute("data-rm"), 10), 1);
          recalc();
        })
      );
      basketEl.querySelectorAll("[data-qty]").forEach((inp) =>
        inp.addEventListener("change", () => {
          basket[parseInt(inp.getAttribute("data-qty"), 10)].qty = Math.max(100, parseInt(inp.value, 10) || 100);
          recalc();
        })
      );

      const total = lines.reduce((a, b) => a + b[1], 0);
      let prob = 0;
      let verdict = "必然拒绝 (0%)";
      let cls = "neg";
      if (total >= 30) {
        prob = 100;
        verdict = "必然接受 (100% 必签！)";
        cls = "pos";
      } else if (total >= 10) {
        prob = Math.round(50 + ((total - 10) / 20) * 50);
        verdict = `较高概率随机接受（站内插值示意约 ${prob}%）`;
        cls = "pos";
      } else if (total >= 1) {
        prob = Math.round((total / 10) * 50);
        verdict = `低概率随机接受（站内插值示意约 ${prob}%）`;
        cls = "";
      }

      scoreBox.innerHTML = `
        <div class="score-big ${cls}">${total >= 0 ? "+" : ""}${total}</div>
        <div style="font-weight:700;margin-top:4px">${verdict}</div>
        <div style="font-size:12px;color:var(--ink-muted);margin-top:6px">源码红线：≤0 必拒 ｜ 10 分 = 50% ｜ ≥30 分 = 100% 必签（1–29 中间点为站内分段线性插值示意）</div>
        ${lockedNames.length ? `<div style="font-size:12px;color:#9b2c3d;margin-top:6px">🔒 含不可续签修改条款：${esc(lockedNames.join("、"))}</div>` : ""}
      `;

      breakEl.innerHTML = lines
        .map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num ${v >= 0 ? "pos" : "neg"}">${v >= 0 ? "+" : ""}${v}</td></tr>`)
        .join("");
    }

    ["ts-att", "ts-rel", "ts-inf", "ts-rank", "ts-mil", "ts-ideo", "ts-lobby", "ts-oblig", "ts-years", "ts-fair", "ts-reneg", "ts-badfaith", "ts-equal", "ts-naval", "ts-nvuln", "ts-nhist", "ts-ndmg"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", recalc);
      document.getElementById(id)?.addEventListener("change", recalc);
    });
    recalc();
  }

  // ============================================================
  // 5. LAB PAGE (Redlines + 4 Calculators + Troubleshooting)
  // ============================================================
  function initLab() {
    const graph = window.__VIC3_GRAPH__;
    if (!graph) return;

    function switchLabTab(tgt, updateHash = true) {
      const valid = ["redlines", "calc", "troubleshoot"].includes(tgt) ? tgt : "redlines";
      document.querySelectorAll("[data-lab-tab]").forEach((b) => b.classList.toggle("active", b.getAttribute("data-lab-tab") === valid));
      document.querySelectorAll("[data-lab-panel]").forEach((p) => (p.hidden = p.getAttribute("data-lab-panel") !== valid));
      if (updateHash) history.replaceState(null, "", "#" + valid);
    }
    document.querySelectorAll("[data-lab-tab]").forEach((btn) => btn.addEventListener("click", () => switchLabTab(btn.getAttribute("data-lab-tab"))));
    window.addEventListener("hashchange", () => {
      const h = location.hash.replace(/^#/, "");
      if (h) switchLabTab(h, false);
    });
    const initH = location.hash.replace(/^#/, "");
    if (initH) switchLabTab(initH, false);

    // Redlines with normalized comma/space search
    const redGrid = document.getElementById("redline-grid");
    const redSearch = document.getElementById("red-search");
    const redPillar = document.getElementById("red-pillar");
    const normStr = (s) => String(s || "").toLowerCase().replace(/[,，\s]+/g, "");
    function renderRedlines() {
      if (!redGrid) return;
      const qRaw = (redSearch?.value || "").trim().toLowerCase();
      const qNorm = normStr(qRaw);
      const pil = redPillar?.value || "all";
      const hits = graph.redlines.filter((r) => {
        if (pil !== "all" && r.pillar !== pil) return false;
        if (!qRaw) return true;
        const full = `${r.val} ${r.title} ${r.key} ${r.desc}`;
        return full.toLowerCase().includes(qRaw) || normStr(full).includes(qNorm);
      });
      redGrid.innerHTML = hits
        .map(
          (r) => `<div class="gloss-card">
          <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px">
            <span class="redline-val">${esc(r.val)}</span>
            <code style="font-size:11px">${esc(r.key)}</code>
          </div>
          <h4 style="margin-top:6px">${esc(r.title)}</h4>
          <p>${esc(r.desc)}</p>
        </div>`
        )
        .join("");
    }
    redSearch?.addEventListener("input", renderRedlines);
    redPillar?.addEventListener("change", renderRedlines);
    renderRedlines();

    // Troubleshooting with clickable links
    const tsList = document.getElementById("troubleshoot-list");
    const tsSearch = document.getElementById("ts-search");
    function renderTS() {
      if (!tsList) return;
      const groups = expandGroups(tsSearch?.value || "");
      const hits = graph.troubleshoot.filter((t) => {
        if (!groups.length) return true;
        const hay = `${t.q} ${t.a} ${t.cause}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });
      tsList.innerHTML = hits
        .map(
          (t) => `<div class="card" style="margin-bottom:12px">
          <h3 style="color:var(--accent-2)">❓ ${esc(t.q)}</h3>
          <p style="margin:6px 0;color:var(--ink)"><strong>底层根因：</strong>${esc(t.cause)}</p>
          <p style="margin:0;color:var(--ink-muted)"><strong>实战解法：</strong>${renderMdLinks(t.a)}</p>
        </div>`
        )
        .join("");
    }
    tsSearch?.addEventListener("input", renderTS);
    renderTS();

    // Calc 1: Building Wage & Job Satisfaction (3 Building Types)
    function calcWage() {
      const out = document.getElementById("c1-out");
      if (!out) return;
      const btype = document.getElementById("c1-btype")?.value || "normal";
      const margin = parseFloat(document.getElementById("c1-margin").value);
      const empRatio = parseFloat(document.getElementById("c1-emp").value);
      const sol = parseFloat(document.getElementById("c1-sol").value);
      const expSol = parseFloat(document.getElementById("c1-expsol").value);
      const foreign = parseFloat(document.getElementById("c1-foreign").value) / 100;
      const canAfford = document.getElementById("c1-afford").checked;
      const hiQual = parseFloat(document.getElementById("c1-hiqual").value);

      document.getElementById("c1-margin-v").textContent = `${margin}%`;
      document.getElementById("c1-emp-v").textContent = `${empRatio}%`;
      document.getElementById("c1-sol-v").textContent = `SoL ${sol}`;
      document.getElementById("c1-expsol-v").textContent = `预期 ${expSol}`;
      document.getElementById("c1-foreign-v").textContent = `${Math.round(foreign * 100)}% 外资`;
      document.getElementById("c1-hiqual-v").textContent = `${hiQual}%`;

      const thr = btype === "ownership" ? { raise: 50, hire: 50, lower: 30, ownMult: 0.75 } : btype === "subsistence" ? { raise: 70, hire: null, lower: 50, ownMult: 1.0 } : { raise: 20, hire: 15, lower: 10, ownMult: 1.0 };
      const targetW = 0.67 * expSol * (1 - 0.25 * foreign) * thr.ownMult;
      let wageAct = "维持当前工资";
      if (margin >= thr.raise && (sol <= targetW * 0.9 || empRatio <= 50)) wageAct = `<span class='pos'>▲ 触发涨薪 (+10%/周，利润≥${thr.raise}%)</span>`;
      else if (margin <= thr.lower || sol >= targetW * 1.2) wageAct = `<span class='neg'>▼ 触发降薪 (-10%/周，利润≤${thr.lower}% 或超薪)</span>`;
      if (margin < 0 && sol <= targetW * 0.66) wageAct = "<span class='neg'>✖ 宁愿裁员 (-5%，并锁招 4 周) 不降薪</span>";

      const hireOk =
        thr.hire === null
          ? "<span>自给农无常规扩招门槛 (can_always_hire)</span>"
          : margin >= thr.hire
          ? `<span class='pos'>允许扩招（≥${thr.hire}%）</span>`
          : `<span class='neg'>暂停扩招（&lt;${thr.hire}% 除非储备&gt;75%且雇佣&lt;50%）</span>`;
      const jobSat = -130 + (canAfford ? 1000 : -100) + 100 + 3 * (sol - expSol) - hiQual;
      out.innerHTML = `
        <div><strong>目标财富基准</strong>：<code>${targetW.toFixed(2)}</code>（涨薪线 ${(targetW * 0.9).toFixed(2)} / 降薪线 ${(targetW * 1.2).toFixed(2)} / 裁员线 ${(targetW * 0.66).toFixed(2)}）</div>
        <div><strong>调薪判定</strong>：${wageAct} ｜ <strong>雇佣判定</strong>：${hireOk}</div>
        <div><strong>估算工作满意度</strong>：<code>${jobSat.toFixed(0)}</code> → ${jobSat < 0 ? "<span class='neg'>成为求职者 (Jobseeker)，主动跳槽/迁移！</span>" : "<span class='pos'>岗位稳定，不会主动离职</span>"}</div>
        <div style="font-size:11.5px;color:var(--ink-muted);margin-top:4px">注：总雇员 ≥200 人时，劳动力 &lt;50 的零星 Pop 会被调薪评估自动忽略。</div>
      `;
    }
    ["c1-btype", "c1-margin", "c1-emp", "c1-sol", "c1-expsol", "c1-foreign", "c1-afford", "c1-hiqual"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcWage);
      document.getElementById(id)?.addEventListener("change", calcWage);
    });
    calcWage();

    // Calc 2: Character Ideology Probability Simulator (5 presets + separate hist prominence)
    const IDEO_PRESETS = {
      trad: { base: 100, step: 17, maxDis: 8, note: "传统主义者：每条顺逆法 ±17" },
      rep: { base: 100, step: 25, maxDis: 8, note: "共和主义者：每条顺逆法 ±25" },
      rad: { base: 100, step: 9, maxDis: 6, note: "激进主义者：每组 OR 法律 ±9（上限 6 组）" },
      mlib: { base: 100, step: 7, maxDis: 8, note: "市场自由派：每条顺逆法 ±7（须证券交易所且实业家非边缘）" },
      mod: { base: 50, step: 0, maxDis: 8, note: "温和主义者：基础 50 + 100×效忠率（不受常规顺逆法律步长影响）" },
    };
    const presetSel = document.getElementById("c2-preset");
    presetSel?.addEventListener("change", () => {
      const cfg = IDEO_PRESETS[presetSel.value] || IDEO_PRESETS.trad;
      document.getElementById("c2-base").value = cfg.base;
      calcIdeo();
    });

    function calcIdeo() {
      const out = document.getElementById("c2-out");
      if (!out) return;
      const cfg = IDEO_PRESETS[presetSel?.value || "trad"] || IDEO_PRESETS.trad;
      const baseT = parseFloat(document.getElementById("c2-base").value);
      const disLaws = Math.min(cfg.maxDis, parseInt(document.getElementById("c2-dis").value, 10));
      const favLaws = parseInt(document.getElementById("c2-fav").value, 10);
      const mvPress = parseFloat(document.getElementById("c2-mv").value) / 100;
      const normProm = parseFloat(document.getElementById("c2-prom").value);
      const histProm = parseFloat(document.getElementById("c2-hprom")?.value || "0");
      const otherPool = parseFloat(document.getElementById("c2-other").value);

      document.getElementById("c2-base-v").textContent = `${baseT}`;
      document.getElementById("c2-dis-v").textContent = `${disLaws} 条 (+${disLaws * cfg.step})`;
      document.getElementById("c2-fav-v").textContent = `${favLaws} 条 (-${favLaws * cfg.step})`;
      document.getElementById("c2-mv-v").textContent = `${Math.round(mvPress * 100)}% (+${Math.round(mvPress * 1000)})`;
      document.getElementById("c2-prom-v").textContent = `普 ${normProm} / 史 ${histProm} (×2=${histProm * 2})`;
      document.getElementById("c2-other-v").textContent = otherPool === 0 ? "0 (仅看绝对权重)" : `${otherPool} 总权`;

      const scriptW = Math.max(0, baseT + disLaws * cfg.step - favLaws * cfg.step);
      const mvW = mvPress * 1000;
      const promW = normProm + histProm * 2.0;
      const targetW = scriptW + mvW + promW;
      const totalW = targetW + otherPool;
      const pct = otherPool > 0 && totalW > 0 ? (targetW / totalW) * 100 : null;

      out.innerHTML = `
        <div style="font-size:12px;color:var(--ink-muted);margin-bottom:4px">${esc(cfg.note)}</div>
        <div><strong>目标意识形态总权重</strong> = 脚本 <code>${scriptW.toFixed(0)}</code> + 运动压力 <code>+${mvW.toFixed(0)}</code> + 候选人声望 <code>+${promW.toFixed(0)}</code> = <strong><code>${targetW.toFixed(0)}</code></strong></div>
        ${pct !== null
          ? `<div class="bar-track"><div class="bar-seg" style="width:${pct.toFixed(1)}%;background:var(--accent-2)"></div></div><div><strong>估算抽中概率 = <span class="pos" style="font-size:17px">${pct.toFixed(1)}%</span></strong>（对手池总权重 ${otherPool}）</div>`
          : `<div style="margin-top:6px;font-size:12.5px;color:var(--ink-muted)">对手池总权重设为 0（分母未知）：请拉高对手总权重以估算归一化概率。</div>`}
      `;
    }
    ["c2-base", "c2-dis", "c2-fav", "c2-mv", "c2-prom", "c2-hprom", "c2-other"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcIdeo);
      document.getElementById(id)?.addEventListener("change", calcIdeo);
    });
    calcIdeo();

    // Calc 3: Treaty Break Infamy (in days + withdrawal vs breach)
    function calcBreak() {
      const out = document.getElementById("c3-out");
      if (!out) return;
      const remDays = parseInt(document.getElementById("c3-rem").value, 10);
      const remY = remDays / 365;
      const type = document.getElementById("c3-type").value;
      document.getElementById("c3-rem-v").textContent = remDays === 0 ? "已到期 (0 天)" : `剩余 ${remDays.toLocaleString()} 天 (${remY.toFixed(1)} 年)`;

      let inf = 0, rel = 0, note = "";
      if (remDays === 0) {
        if (type === "alliance" || type === "defensive") {
          note = "约束期已到期！无违约恶名与违约关系暴跌，但退出依然执行条款本身的 on_withdrawal（触发 12 个月双向停战）！";
        } else {
          note = "约束期已到期！自由退出无任何恶名或违约惩罚。";
        }
      } else if (type === "alliance") {
        inf = Math.max(10, Math.min(50, 3 * Math.max(1, Math.ceil(remY))));
        rel = -Math.max(10, Math.min(80, 10 * Math.max(1, Math.ceil(remY))));
        note = "另触发 12 个月双向停战 + 亲外游说团 -4 安抚度";
      } else if (type === "defensive") {
        inf = Math.max(5, Math.min(35, 2 * Math.max(1, Math.ceil(remY))));
        rel = -Math.max(10, Math.min(50, 8 * Math.max(1, Math.ceil(remY))));
        note = "另触发 12 个月双向停战与关系惩罚";
      } else if (type === "money") {
        inf = Math.max(5, Math.min(20, 1 * Math.max(1, Math.ceil(remY))));
        rel = -10;
        note = "若因无法履约冻结则不撕毁但暂停双方履约";
      } else {
        inf = Math.max(5, Math.min(25, 1.5 * Math.max(1, Math.ceil(remY))));
        rel = -20;
        note = "提前强撕将触发对应条款违约恶名与关系扣减";
      }
      out.innerHTML = `
        <div><strong>违约恶名</strong>：<span class="${inf > 0 ? "neg" : "pos"}">+${inf.toFixed(1)}</span> ｜ <strong>违约关系惩罚</strong>：<span class="${rel < 0 ? "neg" : "pos"}">${rel}</span></div>
        <div style="font-size:12.5px;color:var(--ink-muted);margin-top:4px">${note}</div>
      `;
    }
    ["c3-rem", "c3-type"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcBreak);
      document.getElementById(id)?.addEventListener("change", calcBreak);
    });
    calcBreak();

    // Calc 4: 1.15 Naval Hit Chance & Fleet Screening vs Single-Ship Vulnerability
    function calcNaval() {
      const out = document.getElementById("c4-out");
      if (!out) return;
      const spd = parseFloat(document.getElementById("c4-spd").value);
      const vis = parseFloat(document.getElementById("c4-vis").value);
      const acc = parseFloat(document.getElementById("c4-acc").value);
      const scr = parseFloat(document.getElementById("c4-scr").value);
      const fleetVuln = parseFloat(document.getElementById("c4-vuln").value);
      const shipVuln = parseFloat(document.getElementById("c4-svuln")?.value || "48");

      document.getElementById("c4-spd-v").textContent = `${spd}`;
      document.getElementById("c4-vis-v").textContent = `${vis}`;
      document.getElementById("c4-acc-v").textContent = `${acc}`;
      document.getElementById("c4-scr-v").textContent = `护 ${scr} / 队易 ${fleetVuln}`;
      if (document.getElementById("c4-svuln-v")) document.getElementById("c4-svuln-v").textContent = `${shipVuln}`;

      const effSpd = spd - vis / 15;
      const miss = Math.max(0.05, Math.min(0.9, 0.5 + 0.03 * (effSpd - acc * 5)));
      const hit = (1 - miss) * 100;
      const scrCov = fleetVuln > 0 ? Math.min(1, scr / fleetVuln) : 1;
      const divert = scrCov * 90;
      const extraDmg = shipVuln * (1 - scrCov);
      out.innerHTML = `
        <div><strong>最终命中率</strong>：<span class="pos">${hit.toFixed(1)}%</span>（未命中 ${(miss * 100).toFixed(1)}%，锁死 10%–95%）</div>
        <div><strong>舰队护航覆盖率</strong>：<code>${(scrCov * 100).toFixed(0)}%</code> → 替主力舰转移 <strong>${divert.toFixed(1)}%</strong> 集火</div>
        <div><strong>该单舰(易损 ${shipVuln}) 无护航额外增伤</strong>：<code>+${extraDmg.toFixed(1)}%</code>（满护航清零）</div>
      `;
    }
    ["c4-spd", "c4-vis", "c4-acc", "c4-scr", "c4-vuln", "c4-svuln"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcNaval);
    });
    calcNaval();
  }

  // ============================================================
  // 6. INTERACTIVE CAUSAL ATLAS (map.html) — Border-Clipped Arrows
  // ============================================================
  function initMap() {
    const svg = document.getElementById("map-svg");
    const detail = document.getElementById("map-detail");
    const filter = document.getElementById("map-pillar-filter");
    const graph = window.__VIC3_GRAPH__;
    if (!svg || !detail || !graph) return;

    const pColors = Object.fromEntries(graph.pillars.map((p) => [p.id, p.color]));
    const nodeById = Object.fromEntries(graph.nodes.map((n) => [n.id, n]));
    const W = 172, H = 56;

    function clipToRect(ax, ay, bx, by) {
      const dx = bx - ax, dy = by - ay;
      if (dx === 0 && dy === 0) return [ax, ay, bx, by];
      const hw = W / 2 + 4, hh = H / 2 + 4;
      const tA = Math.min(dx !== 0 ? hw / Math.abs(dx) : 1, dy !== 0 ? hh / Math.abs(dy) : 1);
      const tB = Math.min(dx !== 0 ? hw / Math.abs(dx) : 1, dy !== 0 ? hh / Math.abs(dy) : 1);
      return [ax + dx * tA, ay + dy * tA, bx - dx * tB, by - dy * tB];
    }

    const defs = `<defs><marker id="m-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="#8a7a64"/></marker></defs>`;
    const edgesSvg = graph.edges
      .map((e, i) => {
        const a = nodeById[e.from], b = nodeById[e.to];
        if (!a || !b) return "";
        const [x1, y1, x2, y2] = clipToRect(a.x + W / 2, a.y + H / 2, b.x + W / 2, b.y + H / 2);
        return `<line class="map-edge" data-eidx="${i}" data-from="${e.from}" data-to="${e.to}" x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="#9a8b76" stroke-width="1.6" opacity="0.6" marker-end="url(#m-arr)"/>`;
      })
      .join("");
    const nodesSvg = graph.nodes
      .map((n) => {
        const col = pColors[n.pillar] || "#1c4e6f";
        return `<g class="map-node" data-nid="${n.id}" data-pillar="${n.pillar}" transform="translate(${n.x},${n.y})">
          <rect width="${W}" height="${H}" rx="9" fill="var(--surface)" stroke="${col}" stroke-width="2"/>
          <rect width="6" height="${H}" rx="3" fill="${col}"/>
          <text x="15" y="24" font-size="12.5" font-weight="700" fill="var(--ink)">${esc(n.zh)}</text>
          <text x="15" y="42" font-size="10" fill="var(--ink-muted)">${esc(n.tag)}</text>
        </g>`;
      })
      .join("");
    svg.innerHTML = defs + edgesSvg + nodesSvg;

    function selectNode(nid) {
      const n = nodeById[nid];
      if (!n) return;
      if (filter && filter.value !== "all" && filter.value !== n.pillar) filter.value = "all";
      const ins = graph.edges.filter((e) => e.to === nid);
      const outs = graph.edges.filter((e) => e.from === nid);
      const rel = new Set([nid, ...ins.map((e) => e.from), ...outs.map((e) => e.to)]);

      svg.querySelectorAll(".map-node").forEach((el) => el.classList.toggle("dimmed", !rel.has(el.getAttribute("data-nid"))));
      svg.querySelectorAll(".map-edge").forEach((el) => {
        const f = el.getAttribute("data-from"), t = el.getAttribute("data-to");
        el.classList.remove("active-in", "active-out", "dimmed");
        if (t === nid) el.classList.add("active-in");
        else if (f === nid) el.classList.add("active-out");
        else el.classList.add("dimmed");
      });

      detail.innerHTML = `
        <span class="pillar-badge" style="background:${pColors[n.pillar]}">${esc(graph.pillars.find((p) => p.id === n.pillar)?.zh || "")}</span>
        <h3 style="margin:8px 0 4px;font-family:var(--font-serif)">${esc(n.zh)}</h3>
        <p style="font-size:13px;color:var(--ink-muted);margin:0 0 10px">${esc(n.desc)}</p>
        <div class="formula-box" style="font-size:12.5px;padding:8px 10px;margin:8px 0">${esc(n.formula)}</div>
        <h4 style="margin:12px 0 6px;font-size:12px;color:#1a7a4c">↑ 上游决定因素 (${ins.length})</h4>
        <div style="display:flex;flex-wrap:wrap;gap:5px">${ins.map((e) => `<button type="button" class="btn-pill" style="padding:3px 8px;font-size:12px" data-pick="${e.from}">${esc(nodeById[e.from]?.zh)}</button>`).join("") || "<span style='font-size:12px;color:var(--ink-muted)'>源头节点</span>"}</div>
        <h4 style="margin:12px 0 6px;font-size:12px;color:#b52b3b">↓ 下游受影响系统 (${outs.length})</h4>
        <div style="display:flex;flex-wrap:wrap;gap:5px">${outs.map((e) => `<button type="button" class="btn-pill" style="padding:3px 8px;font-size:12px" data-pick="${e.to}">${esc(nodeById[e.to]?.zh)}</button>`).join("") || "<span style='font-size:12px;color:var(--ink-muted)'>终端结果</span>"}</div>
        <div style="margin-top:14px"><a href="${esc(n.href)}" class="btn-pill primary">进入对应精讲章节 →</a></div>
      `;
      detail.querySelectorAll("[data-pick]").forEach((b) => b.addEventListener("click", () => selectNode(b.getAttribute("data-pick"))));
    }

    svg.querySelectorAll(".map-node").forEach((el) => el.addEventListener("click", () => selectNode(el.getAttribute("data-nid"))));
    filter?.addEventListener("change", () => {
      const p = filter.value;
      svg.querySelectorAll(".map-node").forEach((el) => el.classList.toggle("dimmed", p !== "all" && el.getAttribute("data-pillar") !== p));
      svg.querySelectorAll(".map-edge").forEach((el) => {
        el.classList.remove("active-in", "active-out");
        const f = nodeById[el.getAttribute("data-from")], t = nodeById[el.getAttribute("data-to")];
        const show = p === "all" || (f && f.pillar === p) || (t && t.pillar === p);
        el.classList.toggle("dimmed", !show);
      });
    });
  }

  // ============================================================
  // 7. GLOSSARY PAGE (621 Bilingual Game Concepts with Pagination)
  // ============================================================
  function initGlossary() {
    const grid = document.getElementById("gloss-grid");
    const search = document.getElementById("gloss-search");
    const count = document.getElementById("gloss-count");
    const pagerEl = document.getElementById("gloss-pager");
    const items = window.__VIC3_GLOSSARY__ || [];
    if (!grid) return;

    const urlQ = new URLSearchParams(location.search).get("q");
    if (urlQ && search) search.value = urlQ;

    let gPage = 1;
    const G_PAGE_SIZE = 60;

    function render() {
      const groups = expandGroups(search?.value || "");
      const hits = items.filter((g) => {
        if (!groups.length) return true;
        const hay = `${g.zh} ${g.en} ${g.id} ${g.desc}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });
      const total = hits.length;
      const maxPage = Math.max(1, Math.ceil(total / G_PAGE_SIZE));
      if (gPage > maxPage) gPage = maxPage;
      const slice = hits.slice((gPage - 1) * G_PAGE_SIZE, gPage * G_PAGE_SIZE);

      if (count) count.textContent = `显示 ${slice.length} / 共 ${total} 条（第 ${gPage}/${maxPage} 页）`;
      grid.innerHTML = slice
        .map(
          (g) => `<article class="gloss-card" id="${esc(g.id)}">
          <h4><span>${esc(g.zh)}</span><small>${esc(g.en)}</small></h4>
          <code style="font-size:11px">${esc(g.id)}</code>
          <p>${esc(g.desc)}</p>
        </article>`
        )
        .join("");

      if (pagerEl) {
        if (maxPage > 1) {
          pagerEl.hidden = false;
          pagerEl.innerHTML = `
            <span>第 ${gPage} / ${maxPage} 页（共 ${total} 条）</span>
            <div style="display:flex;gap:8px">
              <button type="button" class="btn-pill" id="gp-prev" ${gPage <= 1 ? "disabled" : ""}>← 上一页</button>
              <button type="button" class="btn-pill" id="gp-next" ${gPage >= maxPage ? "disabled" : ""}>下一页 →</button>
            </div>`;
          pagerEl.querySelector("#gp-prev")?.addEventListener("click", () => { gPage--; render(); window.scrollTo({ top: 0, behavior: "smooth" }); });
          pagerEl.querySelector("#gp-next")?.addEventListener("click", () => { gPage++; render(); window.scrollTo({ top: 0, behavior: "smooth" }); });
        } else {
          pagerEl.hidden = true;
        }
      }
    }
    search?.addEventListener("input", () => { gPage = 1; render(); });
    render();
  }

  // ============================================================
  // 8. CORE METRICS & MODIFIER SOURCES REVERSE-LOOKUP (metrics.html)
  // ============================================================
  function initMetrics() {
    const data = window.__VIC3_METRICS__;
    const stackEl = document.getElementById("metrics-stack");
    const modTbody = document.getElementById("mod-tbody");
    if (!data || !stackEl) return;

    const pLabels = {
      population: ["人口与阶层", "var(--p-population)"],
      economy: ["市场、产业与公司", "var(--p-economy)"],
      politics: ["政治、运动与立法", "var(--p-politics)"],
      diplomacy: ["外交与集团", "var(--p-diplomacy)"],
      military: ["陆海军事", "var(--p-military)"],
      culture: ["文化与接纳", "var(--p-culture)"],
    };

    const tabBtns = document.querySelectorAll("[data-metrics-tab]");
    const panels = document.querySelectorAll("[data-metrics-panel]");
    const metSearch = document.getElementById("met-search");
    const metPillar = document.getElementById("met-pillar");
    const metCount = document.getElementById("met-count");
    const expandAllBtn = document.getElementById("met-expand-all");

    const modSearch = document.getElementById("mod-search");
    const modScope = document.getElementById("mod-scope");
    const modCount = document.getElementById("mod-count");
    const modPager = document.getElementById("mod-pager");

    const openSet = new Set(["trade_advantage", "mapi", "throughput"]);
    let highlightId = "";
    let modPage = 1;
    const MOD_PAGE_SIZE = 50;
    const openMods = new Set();

    function switchTab(tabId) {
      tabBtns.forEach((b) => b.classList.toggle("active", b.getAttribute("data-metrics-tab") === tabId));
      panels.forEach((p) => { p.hidden = p.getAttribute("data-metrics-panel") !== tabId; });
    }
    tabBtns.forEach((b) => b.addEventListener("click", () => switchTab(b.getAttribute("data-metrics-tab"))));

    function renderFlagships() {
      const groups = expandGroups(metSearch?.value || "");
      const pil = metPillar?.value || "all";
      const list = data.flagships.filter((m) => {
        if (pil !== "all" && m.pillar !== pil) return false;
        if (!groups.length) return true;
        const srcTxt = m.groups.map((g) => g.cat + " " + g.items.map((i) => `${i.zh} ${i.val} ${i.mod_zh || ""} ${i.mod_key || ""}`).join(" ")).join(" ");
        const hay = `${m.id} ${m.zh} ${m.en} ${m.base} ${m.formula} ${m.desc} ${srcTxt}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });
      if (metCount) metCount.textContent = `显示 ${list.length} / ${data.flagships.length} 项核心数值`;

      stackEl.innerHTML = list
        .map((m) => {
          const isOpen = openSet.has(m.id) || groups.length > 0;
          const [pzh, pcol] = pLabels[m.pillar] || ["系统", "var(--accent)"];
          const grpHtml = m.groups
            .map((g) => {
              const rows = g.items
                .map((it) => {
                  const lbl = it.href ? `<a href="${esc(it.href)}">${esc(it.zh)}</a>` : esc(it.zh);
                  const sub = it.mod_zh && it.mod_zh !== it.zh ? `<div style="font-size:11px;color:var(--ink-muted)">${esc(it.mod_zh)}</div>` : "";
                  return `<div class="metric-src-row"><div>${lbl}${sub}</div><span class="metric-src-val">${esc(it.val)}</span></div>`;
                })
                .join("");
              return `<div class="metric-group-box"><h5><span>${esc(g.cat)}</span><span class="tag-pill">${g.count} 条</span></h5>${rows}</div>`;
            })
            .join("");

          return `<article class="metric-card${highlightId === m.id ? " highlight" : ""}" id="${esc(m.id)}">
            <button type="button" class="metric-head" data-toggle-metric="${esc(m.id)}">
              <div>
                <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:4px">
                  <span class="pillar-badge" style="background:${pcol}">${esc(pzh)}</span>
                  <span class="tag-pill">${esc(m.scope)}</span>
                  <span class="tag-pill ok">${m.total_sources} 条来源</span>
                </div>
                <h3>${esc(m.zh)}</h3>
                <div class="metric-meta"><span><strong>基准：</strong>${esc(m.base)}</span></div>
              </div>
              <span class="btn-pill" style="flex-shrink:0">${isOpen ? "收起 ▲" : "展开来源 ▼"}</span>
            </button>
            <div class="metric-body"${isOpen ? "" : " hidden"}>
              <p style="margin:12px 0 8px;font-size:13.5px">${esc(m.desc)}</p>
              <div class="formula-box" style="font-size:13px;margin:8px 0 10px">${esc(m.formula)}</div>
              <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:6px">
                <a href="${esc(m.chapter_href)}" class="btn-pill primary">阅读精讲：${esc(m.chapter_lbl)} →</a>
                ${(m.matched_keys || []).slice(0, 6).map((k) => `<code style="font-size:11px">${esc(k)}</code>`).join("")}
              </div>
              <div class="metric-groups">${grpHtml}</div>
            </div>
          </article>`;
        })
        .join("");

      stackEl.querySelectorAll("[data-toggle-metric]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const id = btn.getAttribute("data-toggle-metric");
          if (openSet.has(id)) openSet.delete(id);
          else openSet.add(id);
          renderFlagships();
        });
      });
    }

    function jumpToMetric(id) {
      if (!data.flagships.some((m) => m.id === id)) return;
      switchTab("flagships");
      if (metPillar) metPillar.value = "all";
      if (metSearch) metSearch.value = "";
      openSet.add(id);
      highlightId = id;
      renderFlagships();
      const el = document.getElementById(id);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    document.querySelectorAll("[data-metric-jump]").forEach((a) => {
      a.addEventListener("click", (e) => {
        e.preventDefault();
        const id = a.getAttribute("data-metric-jump");
        history.replaceState(null, "", "#" + id);
        jumpToMetric(id);
      });
    });

    expandAllBtn?.addEventListener("click", () => {
      if (openSet.size >= data.flagships.length) openSet.clear();
      else data.flagships.forEach((m) => openSet.add(m.id));
      renderFlagships();
    });
    metSearch?.addEventListener("input", renderFlagships);
    metPillar?.addEventListener("change", renderFlagships);

    function renderAllMods() {
      if (!modTbody) return;
      const groups = expandGroups(modSearch?.value || "");
      const sc = modScope?.value || "all";
      const hits = data.all_mods.filter((m) => {
        if (sc !== "all" && m.scope !== sc) return false;
        if (!groups.length) return true;
        if (!m._hay) {
          m._hay = `${m.zh} ${m.en} ${m.key} ${m.scope} ${m.preview} ${m.sources.map((s) => `${s.cat} ${s.zh} ${s.val}`).join(" ")}`.toLowerCase();
        }
        return groups.every((alts) => alts.some((a) => m._hay.includes(a)));
      });
      const total = hits.length;
      const maxPage = Math.max(1, Math.ceil(total / MOD_PAGE_SIZE));
      if (modPage > maxPage) modPage = maxPage;
      const slice = hits.slice((modPage - 1) * MOD_PAGE_SIZE, modPage * MOD_PAGE_SIZE);
      if (modCount) modCount.textContent = `显示 ${slice.length} / 共 ${total} 项（第 ${modPage}/${maxPage} 页）`;

      modTbody.innerHTML = slice
        .map((m) => {
          const isOpen = openMods.has(m.key);
          const baseRow = `<tr class="mod-row-clickable" data-mod-key="${esc(m.key)}">
            <td><strong>${esc(m.zh)}</strong><div style="font-size:11px;color:var(--ink-muted)">${esc(m.en)}</div></td>
            <td><code style="font-size:11.5px">${esc(m.key)}</code></td>
            <td><span class="tag-pill">${esc(m.scope)}</span></td>
            <td style="font-family:var(--font-mono);font-weight:700">${m.count}</td>
            <td style="font-size:12.5px;color:var(--ink-muted)">${esc(m.preview)} ${isOpen ? "▲" : "▼"}</td>
          </tr>`;
          if (!isOpen) return baseRow;
          const srcChips = m.sources
            .map((s) => {
              const nm = s.href ? `<a href="${esc(s.href)}">${esc(s.zh)}</a>` : esc(s.zh);
              return `<span class="tag-pill" style="padding:3px 8px;font-size:12px"><strong>[${esc(s.cat)}]</strong> ${nm} <span style="color:var(--accent-2);font-family:var(--font-mono)">${esc(s.val)}</span></span>`;
            })
            .join(" ");
          return baseRow + `<tr class="mod-detail-row"><td colspan="5"><div style="display:flex;flex-wrap:wrap;gap:6px">${srcChips}</div></td></tr>`;
        })
        .join("");

      modTbody.querySelectorAll("[data-mod-key]").forEach((tr) => {
        tr.addEventListener("click", () => {
          const k = tr.getAttribute("data-mod-key");
          if (openMods.has(k)) openMods.delete(k);
          else openMods.add(k);
          renderAllMods();
        });
      });

      if (modPager) {
        if (maxPage > 1) {
          modPager.hidden = false;
          modPager.innerHTML = `
            <span>第 ${modPage} / ${maxPage} 页（共 ${total} 项修正词条）</span>
            <div style="display:flex;gap:8px">
              <button type="button" class="btn-pill" id="mp-prev" ${modPage <= 1 ? "disabled" : ""}>← 上一页</button>
              <button type="button" class="btn-pill" id="mp-next" ${modPage >= maxPage ? "disabled" : ""}>下一页 →</button>
            </div>`;
          modPager.querySelector("#mp-prev")?.addEventListener("click", () => { modPage--; renderAllMods(); });
          modPager.querySelector("#mp-next")?.addEventListener("click", () => { modPage++; renderAllMods(); });
        } else {
          modPager.hidden = true;
        }
      }
    }

    modSearch?.addEventListener("input", () => { modPage = 1; renderAllMods(); });
    modScope?.addEventListener("change", () => { modPage = 1; renderAllMods(); });

    renderFlagships();
    renderAllMods();

    const initHash = location.hash.replace(/^#/, "");
    if (initHash === "allmods") switchTab("allmods");
    else if (initHash) setTimeout(() => jumpToMetric(initHash), 50);

    window.addEventListener("hashchange", () => {
      const h = location.hash.replace(/^#/, "");
      if (h === "allmods") switchTab("allmods");
      else if (h) jumpToMetric(h);
    });
  }

  // ============================================================
  // 9. ACHIEVEMENTS ROADMAP & TRACKER (achievements.html)
  // ============================================================
  function initAchievements() {
    const data = window.__VIC3_ACHIEVEMENTS__;
    const tbody = document.getElementById("ach-runs-tbody");
    if (!data || !tbody) return;

    const STORAGE_KEY = "vic3_ach_done_runs";
    let doneSet = new Set();
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      if (Array.isArray(saved)) doneSet = new Set(saved.map(Number));
    } catch (_) {}

    function saveDone() {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(doneSet)));
      } catch (_) {}
    }

    const tabBtns = document.querySelectorAll("[data-ach-tab]");
    const panels = document.querySelectorAll("[data-ach-panel]");
    function switchTab(id) {
      tabBtns.forEach((b) => b.classList.toggle("active", b.getAttribute("data-ach-tab") === id));
      panels.forEach((p) => { p.hidden = p.getAttribute("data-ach-panel") !== id; });
    }
    tabBtns.forEach((b) => b.addEventListener("click", () => switchTab(b.getAttribute("data-ach-tab"))));

    const progText = document.getElementById("ach-progress-text");
    const barBase = document.getElementById("ach-bar-base");
    const barNew = document.getElementById("ach-bar-new");
    const resetBtn = document.getElementById("ach-reset-btn");

    const searchEl = document.getElementById("ach-search");
    const phaseSel = document.getElementById("ach-phase");
    const diffSel = document.getElementById("ach-diff");
    const flagSel = document.getElementById("ach-flag");
    const countEl = document.getElementById("ach-count");

    function updateProgress() {
      let newAch = 0;
      data.runs.forEach((r) => {
        if (doneSet.has(r.num)) newAch += r.achievements.length;
      });
      const base = data.summary.unlocked;
      const total = data.summary.total;
      const cur = base + newAch;
      const pct = ((cur / total) * 100).toFixed(1);
      if (progText) {
        progText.textContent = `总进度：${cur} / ${total}（${pct}%） · 路线图已完成 ${doneSet.size} / ${data.runs.length} 档（新收割 ${newAch} / ${data.summary.remaining} 项）`;
      }
      if (barBase) barBase.style.width = `${((base / total) * 100).toFixed(2)}%`;
      if (barNew) barNew.style.width = `${((newAch / total) * 100).toFixed(2)}%`;
    }

    function renderRuns() {
      const groups = expandGroups(searchEl?.value || "");
      const ph = phaseSel?.value || "all";
      const df = diffSel?.value || "all";
      const fl = flagSel?.value || "all";

      const list = data.runs.filter((r) => {
        if (ph !== "all" && r.phase !== ph) return false;
        if (df !== "all" && String(r.diff) !== df) return false;
        if (fl === "todo" && doneSet.has(r.num)) return false;
        if (fl === "done" && !doneSet.has(r.num)) return false;
        if (fl === "tweak" && !r.has_tweak) return false;
        if (fl === "sl" && !r.is_sl) return false;
        if (!groups.length) return true;
        const achHay = r.achievements.map((a) => `${a.name} ${a.id}`).join(" ");
        const hay = `${r.order} ${r.country} ${r.country_note} ${r.phase_title} ${achHay} ${r.strategy}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });

      const shownAch = list.reduce((acc, r) => acc + r.achievements.length, 0);
      if (countEl) countEl.textContent = `显示 ${list.length} / ${data.runs.length} 档（含 ${shownAch} 项成就）`;

      tbody.innerHTML = list
        .map((r) => {
          const checked = doneSet.has(r.num);
          const badges = [
            r.is_sl ? `<span class="tag-pill event">💾 可 S/L 省档</span>` : "",
            r.has_tweak ? `<span class="tag-pill je">🔧 含改条件建议</span>` : "",
          ].filter(Boolean).join(" ");
          const achHtml = r.achievements
            .map((a, idx) => `<div style="margin-bottom:3px">${idx + 1}. <strong>${esc(a.name)}</strong>${a.tweak ? ' <span class="tag-pill je" style="padding:0 5px">🔧</span>' : ""}${a.id ? ` <code style="font-size:11px">${esc(a.id)}</code>` : ""}</div>`)
            .join("");
          return `<tr id="run-${r.num}" class="${checked ? "ach-row-done" : ""}">
            <td style="text-align:center"><input type="checkbox" class="ach-check" data-run-num="${r.num}" ${checked ? "checked" : ""} aria-label="标记第 ${r.num} 档完成"></td>
            <td style="font-family:var(--font-mono);font-weight:700">${esc(r.order)}<div style="font-size:10.5px;color:var(--ink-muted);font-weight:400">${esc(r.phase_title.replace(/：.*/, ""))}</div></td>
            <td style="white-space:nowrap;color:#b06c1d;font-size:13px">${esc(r.stars)}</td>
            <td><strong>${esc(r.country)}</strong>${r.country_note ? `<div style="font-size:11.5px;color:var(--ink-muted)">${esc(r.country_note)}</div>` : ""}${badges ? `<div style="margin-top:3px">${badges}</div>` : ""}</td>
            <td style="white-space:nowrap">${esc(r.duration)}</td>
            <td style="font-size:12.8px">${achHtml}</td>
            <td style="font-size:12.8px;line-height:1.55">${esc(r.strategy)}</td>
          </tr>`;
        })
        .join("");

      tbody.querySelectorAll(".ach-check").forEach((cb) => {
        cb.addEventListener("change", () => {
          const n = parseInt(cb.getAttribute("data-run-num"), 10);
          if (cb.checked) doneSet.add(n);
          else doneSet.delete(n);
          saveDone();
          updateProgress();
          const tr = cb.closest("tr");
          if (tr) tr.classList.toggle("ach-row-done", cb.checked);
        });
      });
    }

    // Tab 2: DLC progress, S/L branches, findings
    const dlcTbody = document.getElementById("ach-dlc-tbody");
    if (dlcTbody) {
      dlcTbody.innerHTML =
        data.dlc_progress
          .map((d) => `<tr>
            <td><strong>${esc(d.dlc)}</strong></td>
            <td><code style="font-size:11.5px">${esc(d.file)}</code></td>
            <td class="num">${d.unlocked}</td>
            <td class="num">${d.total}</td>
            <td class="num"><strong>${d.remaining}</strong></td>
            <td><span class="tag-pill ${d.remaining === 0 ? "ok" : ""}">${esc(d.status)}</span></td>
          </tr>`)
          .join("") +
        `<tr style="font-weight:700;background:var(--surface-2)">
          <td>合计</td><td>10 份成就文件</td><td class="num">${data.summary.unlocked}</td><td class="num">${data.summary.total}</td><td class="num">${data.summary.remaining}</td><td>覆盖率核验：88 / 88</td>
        </tr>`;
    }
    const slTbody = document.getElementById("ach-sl-tbody");
    if (slTbody) {
      slTbody.innerHTML = data.sl_branches
        .map((b) => `<tr><td><strong>${esc(b.country)}</strong></td><td>${esc(b.route_a)}</td><td>${esc(b.route_b)}</td><td style="font-size:12.8px">${esc(b.save_point)}</td></tr>`)
        .join("");
    }
    const findList = document.getElementById("ach-findings-list");
    if (findList) {
      findList.innerHTML = data.script_findings.map((f) => `<li>${esc(f)}</li>`).join("");
    }

    // Tab 3: Mod tweaks
    const twTbody = document.getElementById("ach-tweaks-tbody");
    const twSearch = document.getElementById("ach-tw-search");
    const twTier = document.getElementById("ach-tw-tier");
    function renderTweaks() {
      if (!twTbody) return;
      const groups = expandGroups(twSearch?.value || "");
      const tf = twTier?.value || "all";
      const rows = data.tweaks.filter((t) => {
        if (tf !== "all" && t.tier !== tf) return false;
        if (!groups.length) return true;
        const hay = `${t.name} ${t.id} ${t.file} ${t.reason} ${t.advice}`.toLowerCase();
        return groups.every((alts) => alts.some((a) => hay.includes(a)));
      });
      twTbody.innerHTML = rows
        .map((t) => `<tr>
          <td class="num">${t.num}</td>
          <td><span class="tag-pill ${t.tier.includes("强烈") ? "locked" : "je"}">${esc(t.tier.replace(/（.*/, ""))}</span></td>
          <td><strong>${esc(t.name)}</strong><div style="font-size:11px;color:var(--ink-muted)"><code>${esc(t.id)}</code></div></td>
          <td><code style="font-size:11.5px">${esc(t.file)}</code></td>
          <td style="font-size:12.8px">${esc(t.reason)}</td>
          <td style="font-size:12.8px">${esc(t.advice)}</td>
        </tr>`)
        .join("");
    }

    searchEl?.addEventListener("input", renderRuns);
    phaseSel?.addEventListener("change", renderRuns);
    diffSel?.addEventListener("change", renderRuns);
    flagSel?.addEventListener("change", renderRuns);
    twSearch?.addEventListener("input", renderTweaks);
    twTier?.addEventListener("change", renderTweaks);
    resetBtn?.addEventListener("click", () => {
      if (!doneSet.size) return;
      doneSet.clear();
      saveDone();
      updateProgress();
      renderRuns();
    });

    updateProgress();
    renderRuns();
    renderTweaks();

    const initHash = location.hash.replace(/^#/, "");
    if (initHash.startsWith("run-")) {
      const el = document.getElementById(initHash);
      if (el) {
        el.style.outline = "2px solid var(--accent-2)";
        setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "center" }), 60);
      }
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    const kind = document.body.getAttribute("data-page");
    if (kind === "metrics") initMetrics();
    else if (kind === "achievements") initAchievements();
    else if (kind === "econ-model") initEconModel();
    else if (kind === "ledgers") initLedgers();
    else if (kind === "events") initEventsViewer();
    else if (kind === "pop-economy") initPopEconomy();
    else if (kind === "treaty-calc") initTreatySim();
    else if (kind === "lab") initLab();
    else if (kind === "map") initMap();
    else if (kind === "glossary") initGlossary();
  });
})();
