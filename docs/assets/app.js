(() => {
  "use strict";

  const root = document.documentElement;
  const savedTheme = localStorage.getItem("vic3_compendium_theme");
  if (savedTheme === "dark") root.setAttribute("data-theme", "dark");

  function syncThemeLabel() {
    const isDark = root.getAttribute("data-theme") === "dark";
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.textContent = isDark ? "☀ 羊皮纸" : "☾ 蓝图夜";
    });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  window.vic3EscapeHtml = escapeHtml;

  const SEARCH_ALIASES = [
    ["受抚养", ["受抚养", "受扶养", "dependents"]],
    ["受扶养", ["受扶养", "受抚养", "dependents"]],
    ["杠杆", ["杠杆", "影响", "leverage"]],
    ["接受度", ["接受度", "接纳", "接纳度", "acceptance"]],
    ["威望商品", ["威望商品", "名贵商品", "prestige"]],
    ["名贵商品", ["名贵商品", "威望商品", "prestige"]],
    ["招不到人", ["招不到人", "雇佣", "比例锁", "资格"]],
    ["自耕农", ["自耕农", "自给农", "peasants", "subsistence"]],
    ["奢侈", ["奢侈", "高档"]],
    ["交通", ["交通", "自由流动", "运力"]],
  ];

  function expandTermGroups(raw) {
    const cleaned = String(raw || "").trim().toLowerCase();
    if (!cleaned) return [];
    return cleaned.split(/\s+/).map((t) => {
      for (const [k, alts] of SEARCH_ALIASES) {
        if (t === k || t.includes(k)) {
          return Array.from(new Set([t, ...alts.map((a) => t.replace(k, a))]));
        }
      }
      return [t];
    });
  }
  window.vic3ExpandTermGroups = expandTermGroups;

  document.addEventListener("DOMContentLoaded", () => {
    syncThemeLabel();

    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
        if (next === "dark") root.setAttribute("data-theme", "dark");
        else root.removeAttribute("data-theme");
        localStorage.setItem("vic3_compendium_theme", next);
        syncThemeLabel();
      });
    });

    const sidebar = document.querySelector(".sidebar");
    document.querySelectorAll("[data-nav-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => sidebar && sidebar.classList.toggle("open"));
    });
    document.addEventListener("click", (e) => {
      if (sidebar && sidebar.classList.contains("open")) {
        if (!sidebar.contains(e.target) && !e.target.closest("[data-nav-toggle]")) {
          sidebar.classList.remove("open");
        }
      }
    });

    document.querySelectorAll("[data-jump]").forEach((el) => {
      el.addEventListener("click", () => {
        const target = el.getAttribute("data-jump");
        if (!target) return;
        const node = document.querySelector(target);
        if (node) {
          node.scrollIntoView({ behavior: "smooth", block: "start" });
          history.replaceState(null, "", target);
        }
      });
    });

    const tocLinks = Array.from(document.querySelectorAll(".toc-list a"));
    if (tocLinks.length > 0 && "IntersectionObserver" in window) {
      const sections = tocLinks.map((a) => document.querySelector(a.getAttribute("href"))).filter(Boolean);
      const obs = new IntersectionObserver(
        (entries) => {
          entries.forEach((ent) => {
            if (ent.isIntersecting) {
              const id = "#" + ent.target.id;
              tocLinks.forEach((l) => l.classList.toggle("active", l.getAttribute("href") === id));
            }
          });
        },
        { rootMargin: "-15% 0px -70% 0px", threshold: 0.01 }
      );
      sections.forEach((sec) => obs.observe(sec));
    }

    // Global Command Palette (Ctrl+K / /)
    const modal = document.getElementById("cmd-modal");
    const input = document.getElementById("cmd-input");
    const resultsEl = document.getElementById("cmd-results");
    let selectedIdx = 0;
    let lastFocus = null;

    function openCmd() {
      if (!modal) return;
      lastFocus = document.activeElement;
      modal.classList.add("open");
      input.value = "";
      renderCmdResults("");
      setTimeout(() => input.focus(), 20);
    }
    function closeCmd() {
      if (!modal || !modal.classList.contains("open")) return;
      modal.classList.remove("open");
      if (lastFocus && typeof lastFocus.focus === "function") {
        setTimeout(() => lastFocus.focus(), 10);
      }
    }

    document.querySelectorAll("[data-open-search]").forEach((b) => b.addEventListener("click", openCmd));
    if (modal) {
      modal.addEventListener("click", (e) => {
        if (e.target === modal) closeCmd();
      });
    }

    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openCmd();
      } else if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        openCmd();
      } else if (e.key === "Escape") {
        closeCmd();
      }
    });

    function renderCmdResults(qRaw) {
      if (!resultsEl) return;
      const items = window.__VIC3_SEARCH__ || [];
      const q = qRaw.trim().toLowerCase();
      let hits;
      if (!q) {
        hits = items.slice(0, 16);
      } else {
        const groups = expandTermGroups(q);
        hits = items
          .map((it) => {
            const titleL = (it.title || "").toLowerCase();
            const kwL = (it.kw || "").toLowerCase();
            const hay = titleL + " " + (it.sub || "").toLowerCase() + " " + kwL;
            if (!groups.every((alts) => alts.some((a) => hay.includes(a)))) return null;
            let score = 0;
            if (titleL === q || kwL.split(/\s+/).includes(q)) score += 60;
            else if (titleL.startsWith(q)) score += 32;
            else if (titleL.includes(q)) score += 16;
            if (it.kind === "深度章节" || it.kind === "专属工具") score += 12;
            if (it.kind === "条约条款" || it.kind === "人物意识形态" || it.kind === "名贵商品" || it.kind === "闭环建筑") score += 9;
            return { it, score };
          })
          .filter(Boolean)
          .sort((a, b) => b.score - a.score)
          .slice(0, 32)
          .map((x) => x.it);
      }
      selectedIdx = 0;
      if (!hits.length) {
        resultsEl.innerHTML = `<div style="padding:18px;text-align:center;color:var(--ink-muted)">未找到匹配项 —— 可尝试输入「自耕农」「受抚养」「利润」「名贵商品」「政治运动」「工程师」「wealth_10」「明治」「条约」等关键词</div>`;
        return;
      }
      resultsEl.innerHTML = hits
        .map(
          (it, idx) => `
          <a href="${escapeHtml(it.href)}" class="cmd-item${idx === 0 ? " selected" : ""}">
            <div class="cmd-item-top">
              <span>${escapeHtml(it.title)}</span>
              <span class="cmd-type">${escapeHtml(it.kind)}</span>
            </div>
            <div class="cmd-item-sub">${escapeHtml(it.sub || "")}</div>
          </a>`
        )
        .join("");
      resultsEl.querySelectorAll(".cmd-item").forEach((a) => a.addEventListener("click", closeCmd));
    }

    if (input) {
      input.addEventListener("input", () => renderCmdResults(input.value));
      input.addEventListener("keydown", (e) => {
        const links = Array.from(resultsEl.querySelectorAll(".cmd-item"));
        if (!links.length) return;
        if (e.key === "ArrowDown") {
          e.preventDefault();
          selectedIdx = (selectedIdx + 1) % links.length;
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          selectedIdx = (selectedIdx - 1 + links.length) % links.length;
        } else if (e.key === "Enter") {
          e.preventDefault();
          links[selectedIdx]?.click();
          return;
        }
        links.forEach((l, i) => l.classList.toggle("selected", i === selectedIdx));
        links[selectedIdx]?.scrollIntoView({ block: "nearest" });
      });
    }
  });
})();
