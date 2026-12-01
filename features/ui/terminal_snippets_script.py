"""Client controller for 1-click Terminal Command Bookmarks / Snippets (Insert into PTY or Run)."""

TERMINAL_SNIPPETS_SCRIPT: str = r"""
let termSnippets = [], tsCatFilter = "all", tsSearchQuery = "", tsPendingCmd = null;

function tsExtractVars(cmd) {
  const vars = [], re = /\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}/g;
  let m;
  while ((m = re.exec(String(cmd || ""))) !== null) { if (!vars.includes(m[1])) { vars.push(m[1]); } }
  return vars;
}
async function dispatchCommandToTerminal(cmd, runNow) {
  const clean = String(cmd || "").trim();
  if (!clean) { return; }
  const pop = document.getElementById("term-snippets-popover");
  if (pop && typeof safeHidePopover === "function") { safeHidePopover(pop); }
  if (typeof ensureTerminalReady === "function" && (!termActiveId || !termInstances.has(termActiveId))) {
    await ensureTerminalReady();
  }
  if (!termActiveId || typeof enqueueTerminalInput !== "function") {
    if (typeof copyTextSafe === "function" && await copyTextSafe(clean)) {
      if (typeof showToast === "function") { showToast("No active terminal — copied command to clipboard.", 2400); }
    }
    return;
  }
  enqueueTerminalInput(termActiveId, runNow ? (clean + "\r") : clean);
  const inst = termInstances.get(termActiveId);
  if (inst && inst.term) { inst.term.focus(); }
  if (typeof showToast === "function") { showToast(runNow ? "Command sent & executed in terminal." : "Command inserted into terminal prompt.", 1800); }
}
function triggerSnippetAction(snippet, runNow) {
  const vars = tsExtractVars(snippet.command);
  if (!vars.length) { dispatchCommandToTerminal(snippet.command, runNow); return; }
  tsPendingCmd = snippet;
  const box = document.getElementById("ts-vars-box"), ttl = document.getElementById("ts-vars-title"), wrap = document.getElementById("ts-vars-inputs");
  if (ttl) { ttl.textContent = "Fill values for: " + snippet.title; }
  if (wrap) {
    wrap.innerHTML = vars.map(function (v) {
      return "<label class='flex items-center gap-2'><span class='text-xs font-mono text-[#4BB8E8]' style='width:6.5rem'>{{" + escapeHtml(v) + "}}</span>"
        + "<input type='text' data-ts-var='" + escapeHtml(v) + "' aria-label='Value for " + escapeHtml(v) + "' class='fg-inp font-mono flex-1'/></label>";
    }).join("");
  }
  if (box) { box.hidden = false; const first = box.querySelector("input"); if (first) { first.focus(); } }
}
function renderTerminalSnippets() {
  const list = document.getElementById("ts-list"); if (!list) { return; }
  const q = tsSearchQuery.trim().toLowerCase();
  const rows = termSnippets.filter(function (s) {
    if (tsCatFilter !== "all" && (s.category || "").toLowerCase() !== tsCatFilter.toLowerCase()) { return false; }
    if (!q) { return true; }
    return (s.title + " " + s.command + " " + s.category + " " + (s.description || "")).toLowerCase().includes(q);
  });
  if (!rows.length) {
    list.innerHTML = "<div class='text-xs text-[#738196] py-5 text-center'>No saved terminal commands yet.<br/>Click <strong>+ Save Command</strong> or save any call from <strong>API Lab</strong>.</div>";
    return;
  }
  list.innerHTML = rows.map(function (s) {
    return "<div class='ts-card'>"
      + "<div class='flex items-center justify-between gap-2'><strong class='text-xs text-[#EEF2F8] truncate'>" + escapeHtml(s.title) + "</strong><span class='ch-badge'>" + escapeHtml(s.category || "General") + "</span></div>"
      + "<pre class='ts-cmd-pre' data-ts-ins='" + escapeHtml(s.id) + "' title='Click to insert directly into terminal prompt'>" + escapeHtml(s.command) + "</pre>"
      + "<div class='flex items-center gap-1.5 flex-wrap'>"
      + "<button type='button' data-ts-ins='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm wb-btn-primary'>Insert ↵</button>"
      + "<button type='button' data-ts-run='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>▶ Run</button>"
      + "<button type='button' data-ts-cp='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>Copy</button>"
      + "<button type='button' data-ts-ed='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>Edit</button>"
      + "<button type='button' data-ts-del='" + escapeHtml(s.id) + "' aria-label='Delete command' class='wb-btn wb-btn-sm wb-btn-danger ml-auto'>✕</button>"
      + "</div></div>";
  }).join("");
  const byId = function (id) { return termSnippets.find(function (x) { return x.id === id; }) || null; };
  list.querySelectorAll("[data-ts-ins]").forEach(function (el) { el.addEventListener("click", function () { const s = byId(el.getAttribute("data-ts-ins")); if (s) { triggerSnippetAction(s, false); } }); });
  list.querySelectorAll("[data-ts-run]").forEach(function (el) { el.addEventListener("click", function () { const s = byId(el.getAttribute("data-ts-run")); if (s) { triggerSnippetAction(s, true); } }); });
  list.querySelectorAll("[data-ts-cp]").forEach(function (el) { el.addEventListener("click", async function () { const s = byId(el.getAttribute("data-ts-cp")); if (s && typeof copyTextSafe === "function" && await copyTextSafe(s.command)) { if (typeof showToast === "function") { showToast("Command copied.", 1600); } } }); });
  list.querySelectorAll("[data-ts-ed]").forEach(function (el) {
    el.addEventListener("click", function () {
      const s = byId(el.getAttribute("data-ts-ed")); if (!s) { return; }
      document.getElementById("ts-id").value = s.id; document.getElementById("ts-title").value = s.title;
      document.getElementById("ts-cat").value = s.category || "General"; document.getElementById("ts-cmd").value = s.command;
      const fm = document.getElementById("ts-form"), tg = document.getElementById("ts-add-toggle");
      if (fm) { fm.hidden = false; } if (tg) { tg.setAttribute("aria-pressed", "true"); }
    });
  });
  list.querySelectorAll("[data-ts-del]").forEach(function (el) {
    el.addEventListener("click", async function () {
      const r = await fetch("/api/terminal/snippets/" + encodeURIComponent(el.getAttribute("data-ts-del") || ""), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d && Array.isArray(d.snippets)) { termSnippets = d.snippets; renderTerminalSnippets(); }
    });
  });
}
async function loadTerminalSnippets() {
  try {
    const r = await fetch("/api/terminal/snippets"), d = await safeJson(r);
    if (r.ok && d && Array.isArray(d.snippets)) { termSnippets = d.snippets; renderTerminalSnippets(); }
  } catch (_e) {}
}
function bindTerminalSnippetsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  if (typeof bindAnchoredPopover === "function") { bindAnchoredPopover("term-snippets-popover", "term-snippets-btn", { align: "right" }); }
  const pop = document.getElementById("term-snippets-popover"), btn = document.getElementById("term-snippets-btn");
  const addTgl = document.getElementById("ts-add-toggle"), fm = document.getElementById("ts-form"), cancel = document.getElementById("ts-cancel");
  const srch = document.getElementById("ts-search"), apiBtn = document.getElementById("ts-open-apilab");
  if (pop) { pop.addEventListener("toggle", function (e) { if (e.newState === "open") { loadTerminalSnippets(); } }); }
  if (btn) { btn.addEventListener("click", function () { loadTerminalSnippets(); }); }
  if (apiBtn) { apiBtn.addEventListener("click", function () { if (pop && typeof safeHidePopover === "function") { safeHidePopover(pop); } if (typeof openProgrammingHub === "function") { openProgrammingHub("apilab"); } }); }
  if (srch) { srch.addEventListener("input", function () { tsSearchQuery = srch.value || ""; renderTerminalSnippets(); }); }
  document.querySelectorAll("#ts-cat-bar [data-ts-cat]").forEach(function (b) {
    b.addEventListener("click", function () {
      tsCatFilter = b.getAttribute("data-ts-cat") || "all";
      document.querySelectorAll("#ts-cat-bar [data-ts-cat]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      renderTerminalSnippets();
    });
  });
  const setFormVis = function (show) { if (fm) { fm.hidden = !show; } if (addTgl) { addTgl.setAttribute("aria-pressed", String(Boolean(show))); } if (!show) { ["ts-id", "ts-title", "ts-cmd"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } }); } };
  if (addTgl) { addTgl.addEventListener("click", function () { setFormVis(fm ? fm.hidden : true); }); }
  if (cancel) { cancel.addEventListener("click", function () { setFormVis(false); }); }
  if (fm) {
    fm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = { id: document.getElementById("ts-id").value, title: document.getElementById("ts-title").value.trim(), category: document.getElementById("ts-cat").value.trim() || "General", command: document.getElementById("ts-cmd").value.trim() };
      if (!body.title || !body.command) { return; }
      const r = await fetch("/api/terminal/snippets", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d && Array.isArray(d.snippets)) { termSnippets = d.snippets; setFormVis(false); renderTerminalSnippets(); if (typeof showToast === "function") { showToast("Saved command: " + body.title, 2000); } }
    });
  }
  const resolvePending = function () {
    if (!tsPendingCmd) { return ""; }
    let out = tsPendingCmd.command;
    document.querySelectorAll("#ts-vars-inputs [data-ts-var]").forEach(function (inp) {
      const k = inp.getAttribute("data-ts-var") || "";
      out = out.replace(new RegExp("\\{\\{\\s*" + k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\s*\\}\\}", "g"), inp.value || "");
    });
    const box = document.getElementById("ts-vars-box"); if (box) { box.hidden = true; }
    tsPendingCmd = null;
    return out;
  };
  const vCan = document.getElementById("ts-vars-cancel"), vIns = document.getElementById("ts-vars-insert"), vRun = document.getElementById("ts-vars-run");
  if (vCan) { vCan.addEventListener("click", function () { tsPendingCmd = null; const b = document.getElementById("ts-vars-box"); if (b) { b.hidden = true; } }); }
  if (vIns) { vIns.addEventListener("click", function () { dispatchCommandToTerminal(resolvePending(), false); }); }
  if (vRun) { vRun.addEventListener("click", function () { dispatchCommandToTerminal(resolvePending(), true); }); }
  loadTerminalSnippets();
}
"""
