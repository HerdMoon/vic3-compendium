(() => {
  "use strict";
  const esc = (s) => (window.vic3EscapeHtml ? window.vic3EscapeHtml(s) : String(s ?? ""));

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
      const va = a[key];
      const vb = b[key];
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

  // ============================================================
  // 1. LEDGERS PAGE (16 Structured Tables with Detail Drawers)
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
            { k: "inputs", t: "投入商品" }, { k: "outputs", t: "产出商品" }, { k: "employment", t: "雇佣岗位" }, { k: "effects", t: "其他修正" }
          ]},
          { id: "company_types", label: "公司与繁荣 (231)", subKey: "category", cols: [
            { k: "zh", t: "公司名称" }, { k: "category", t: "类型" }, { k: "buildings", t: "核心行业" },
            { k: "prestige_goods", t: "威望商品" }, { k: "prosperity_modifier", t: "100繁荣度全国奖励" }
          ]},
        ],
      },
      {
        label: "政治与科技",
        tabs: [
          { id: "laws", label: "法律全表 (148)", subKey: "group", cols: [
            { k: "zh", t: "法律名称" }, { k: "group", t: "法律组" }, { k: "progressiveness", t: "进步度", num: true },
            { k: "institution", t: "关联机构" }, { k: "techs", t: "前置科技" }, { k: "modifier", t: "直接效果" }
          ]},
          { id: "technologies", label: "科技树 (179)", subKey: "category", cols: [
            { k: "zh", t: "科技名称" }, { k: "category", t: "领域" }, { k: "era", t: "时代", num: true },
            { k: "prereqs", t: "前置科技" }, { k: "modifier", t: "主要修正与解锁" }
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
      const pairs = Object.entries(row)
        .filter(([k, v]) => !k.endsWith("_raw") && v !== null && v !== "" && typeof v !== "object")
        .slice(0, 12);
      return `<dl class="detail-dl">${pairs
        .map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`)
        .join("")}</dl>`;
    }

    function renderTable() {
      const rawRows = ledgerCache[curTab.id] || [];
      const q = (searchEl.value || "").trim().toLowerCase();
      const sf = subEl.value || "all";

      let rows = rawRows.filter((r) => {
        if (sf !== "all" && curTab.subKey && String(r[curTab.subKey] ?? "") !== sf) return false;
        if (!q) return true;
        const hay = Object.values(r)
          .filter((v) => typeof v === "string" || typeof v === "number")
          .join(" ")
          .toLowerCase();
        return q.split(/\s+/).every((t) => hay.includes(t));
      });

      if (sortKey) {
        const colDef = curTab.cols.find((c) => c.k === sortKey);
        rows = sortRows(rows, sortKey, sortDir, !!(colDef && colDef.num));
      }

      const total = rows.length;
      const maxPage = Math.max(1, Math.ceil(total / PAGE_SIZE));
      if (page > maxPage) page = maxPage;
      const slice = rows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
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
          return `<tr class="row-expandable" data-ridx="${idx}">${tds}</tr>`;
        })
        .join("");

      tbody.querySelectorAll("tr.row-expandable").forEach((tr) => {
        tr.addEventListener("click", () => {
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
        });
      });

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

    async function switchTab(tabId) {
      const found = ALL_TABS.find((t) => t.id === tabId) || ALL_TABS[0];
      curTab = found;
      sortKey = null;
      page = 1;
      tabsEl.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.getAttribute("data-tab") === curTab.id));
      history.replaceState(null, "", "#" + curTab.id);

      if (!ledgerCache[curTab.id]) {
        tbody.innerHTML = `<tr><td colspan="${curTab.cols.length}" style="text-align:center;padding:24px;color:var(--ink-muted)">正在加载分片数据…</td></tr>`;
        await loadScriptOnce(`assets/ledgers/${curTab.id}.js`);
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

    tabsEl.querySelectorAll(".tab-btn").forEach((b) => b.addEventListener("click", () => switchTab(b.getAttribute("data-tab"))));
    searchEl.addEventListener("input", () => { page = 1; renderTable(); });
    subEl.addEventListener("change", () => { page = 1; renderTable(); });

    const initHash = location.hash.replace(/^#/, "");
    switchTab(initHash || ALL_TABS[0].id);
  }

  // ============================================================
  // 2. EVENT & JOURNAL ENTRY RELATIONSHIP VIEWER (events.html!)
  // ============================================================
  function initEventsViewer() {
    const listEl = document.getElementById("ev-list");
    const inspEl = document.getElementById("ev-inspector");
    const searchEl = document.getElementById("ev-search");
    const ctrySel = document.getElementById("ev-country");
    const kindSel = document.getElementById("ev-kind");
    const linkedOnlyEl = document.getElementById("ev-linked-only");
    const countEl = document.getElementById("ev-count");
    const chipsEl = document.getElementById("ev-country-chips");
    if (!listEl || !inspEl) return;

    const data = window.__VIC3_EVENTS_JES__;
    if (!data) return;

    const jeMap = new Map(data.jes.map((x) => [x.id, x]));
    const evMap = new Map(data.events.map((x) => [x.id, x]));
    const decMap = new Map(data.decisions.map((x) => [x.id, x]));
    const ctryNameMap = new Map(data.countries.map((c) => [c.tag, `${c.zh}(${c.tag})`]));

    const allItems = [
      ...data.jes.map((x) => ({ ...x, _key: "je:" + x.id })),
      ...data.events.map((x) => ({ ...x, _key: "event:" + x.id })),
      ...data.decisions.map((x) => ({ ...x, _key: "decision:" + x.id })),
    ];
    const itemByKey = new Map(allItems.map((x) => [x._key, x]));

    // Populate country dropdown & featured quick chips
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
    const navHistory = [];

    function getLinkCount(it) {
      return (it.events_in?.length || 0) + (it.jes_in?.length || 0) + (it.decisions_in?.length || 0) + (it.events_out?.length || 0) + (it.jes_out?.length || 0);
    }

    function selectCountry(tag) {
      ctrySel.value = tag;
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

      // Build Upstream & Downstream Nodes
      const upNodes = [];
      (it.decisions_in || []).forEach((d) => upNodes.push(renderNodeBtn("decision:" + d, "由决议触发")));
      (it.jes_in || []).forEach((j) => upNodes.push(renderNodeBtn("je:" + j, "由日志触发/脉冲")));
      (it.events_in || []).forEach((e) => upNodes.push(renderNodeBtn("event:" + e, "由前置事件触发")));
      (it.on_actions_in || []).forEach((oa) => upNodes.push(`<div class="ev-rel-node" style="cursor:default"><span class="tag-pill">OnAction</span> <code>${esc(oa)}</code></div>`));

      const downNodes = [];
      (it.jes_out || []).forEach((j) => downNodes.push(renderNodeBtn("je:" + j, "激活/关联日志")));
      (it.events_out || []).forEach((e) => downNodes.push(renderNodeBtn("event:" + e, it.pulse_events?.includes(e) ? "脉冲事件" : "触发事件")));

      function renderClauses(lines, raw, emptyMsg = "") {
        const arr = Array.isArray(lines) ? lines : (lines ? [lines] : []);
        if (!arr.length && !raw) return emptyMsg ? `<div style="font-size:12.5px;color:var(--ink-muted)">${esc(emptyMsg)}</div>` : "";
        const itemsHtml = arr
          .map((ln) => {
            const lead = (ln.match(/^(\s*)/) || ["", ""])[1].length;
            const depth = Math.min(4, Math.floor(lead / 2));
            const clean = ln.trim().replace(/^[•◦]\s*/, "");
            // Highlight 【...】 entities nicely
            const formatted = esc(clean).replace(/【([^】]+)】/g, '<strong class="clause-hl">【$1】</strong>');
            return `<li class="clause-item depth-${depth}">${formatted}</li>`;
          })
          .join("");
        const rawToggle = raw
          ? `<details class="raw-toggle"><summary>查看原始脚本</summary><pre class="script-pre">${esc(raw)}</pre></details>`
          : "";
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
              ${(o.trigger?.length || o.trigger_raw) ? `<div class="clause-sec"><div class="clause-label">触发条件</div>${renderClauses(o.trigger, o.trigger_raw)}</div>` : ""}
              ${(o.effect?.length || o.effect_raw) ? `<div class="clause-sec"><div class="clause-label">执行效果</div>${renderClauses(o.effect, o.effect_raw)}</div>` : ""}
              ${oLinks ? `<div style="margin-top:8px">${oLinks}</div>` : ""}
            </div>`;
          })
          .join("");
        bodyHtml = `
          ${it.group ? `<p style="margin:6px 0;font-size:13px"><strong>所属日志组：</strong>${esc(it.group)} (<code>${esc(it.group_id)}</code>)</p>` : ""}
          ${it.buttons?.length ? `<p style="margin:6px 0;font-size:13px"><strong>内置脚本按钮：</strong>${it.buttons.map((b) => `<span class="tag-pill je">${esc(b)}</span>`).join("")}</p>` : ""}
          ${(it.shown?.length || it.shown_raw) ? `<h4>显示条件（未激活时可见）</h4>${renderClauses(it.shown, it.shown_raw)}` : ""}
          ${(it.possible?.length || it.possible_raw) ? `<h4>激活条件（满足后正式开启）</h4>${renderClauses(it.possible, it.possible_raw)}` : ""}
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
          ${(it.trigger?.length || it.trigger_raw) ? `<h4>事件触发条件</h4>${renderClauses(it.trigger, it.trigger_raw)}` : ""}
          ${it.immediate?.length ? `<h4>触发瞬间自动效果 (Immediate)</h4>${renderClauses(it.immediate, "")}` : ""}
          ${optCards ? `<h4>事件选项与分支 (${it.options.length})</h4>${optCards}` : `<p style="color:var(--ink-muted);font-size:13px">隐藏事件或纯后台效果事件（无交互选项）</p>`}
        `;
      } else {
        bodyHtml = `
          ${(it.is_shown?.length || it.is_shown_raw) ? `<h4>决议显示条件</h4>${renderClauses(it.is_shown, it.is_shown_raw)}` : ""}
          ${(it.possible?.length || it.possible_raw) ? `<h4>决议执行条件</h4>${renderClauses(it.possible, it.possible_raw)}` : ""}
          ${(it.when_taken?.length || it.when_taken_raw) ? `<h4>执行效果</h4>${renderClauses(it.when_taken, it.when_taken_raw)}` : ""}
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
              <div style="font-size:11px;color:var(--ink-muted);margin-top:4px"><code>${esc(it.id)}</code><br>上游 ${upNodes.length} 条 · 下游 ${downNodes.length} 条</div>
            </div>
          </div>
          <div class="ev-rel-col">
            <h5>↓ 下游触发目标 (${downNodes.length})</h5>
            ${downNodes.length ? downNodes.join("") : `<div style="font-size:12px;color:var(--ink-muted)">终端节点（不直接触发后续事件或日志）</div>`}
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
      const linkedOnly = linkedOnlyEl.checked;
      const q = (searchEl.value || "").trim().toLowerCase();

      const filtered = allItems.filter((it) => {
        if (kind !== "all" && it.kind !== kind) return false;
        if (ctry === "GENERIC" && (it.countries || []).length > 0) return false;
        if (ctry !== "ALL" && ctry !== "GENERIC" && !(it.countries || []).includes(ctry)) return false;
        if (linkedOnly && getLinkCount(it) === 0) return false;
        if (q) {
          const hay = (it.zh + " " + it.en + " " + it.id + " " + (it.group || "") + " " + (it.file || "") + " " + (it.desc || "")).toLowerCase();
          if (!q.split(/\s+/).every((t) => hay.includes(t))) return false;
        }
        return true;
      });

      // Sort JEs first, then by link count descending
      filtered.sort((a, b) => {
        const ko = { je: 0, decision: 1, event: 2 };
        if (ko[a.kind] !== ko[b.kind]) return ko[a.kind] - ko[b.kind];
        return getLinkCount(b) - getLinkCount(a);
      });

      const shown = filtered.slice(0, 180);
      countEl.textContent = `匹配 ${filtered.length} 条（显示前 ${shown.length} 条）`;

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

      if (!activeKey && shown.length) openItem(shown[0]._key, false);
    }

    chipsEl.querySelectorAll(".country-chip").forEach((b) => b.addEventListener("click", () => selectCountry(b.getAttribute("data-ctry"))));
    ctrySel.addEventListener("change", () => selectCountry(ctrySel.value));
    kindSel.addEventListener("change", renderList);
    linkedOnlyEl.addEventListener("change", renderList);
    searchEl.addEventListener("input", renderList);

    const hashKey = decodeURIComponent(location.hash.replace(/^#/, ""));
    if (hashKey && itemByKey.has(hashKey)) {
      renderList();
      openItem(hashKey, false);
    } else {
      renderList();
    }
  }

  // ============================================================
  // 3. POP ECONOMY & BUY PACKAGES (pop-economy.html)
  // ============================================================
  function initPopEconomy() {
    const data = window.__VIC3_POP_ECONOMY__;
    if (!data) return;

    // 3A. Pop Ledger Calculator
    const profSel = document.getElementById("pl-prof");
    const outEl = document.getElementById("pl-out");
    if (profSel && outEl) {
      profSel.innerHTML = data.pop_types
        .map((p) => `<option value="${esc(p.id)}">${esc(p.zh)} (${esc(p.en)}) · 薪权 ${p.wage_weight} / 受抚养年薪 £${p.dependent_wage}</option>`)
        .join("");
      profSel.value = "laborers";

      const bpByW = new Map(data.buy_packages.map((b) => [b.wealth, b]));

      function recalcPopLedger() {
        const p = data.pop_types.find((x) => x.id === profSel.value) || data.pop_types[0];
        const W = parseFloat(document.getElementById("pl-w").value);
        const wRatio = parseFloat(document.getElementById("pl-wratio").value) / 100;
        const wageRate = parseFloat(document.getElementById("pl-wage").value);
        const depMod = parseFloat(document.getElementById("pl-depmod").value) / 100;
        const divWk = parseFloat(document.getElementById("pl-div").value);
        const priceMod = parseFloat(document.getElementById("pl-price").value) / 100;
        const incTax = parseFloat(document.getElementById("pl-tax").value) / 100;
        const curW = parseInt(document.getElementById("pl-sol").value, 10);

        document.getElementById("pl-w-v").textContent = `${W.toLocaleString()} 劳动力`;
        document.getElementById("pl-wratio-v").textContent = `${Math.round(wRatio * 100)}% 劳 / ${Math.round((1 - wRatio) * 100)}% 受抚养`;
        document.getElementById("pl-wage-v").textContent = `£${wageRate} / 万人·周`;
        document.getElementById("pl-depmod-v").textContent = `${depMod >= 0 ? "+" : ""}${Math.round(depMod * 100)}%`;
        document.getElementById("pl-div-v").textContent = `£${divWk} / 周`;
        document.getElementById("pl-price-v").textContent = `${priceMod >= 0 ? "+" : ""}${Math.round(priceMod * 100)}% 市场价`;
        document.getElementById("pl-tax-v").textContent = `${Math.round(incTax * 100)}% 所得税`;
        document.getElementById("pl-sol-v").textContent = `Wealth ${curW}`;

        const D = Math.round(W * ((1 - wRatio) / Math.max(0.05, wRatio)));
        const consumerUnits = (W + 0.5 * D) / 10000;
        const wageIncome = p.paid_private_wage ? (W / 10000) * wageRate * p.wage_weight : 0;
        const depIncome = (D * p.dependent_wage / 52) * (1 + depMod);
        const totalIncome = wageIncome + depIncome + divWk;

        const taxPaid = wageIncome * incTax; // Dependents income is tax-free!
        const curBP = bpByW.get(curW) || { total: 355 };
        const nextBP = bpByW.get(Math.min(99, curW + 1)) || curBP;
        const goodsCostCur = consumerUnits * curBP.total * p.consumption_mult * (1 + priceMod);
        const goodsCostNext = consumerUnits * nextBP.total * p.consumption_mult * (1 + priceMod);
        const totalExpCur = goodsCostCur + taxPaid;
        const totalExpNext = goodsCostNext + taxPaid;

        const ratioCur = totalExpCur > 0 ? (totalIncome / totalExpCur) * 100 : 999;
        const ratioNext = totalExpNext > 0 ? (totalIncome / totalExpNext) * 100 : 999;

        let verdict = `<span class="pos">稳定维持 Wealth ${curW}</span>（处于 98%–102% 缓冲区间）`;
        if (ratioNext >= 102) verdict = `<span class="pos">▲ 财富上升 → 迈向 Wealth ${curW + 1}！</span>（达下级支出 ${ratioNext.toFixed(1)}% ≥ 102%）`;
        else if (ratioCur < 98) verdict = `<span class="neg">▼ 财富下跌 → 跌向 Wealth ${Math.max(1, curW - 1)}！</span>（仅覆盖当级支出 ${ratioCur.toFixed(1)}% < 98%，按 5× 赤字倍率掉级）`;

        const depShare = totalIncome > 0 ? (depIncome / totalIncome) * 100 : 0;
        outEl.innerHTML = `
          <div><strong>人群结构</strong>：<code>${W.toLocaleString()}</code> 劳动力 + <code>${D.toLocaleString()}</code> 受抚养 = 总计 <code>${(W + D).toLocaleString()}</code> 人 → <strong>有效消费单位 = <code>${consumerUnits.toFixed(3)}</code></strong> 份标准包</div>
          <hr style="border:none;border-top:1px solid var(--border);margin:8px 0">
          <div><strong>周总收入 = £${totalIncome.toFixed(2)}</strong></div>
          <div style="font-size:12.5px;color:var(--ink-muted)">
            • 工资收入：<code>£${wageIncome.toFixed(2)}</code> ${!p.paid_private_wage ? "（该职业私营无工资，纯靠分红）" : ""}<br>
            • 受抚养人口收入：<code>£${depIncome.toFixed(2)}</code>（占总收入 <strong>${depShare.toFixed(1)}%</strong>，且<strong>免征所得税</strong>！）<br>
            • 分红/其他收入：<code>£${divWk.toFixed(2)}</code>
          </div>
          <div style="margin-top:8px"><strong>当前 Wealth ${curW} 周总支出 = £${totalExpCur.toFixed(2)}</strong>（商品 £${goodsCostCur.toFixed(2)} + 所得税 £${taxPaid.toFixed(2)}）</div>
          <div style="font-size:12.5px;color:var(--ink-muted)">下级 Wealth ${Math.min(99, curW + 1)} 消费包基准额 £${nextBP.total} → 达标所需周收入(×1.02) = <code>£${(totalExpNext * 1.02).toFixed(2)}</code></div>
          <div style="margin-top:8px;font-size:14px"><strong>判定结论</strong>：${verdict}</div>
        `;
      }
      ["pl-prof", "pl-w", "pl-wratio", "pl-wage", "pl-depmod", "pl-div", "pl-price", "pl-tax", "pl-sol"].forEach((id) => {
        document.getElementById(id)?.addEventListener("input", recalcPopLedger);
        document.getElementById(id)?.addEventListener("change", recalcPopLedger);
      });
      recalcPopLedger();
    }

    // 3B. Buy Packages Matrix (1-99)
    const bpBody = document.getElementById("bp-tbody");
    const bpFilter = document.getElementById("bp-search");
    const needMap = new Map(data.pop_needs.map((n) => [n.id, n.zh]));
    function renderBP() {
      if (!bpBody) return;
      const q = (bpFilter?.value || "").trim().toLowerCase();
      const rows = data.buy_packages.filter((b) => {
        if (!q) return true;
        const txt = `wealth_${b.wealth} ${b.wealth} ${b.total} ` + Object.keys(b.goods).map((k) => needMap.get(k) || k).join(" ");
        return txt.toLowerCase().includes(q);
      });
      bpBody.innerHTML = rows
        .map((b) => {
          const items = Object.entries(b.goods)
            .map(([k, v]) => `<span class="tag-pill">${esc(needMap.get(k) || k)} £${v}</span>`)
            .join("");
          return `<tr><td class="num"><strong>Wealth ${b.wealth}</strong></td><td class="num">£${b.total}</td><td class="num">${b.political_strength}</td><td>${items}</td></tr>`;
        })
        .join("");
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
            .join("");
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
    const addSel = document.getElementById("ts-add-article");
    const basketEl = document.getElementById("ts-basket");
    const breakEl = document.getElementById("ts-breakdown");
    if (!scoreBox || !addSel || !basketEl) return;

    const PRESET_ARTICLES = [
      { id: "money_transfer_give", label: "我方向 AI 支付资金转让 (AI 受惠)", cap: null, reneg: true, kind: "money_recv", baseDesc: "min(金额/100, 75)，5→15年翻倍至 +150" },
      { id: "money_transfer_take", label: "要求 AI 向我方支付资金 (AI 付出)", cap: null, reneg: true, kind: "money_pay", baseDesc: "-金额/25，5→15年翻倍扣分" },
      { id: "goods_transfer_give", label: "我方向 AI 输送商品 (AI 受惠，上限+25)", cap: "goods", capMax: 25, reneg: true, score: 20 },
      { id: "goods_transfer_take", label: "要求 AI 向我方输送商品 (AI 付出)", cap: null, reneg: true, score: -35 },
      { id: "investment_give", label: "给予 AI 在我国的投资权 (AI 获权 +50)", cap: null, reneg: true, score: 50 },
      { id: "investment_take", label: "要求在 AI 国内的投资权 (AI 放权 -10)", cap: null, reneg: true, score: -10 },
      { id: "trade_priv_give", label: "给予 AI 贸易特权 (AI 获益 +25)", cap: null, reneg: true, score: 25 },
      { id: "trade_priv_take", label: "要求 AI 给予贸易特权 (AI 付出 -25)", cap: null, reneg: true, score: -25 },
      { id: "no_tariffs_take", label: "要求 AI 取消关税 (上限+20/付出-25)", cap: "tariffs", capMax: 20, reneg: true, score: -25 },
      { id: "law_commit_take", label: "要求 AI 立法承诺 (不可续签移除！)", cap: null, reneg: false, score: -45 },
      { id: "law_commit_give", label: "我方承诺立法 (不可续签移除！)", cap: null, reneg: false, score: 25 },
      { id: "treaty_port_take", label: "索取 AI 条约港 (不可续签移除！)", cap: null, reneg: false, score: -65 },
      { id: "guarantee_give", label: "我方保证 AI 独立 (AI 受惠 +20，超5年+1/年上限+25)", cap: null, reneg: true, kind: "commit_recv", score: 20 },
      { id: "guarantee_take", label: "要求 AI 保证我方独立 (AI 付出 -10，超5年-2/年上限-50)", cap: null, reneg: true, kind: "commit_pay", score: -10 },
      { id: "alliance_mut", label: "缔结同盟 (双向基础 -10)", cap: null, reneg: true, score: -10 },
      { id: "defensive_mut", label: "共同防御条约 (双向基础 -10)", cap: null, reneg: true, score: -10 },
      { id: "monopoly_take", label: "要求 AI 授予公司垄断 (上限+50)", cap: "monopoly", capMax: 50, reneg: true, score: -40 },
      { id: "ship_transfer_give", label: "向 AI 转让军舰 (一次性，上限+100)", cap: "ship", capMax: 100, reneg: false, score: 45 },
      { id: "strait_toll_take", label: "1.15 要求 AI 豁免海峡通行费 (-10~-35)", cap: null, reneg: true, score: -25 },
      { id: "non_piracy_take", label: "1.15 要求 AI 放弃海盗行为 (-25~-125)", cap: null, reneg: true, score: -55 },
      { id: "protectorate_take", label: "1.15 要求 AI 成为受保护国 (一次性 -200 起)", cap: null, reneg: false, score: -200 },
    ];

    addSel.innerHTML = PRESET_ARTICLES.map((a, i) => `<option value="${i}">${esc(a.label)}</option>`).join("");
    const basket = [
      { ...PRESET_ARTICLES[0], qty: 5000 },
      { ...PRESET_ARTICLES[5], qty: 1 },
    ];

    document.getElementById("ts-add-btn")?.addEventListener("click", () => {
      const idx = parseInt(addSel.value, 10);
      const tmpl = PRESET_ARTICLES[idx];
      if (tmpl) {
        basket.push({ ...tmpl, qty: tmpl.kind?.startsWith("money") ? 3000 : 1 });
        recalc();
      }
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
      const isReneg = document.getElementById("ts-reneg").checked;
      const badFaith = parseInt(document.getElementById("ts-badfaith").value, 10);
      const equalEx = document.getElementById("ts-equal").checked;
      const navalOn = document.getElementById("ts-naval").checked;
      const navalVuln = parseFloat(document.getElementById("ts-nvuln").value) / 100;
      const navalDmg = parseFloat(document.getElementById("ts-ndmg").value);

      document.getElementById("ts-mil-v").textContent = `${mil >= 0 ? "+" : ""}${mil}`;
      document.getElementById("ts-ideo-v").textContent = `${ideo >= 0 ? "+" : ""}${ideo}`;
      document.getElementById("ts-lobby-v").textContent = `${lobby >= 0 ? "+" : ""}${lobby}`;
      document.getElementById("ts-years-v").textContent = `${years} 年 (${years * 365} 天)`;
      document.getElementById("ts-badfaith-v").textContent = `${badFaith} 分差值`;
      document.getElementById("ts-nvuln-v").textContent = `${Math.round(navalVuln * 100)}%`;
      document.getElementById("ts-ndmg-v").textContent = `${navalDmg} 分`;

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

      // Binding period >= 50 years cliff!
      if (years >= 50) {
        const pen = -(25 + Math.min(150, years));
        lines.push([`超长约束期断崖惩罚 (${years}年 ≥ 50年)`, pen]);
      }

      // Renegotiation bad faith
      if (isReneg && badFaith > 0) {
        lines.push([`续签恶意改约惩罚 -(10 + 2×${badFaith})`, -(10 + 2 * badFaith)]);
      }

      // Naval threat 1.15.3
      if (navalOn) {
        const baseN = 20; // assume strong navy
        const vMult = 0.1 + 1.9 * navalVuln;
        const dMult = Math.max(0.1, Math.min(1.5, navalDmg / 65));
        const nScore = Math.round(baseN * vMult * dMult);
        lines.push([`1.15 海军威胁加成 (脆弱×${vMult.toFixed(2)}, 历史威慑×${dMult.toFixed(2)})`, nScore]);
      }

      // Basket articles with cap tracking
      const capBuckets = {};
      const lockedNames = [];
      basketEl.innerHTML = basket
        .map((it, i) => {
          let sc = it.score || 0;
          if (it.kind === "money_recv") {
            const base = Math.min(75, Math.round(it.qty / 100));
            const extra = years > 5 ? Math.round(base * Math.min(1, (years - 5) / 10)) : 0;
            sc = base + extra;
          } else if (it.kind === "money_pay") {
            const base = -Math.round(it.qty / 25);
            const extra = years > 5 ? Math.round(base * Math.min(1, (years - 5) / 10)) : 0;
            sc = base + extra;
          } else if (it.kind === "commit_recv") {
            sc = it.score + (years > 5 ? Math.min(25, years - 5) : 0);
          } else if (it.kind === "commit_pay") {
            sc = it.score + (years > 5 ? Math.max(-50, (years - 5) * -2) : 0);
          }
          if (!it.reneg) lockedNames.push(it.label.split(" (")[0]);
          if (it.cap && sc > 0) {
            capBuckets[it.cap] = { sum: (capBuckets[it.cap]?.sum || 0) + sc, max: it.capMax, label: it.label.split(" (")[0] };
          } else {
            lines.push([`条款：${it.label.split(" (")[0]}`, sc]);
          }
          const qtyCtrl = it.kind?.startsWith("money")
            ? `<input type="number" min="100" max="50000" step="500" value="${it.qty}" data-qty="${i}" class="input-ctrl" style="flex:0;min-width:95px;width:95px;padding:4px 6px"> £/周`
            : "";
          return `<div class="article-basket-item">
            <div><strong>${esc(it.label.split(" (")[0])}</strong> ${!it.reneg ? `<span class="tag-pill locked">续签锁死</span>` : ""}</div>
            <div style="display:flex;align-items:center;gap:8px">${qtyCtrl}<span class="${sc >= 0 ? "pos" : "neg"} num">${sc >= 0 ? "+" : ""}${sc}</span><button type="button" class="btn-pill" style="padding:2px 7px" data-rm="${i}">✕</button></div>
          </div>`;
        })
        .join("");

      Object.values(capBuckets).forEach((b) => {
        const eff = Math.min(b.sum, b.max);
        lines.push([`条款组：${b.label}${b.sum > b.max ? `（触及硬上限 ${b.max}！）` : ""}`, eff]);
      });

      basketEl.querySelectorAll("[data-rm]").forEach((btn) =>
        btn.addEventListener("click", () => {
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
        verdict = `较高概率随机接受 (约 ${prob}%)`;
        cls = "pos";
      } else if (total >= 1) {
        prob = Math.round((total / 10) * 50);
        verdict = `低概率随机接受 (约 ${prob}%)`;
        cls = "";
      }

      scoreBox.innerHTML = `
        <div class="score-big ${cls}">${total >= 0 ? "+" : ""}${total}</div>
        <div style="font-weight:700;margin-top:4px">${verdict}</div>
        <div style="font-size:12px;color:var(--ink-muted);margin-top:6px">判定红线：≤0 必拒 ｜ 10 分 = 50% ｜ ≥30 分 = 100% 必签</div>
        ${lockedNames.length ? `<div style="font-size:12px;color:#9b2c3d;margin-top:6px">🔒 含不可续签修改条款：${esc(lockedNames.join("、"))}</div>` : ""}
      `;

      breakEl.innerHTML = lines
        .map(([k, v]) => `<tr><td>${esc(k)}</td><td class="num ${v >= 0 ? "pos" : "neg"}">${v >= 0 ? "+" : ""}${v}</td></tr>`)
        .join("");
    }

    ["ts-att", "ts-rel", "ts-inf", "ts-rank", "ts-mil", "ts-ideo", "ts-lobby", "ts-oblig", "ts-years", "ts-reneg", "ts-badfaith", "ts-equal", "ts-naval", "ts-nvuln", "ts-ndmg"].forEach((id) => {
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

    document.querySelectorAll("[data-lab-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tgt = btn.getAttribute("data-lab-tab");
        document.querySelectorAll("[data-lab-tab]").forEach((b) => b.classList.toggle("active", b === btn));
        document.querySelectorAll("[data-lab-panel]").forEach((p) => (p.hidden = p.getAttribute("data-lab-panel") !== tgt));
      });
    });

    // Redlines
    const redGrid = document.getElementById("redline-grid");
    const redSearch = document.getElementById("red-search");
    const redPillar = document.getElementById("red-pillar");
    function renderRedlines() {
      if (!redGrid) return;
      const q = (redSearch?.value || "").trim().toLowerCase();
      const pil = redPillar?.value || "all";
      const hits = graph.redlines.filter((r) => {
        if (pil !== "all" && r.pillar !== pil) return false;
        if (!q) return true;
        return (r.val + " " + r.title + " " + r.key + " " + r.desc).toLowerCase().includes(q);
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

    // Troubleshooting
    const tsList = document.getElementById("troubleshoot-list");
    const tsSearch = document.getElementById("ts-search");
    function renderTS() {
      if (!tsList) return;
      const q = (tsSearch?.value || "").trim().toLowerCase();
      const hits = graph.troubleshoot.filter((t) => !q || (t.q + " " + t.a + " " + t.cause).toLowerCase().includes(q));
      tsList.innerHTML = hits
        .map(
          (t) => `<div class="card" style="margin-bottom:12px">
          <h3 style="color:var(--accent-2)">❓ ${esc(t.q)}</h3>
          <p style="margin:6px 0;color:var(--ink)"><strong>底层根因：</strong>${esc(t.cause)}</p>
          <p style="margin:0;color:var(--ink-muted)"><strong>实战解法：</strong>${esc(t.a)}</p>
        </div>`
        )
        .join("");
    }
    tsSearch?.addEventListener("input", renderTS);
    renderTS();

    // Calc 1: Building Wage & Job Satisfaction
    function calcWage() {
      const out = document.getElementById("c1-out");
      if (!out) return;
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

      const targetW = 0.67 * expSol * (1 - 0.25 * foreign);
      let wageAct = "维持当前工资";
      if (margin >= 20 && (sol <= targetW * 0.9 || empRatio <= 50)) wageAct = "<span class='pos'>▲ 触发涨薪 (+10%/周)</span>";
      else if (margin <= 10 || sol >= targetW * 1.2) wageAct = "<span class='neg'>▼ 触发降薪 (-10%/周)</span>";
      if (margin < 0 && sol <= targetW * 0.66) wageAct = "<span class='neg'>✖ 宁愿裁员 (-5%，并锁招 4 周) 不降薪</span>";

      const hireOk = margin >= 15 ? "<span class='pos'>允许扩招（≥15%）</span>" : "<span class='neg'>暂停扩招（<15% 除非现金储备>75%）</span>";
      const jobSat = -130 + (canAfford ? 1000 : -100) + 100 + 3 * (sol - expSol) - hiQual;
      out.innerHTML = `
        <div><strong>目标财富基准</strong>：<code>0.67 × ${expSol} × (1 - 0.25×${foreign.toFixed(2)}) = ${targetW.toFixed(2)}</code>（涨薪线 ${ (targetW * 0.9).toFixed(2) } / 降薪线 ${ (targetW * 1.2).toFixed(2) }）</div>
        <div><strong>调薪判定</strong>：${wageAct} ｜ <strong>雇佣判定</strong>：${hireOk}</div>
        <div><strong>估算工作满意度</strong>：<code>${jobSat.toFixed(0)}</code> → ${jobSat < 0 ? "<span class='neg'>成为求职者 (Jobseeker)，主动寻求跳槽/迁移！</span>" : "<span class='pos'>岗位稳定，不会主动离职</span>"}</div>
      `;
    }
    ["c1-margin", "c1-emp", "c1-sol", "c1-expsol", "c1-foreign", "c1-afford", "c1-hiqual"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcWage);
      document.getElementById(id)?.addEventListener("change", calcWage);
    });
    calcWage();

    // Calc 2: Character Ideology Probability Simulator (+1000 Movement Pressure!)
    function calcIdeo() {
      const out = document.getElementById("c2-out");
      if (!out) return;
      const baseT = parseFloat(document.getElementById("c2-base").value);
      const disLaws = parseInt(document.getElementById("c2-dis").value, 10);
      const favLaws = parseInt(document.getElementById("c2-fav").value, 10);
      const mvPress = parseFloat(document.getElementById("c2-mv").value) / 100;
      const prom = parseFloat(document.getElementById("c2-prom").value);
      const isHist = document.getElementById("c2-hist").checked;
      const otherPool = parseFloat(document.getElementById("c2-other").value);

      document.getElementById("c2-base-v").textContent = `${baseT}`;
      document.getElementById("c2-dis-v").textContent = `${disLaws} 条 (+${disLaws * 17})`;
      document.getElementById("c2-fav-v").textContent = `${favLaws} 条 (-${favLaws * 17})`;
      document.getElementById("c2-mv-v").textContent = `${Math.round(mvPress * 100)}% (+${Math.round(mvPress * 1000)})`;
      document.getElementById("c2-prom-v").textContent = `${prom} 声望`;
      document.getElementById("c2-other-v").textContent = `${otherPool} 总权`;

      const scriptW = Math.max(0, baseT + disLaws * 17 - favLaws * 17);
      const mvW = mvPress * 1000;
      const promW = prom * (isHist ? 2.0 : 1.0);
      const targetW = scriptW + mvW + promW;
      const totalW = targetW + otherPool;
      const pct = totalW > 0 ? (targetW / totalW) * 100 : 0;

      out.innerHTML = `
        <div><strong>目标意识形态总权重</strong> = 脚本 <code>${scriptW.toFixed(0)}</code> + 运动压力 <code>+${mvW.toFixed(0)}</code> + 继任者声望 <code>+${promW.toFixed(0)}</code> = <strong><code>${targetW.toFixed(0)}</code></strong></div>
        <div class="bar-track"><div class="bar-seg" style="width:${pct.toFixed(1)}%;background:var(--accent-2)"></div></div>
        <div><strong>最终抽中概率 = <span class="pos" style="font-size:17px">${pct.toFixed(1)}%</span></strong>（对手池总权重 ${otherPool}）</div>
      `;
    }
    ["c2-base", "c2-dis", "c2-fav", "c2-mv", "c2-prom", "c2-hist", "c2-other"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcIdeo);
      document.getElementById(id)?.addEventListener("change", calcIdeo);
    });
    calcIdeo();

    // Calc 3: Treaty Break Infamy & Binding Period
    function calcBreak() {
      const out = document.getElementById("c3-out");
      if (!out) return;
      const remY = parseInt(document.getElementById("c3-rem").value, 10);
      const type = document.getElementById("c3-type").value;
      document.getElementById("c3-rem-v").textContent = `剩余 ${remY} 年`;

      let inf = 0, rel = 0, note = "";
      if (type === "alliance") {
        inf = Math.max(10, Math.min(50, 3 * Math.max(1, remY)));
        rel = -Math.max(10, Math.min(80, 10 * Math.max(1, remY)));
        note = "另触发 12 个月双向停战 + 亲外游说团 -4 安抚度";
      } else if (type === "money") {
        inf = Math.max(5, Math.min(20, 1 * Math.max(1, remY)));
        rel = -10;
        note = "若因违约冻结则不撕毁但暂停双方履约";
      } else {
        inf = Math.max(5, Math.min(25, 1.5 * Math.max(1, remY)));
        rel = -20;
        note = "约束期归零后退出则 0 恶名、0 关系惩罚";
      }
      if (remY === 0) {
        inf = 0; rel = 0;
        note = "约束期已到期！自由退出无任何恶名或违约惩罚。";
      }
      out.innerHTML = `
        <div><strong>撕毁恶名</strong>：<span class="${inf > 0 ? "neg" : "pos"}">+${inf.toFixed(1)}</span> ｜ <strong>关系惩罚</strong>：<span class="${rel < 0 ? "neg" : "pos"}">${rel}</span></div>
        <div style="font-size:12.5px;color:var(--ink-muted);margin-top:4px">${note}</div>
      `;
    }
    ["c3-rem", "c3-type"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcBreak);
      document.getElementById(id)?.addEventListener("change", calcBreak);
    });
    calcBreak();

    // Calc 4: 1.15 Naval Hit Chance & Blockade
    function calcNaval() {
      const out = document.getElementById("c4-out");
      if (!out) return;
      const spd = parseFloat(document.getElementById("c4-spd").value);
      const vis = parseFloat(document.getElementById("c4-vis").value);
      const acc = parseFloat(document.getElementById("c4-acc").value);
      const scr = parseFloat(document.getElementById("c4-scr").value);
      const vuln = parseFloat(document.getElementById("c4-vuln").value);

      document.getElementById("c4-spd-v").textContent = `${spd}`;
      document.getElementById("c4-vis-v").textContent = `${vis}`;
      document.getElementById("c4-acc-v").textContent = `${acc}`;
      document.getElementById("c4-scr-v").textContent = `${scr}`;
      document.getElementById("c4-vuln-v").textContent = `${vuln}`;

      const effSpd = spd - vis / 15;
      const miss = Math.max(0.05, Math.min(0.90, 0.5 + 0.03 * (effSpd - acc * 5)));
      const hit = (1 - miss) * 100;
      const scrCov = vuln > 0 ? Math.min(1, scr / vuln) : 1;
      const divert = scrCov * 90;
      const extraDmg = (vuln / 100) * (1 - scrCov) * 100;
      out.innerHTML = `
        <div><strong>最终命中率</strong>：<span class="pos">${hit.toFixed(1)}%</span>（未命中 ${(miss * 100).toFixed(1)}%，锁死 10%–95%）</div>
        <div><strong>护航覆盖率</strong>：<code>${(scrCov * 100).toFixed(0)}%</code> → 替主力舰转移 <strong>${divert.toFixed(1)}%</strong> 集火；无护航额外增伤 <code>+${extraDmg.toFixed(1)}%</code></div>
      `;
    }
    ["c4-spd", "c4-vis", "c4-acc", "c4-scr", "c4-vuln"].forEach((id) => {
      document.getElementById(id)?.addEventListener("input", calcNaval);
    });
    calcNaval();
  }

  // ============================================================
  // 6. INTERACTIVE CAUSAL ATLAS (map.html)
  // ============================================================
  function initMap() {
    const svg = document.getElementById("map-svg");
    const detail = document.getElementById("map-detail");
    const filter = document.getElementById("map-pillar-filter");
    const graph = window.__VIC3_GRAPH__;
    if (!svg || !detail || !graph) return;

    const pColors = Object.fromEntries(graph.pillars.map((p) => [p.id, p.color]));
    const nodeById = Object.fromEntries(graph.nodes.map((n) => [n.id, n]));

    let defs = `<defs><marker id="m-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 9 5 L 0 9 z" fill="#8a7a64"/></marker></defs>`;
    let edgesSvg = graph.edges
      .map((e, i) => {
        const a = nodeById[e.from], b = nodeById[e.to];
        if (!a || !b) return "";
        return `<line class="map-edge" data-eidx="${i}" data-from="${e.from}" data-to="${e.to}" x1="${a.x + 86}" y1="${a.y + 28}" x2="${b.x + 86}" y2="${b.y + 28}" stroke="#9a8b76" stroke-width="1.5" opacity="0.55" marker-end="url(#m-arr)"/>`;
      })
      .join("");
    let nodesSvg = graph.nodes
      .map((n) => {
        const col = pColors[n.pillar] || "#1c4e6f";
        return `<g class="map-node" data-nid="${n.id}" data-pillar="${n.pillar}" transform="translate(${n.x},${n.y})">
          <rect width="172" height="56" rx="9" fill="var(--surface)" stroke="${col}" stroke-width="2"/>
          <rect width="6" height="56" rx="3" fill="${col}"/>
          <text x="16" y="24" font-size="13" font-weight="700" fill="var(--ink)">${esc(n.zh)}</text>
          <text x="16" y="42" font-size="10.5" fill="var(--ink-muted)">${esc(n.tag)}</text>
        </g>`;
      })
      .join("");
    svg.innerHTML = defs + edgesSvg + nodesSvg;

    function selectNode(nid) {
      const n = nodeById[nid];
      if (!n) return;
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
        el.classList.toggle("dimmed", p !== "all");
      });
    });
  }

  // ============================================================
  // 7. GLOSSARY PAGE (621 Bilingual Game Concepts)
  // ============================================================
  function initGlossary() {
    const grid = document.getElementById("gloss-grid");
    const search = document.getElementById("gloss-search");
    const count = document.getElementById("gloss-count");
    const items = window.__VIC3_GLOSSARY__ || [];
    if (!grid) return;

    function render() {
      const q = (search?.value || "").trim().toLowerCase();
      const hits = items.filter((g) => !q || (g.zh + " " + g.en + " " + g.id + " " + g.desc).toLowerCase().includes(q));
      if (count) count.textContent = `显示 ${Math.min(hits.length, 150)} / 共 ${hits.length} 条`;
      grid.innerHTML = hits
        .slice(0, 150)
        .map(
          (g) => `<article class="gloss-card" id="${esc(g.id)}">
          <h4><span>${esc(g.zh)}</span><small>${esc(g.en)}</small></h4>
          <code style="font-size:11px">${esc(g.id)}</code>
          <p>${esc(g.desc)}</p>
        </article>`
        )
        .join("");
    }
    search?.addEventListener("input", render);
    render();
  }

  document.addEventListener("DOMContentLoaded", () => {
    const kind = document.body.getAttribute("data-page");
    if (kind === "ledgers") initLedgers();
    else if (kind === "events") initEventsViewer();
    else if (kind === "pop-economy") initPopEconomy();
    else if (kind === "treaty-calc") initTreatySim();
    else if (kind === "lab") initLab();
    else if (kind === "map") initMap();
    else if (kind === "glossary") initGlossary();
  });
})();
