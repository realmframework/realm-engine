"""Client controller for Split-Pane Built-In Browser & Web Pilot (Isolated CDP + REALM Tier 3)."""

BROWSER_SCRIPT: str = r"""
let browserOverview = null;
let bpPendingApproval = null;
let bpPilotActive = false, bpPilotSteps = [], bpPilotGoal = "";
let bpWheelTimer = null, bpWheelAccum = 0;

function setBrowserStatus(msg) { const el = document.getElementById("bp-status"); if (el && msg) { el.textContent = msg; } }

function syncSplitBrowserPaneVisibility(isBrowser) {
  const show = Boolean(isBrowser);
  const sh = document.getElementById("split-chat-header"), sf = document.getElementById("center-split-frame");
  const bm = document.getElementById("browser-modal"), rb = document.getElementById("rail-browser-btn");
  const rc = document.getElementById("bp-restore-chat-btn");
  if (sh) { sh.hidden = show; }
  if (sf) { sf.hidden = show; }
  if (bm) { bm.hidden = !show; }
  if (rb) { rb.classList.toggle("is-active", show); }
  if (rc && typeof wbLayout !== "undefined") { rc.hidden = !(show && wbLayout.splitSolo); }
}

function showBpApproval(title, reason, retryFn) {
  bpPendingApproval = retryFn;
  const box = document.getElementById("bp-approval-box"); if (box) { box.hidden = false; }
  const tt = document.getElementById("bp-app-title"), rs = document.getElementById("bp-app-reason");
  if (tt) { tt.textContent = title; } if (rs) { rs.textContent = reason; }
}
function hideBpApproval() { bpPendingApproval = null; const box = document.getElementById("bp-approval-box"); if (box) { box.hidden = true; } }

function normalizeBrowserInput(raw) {
  const s = String(raw || "").trim();
  if (!s) { return ""; }
  if (/^https?:\/\//i.test(s)) { return s; }
  if (!/\s/.test(s) && s.includes(".")) { return "https://" + s; }
  return "https://duckduckgo.com/?q=" + encodeURIComponent(s);
}

function closeBpBookmarksPop() {
  const pop = document.getElementById("bp-bm-popover");
  if (pop && typeof hidePopoverSafe === "function") { hidePopoverSafe(pop); }
}

function renderBpLaunchList(wrapId, listId, items) {
  const wrap = document.getElementById(wrapId), el = document.getElementById(listId);
  if (!wrap || !el) { return; }
  const rows = (items || []).slice(0, 6);
  wrap.hidden = !rows.length;
  el.innerHTML = rows.map(function (it) {
    const label = it.title || it.url || "", host = (it.url || "").replace(/^https?:\/\//i, "").split("/")[0];
    return "<button type='button' class='bp-launch-row' data-bp-go='" + escapeHtml(it.url) + "' title='" + escapeHtml(it.url) + "'>"
      + "<svg aria-hidden='true' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6'><circle cx='12' cy='12' r='9'/><path d='M3 12h18'/></svg>"
      + "<span>" + escapeHtml(label) + "</span><small>" + escapeHtml(host) + "</small></button>";
  }).join("");
  el.querySelectorAll("[data-bp-go]").forEach(function (btn) {
    btn.addEventListener("click", function () { browserNavigate(btn.getAttribute("data-bp-go") || ""); });
  });
}

function renderBrowserHub(ov) {
  if (!ov) { return; }
  browserOverview = ov;
  const eng = document.getElementById("bp-engine-pill");
  if (eng) {
    eng.textContent = ov.available_browser ? (ov.available_browser + (ov.running ? " · Live" : "")) : t("bp_no_bin");
    eng.classList.toggle("is-live", Boolean(ov.running));
  }
  const ttlEl = document.getElementById("browser-modal-title");
  if (ttlEl) { ttlEl.textContent = (ov.running && (ov.title || ov.url)) ? (ov.title || ov.url) : t("bp_new_tab"); }
  const lock = document.getElementById("bp-lock-banner");
  if (lock) { lock.hidden = !ov.strict_local_only; }
  const urlInp = document.getElementById("bp-url-inp");
  if (urlInp && document.activeElement !== urlInp) { urlInp.value = ov.running ? (ov.url || "") : ""; }

  const hasShot = Boolean(ov.running && ov.screenshot_b64);
  const img = document.getElementById("bp-viewport-img"), vpWrap = document.getElementById("bp-viewport-wrap");
  const emp = document.getElementById("bp-empty-state"), stopB = document.getElementById("bp-stop-btn"), ctrl = document.getElementById("bp-live-controls");
  if (vpWrap) { vpWrap.hidden = !hasShot; }
  if (img) {
    img.hidden = !hasShot;
    if (hasShot) { img.src = "data:image/jpeg;base64," + ov.screenshot_b64; img.title = ov.title || ov.url || ""; }
  }
  if (emp) { emp.hidden = hasShot; }
  if (stopB) { stopB.hidden = !ov.running; }
  if (ctrl) { ctrl.hidden = !hasShot; }

  const bms = ov.bookmarks || [], hist = ov.history || [];
  const bmBtn = document.getElementById("bp-bm-btn");
  if (bmBtn) { bmBtn.classList.toggle("is-saved", Boolean(ov.url && bms.some(function (b) { return b.url === ov.url; }))); }
  renderBpLaunchList("bp-home-bms-wrap", "bp-home-bms", bms);
  renderBpLaunchList("bp-home-hist-wrap", "bp-home-hist", hist);

  const bmList = document.getElementById("bp-bm-list");
  if (bmList) {
    bmList.innerHTML = bms.length ? bms.map(function (b) {
      return "<div class='bp-side-item'><button type='button' class='bp-side-link' data-bp-go='" + escapeHtml(b.url) + "' title='" + escapeHtml(b.url) + "'>" + escapeHtml(b.title) + "</button>"
        + "<button type='button' data-bp-del-bm='" + escapeHtml(b.id) + "' aria-label='Remove bookmark' class='wb-btn wb-btn-sm'>✕</button></div>";
    }).join("") : ("<span class='bp-status-txt' style='text-align:left'>" + escapeHtml(t("bp_bms_empty")) + "</span>");
    bmList.querySelectorAll("[data-bp-go]").forEach(function (btn) { btn.addEventListener("click", function () { closeBpBookmarksPop(); browserNavigate(btn.getAttribute("data-bp-go") || ""); }); });
    bmList.querySelectorAll("[data-bp-del-bm]").forEach(function (btn) {
      btn.addEventListener("click", async function () {
        const r = await fetch("/api/browser/bookmarks/" + encodeURIComponent(btn.getAttribute("data-bp-del-bm") || ""), { method: "DELETE" });
        const d = await safeJson(r);
        if (r.ok && d) { renderBrowserHub(d); setBrowserStatus(t("bp_bm_removed")); }
      });
    });
  }
  const hList = document.getElementById("bp-hist-list");
  if (hList) {
    hList.innerHTML = hist.length ? hist.slice(0, 12).map(function (h) {
      return "<div class='bp-side-item'><button type='button' class='bp-side-link' data-bp-go='" + escapeHtml(h.url) + "' title='" + escapeHtml(h.url) + "'>" + escapeHtml(h.title || h.url) + "</button></div>";
    }).join("") : ("<span class='bp-status-txt' style='text-align:left'>" + escapeHtml(t("bp_hist_empty")) + "</span>");
    hList.querySelectorAll("[data-bp-go]").forEach(function (btn) { btn.addEventListener("click", function () { closeBpBookmarksPop(); browserNavigate(btn.getAttribute("data-bp-go") || ""); }); });
  }
}

async function loadBrowserOverview() {
  try {
    const r = await fetch("/api/browser"), d = await safeJson(r);
    if (r.ok && d) { renderBrowserHub(d); }
  } catch (_e) {}
}

async function browserNavigate(rawUrl) {
  const url = normalizeBrowserInput(rawUrl);
  if (!url) { return; }
  hideBpApproval();
  setBrowserStatus(t("bp_loading"));
  const r = await fetch("/api/browser/navigate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: url }) });
  const d = await safeJson(r);
  if (!r.ok) { setBrowserStatus((d && d.detail) || "Navigation blocked."); return; }
  renderBrowserHub(d);
  setBrowserStatus(t("bp_loaded") + " " + (d.title || d.url || ""));
}

async function browserInteract(payload) {
  hideBpApproval();
  const aid = typeof activeAgentId !== "undefined" ? activeAgentId : "";
  const body = Object.assign({ agent_id: aid, approved: false }, payload);
  const r = await fetch("/api/browser/interact", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await safeJson(r);
  if (d && d.needs_approval) {
    showBpApproval(t("bp_app_t3"), (d.gate && d.gate.reason) || "", function () { browserInteract(Object.assign({}, payload, { approved: true })); });
    setBrowserStatus(t("bp_app_t3"));
    return;
  }
  if (!r.ok) { setBrowserStatus((d && d.detail) || "Action failed."); return; }
  if (d && d.overview) { renderBrowserHub(d.overview); }
  setBrowserStatus(t("bp_act_ok"));
}

async function browserNavStep(action) {
  hideBpApproval();
  setBrowserStatus(t("bp_loading"));
  const r = await fetch("/api/browser/nav/" + encodeURIComponent(action), { method: "POST" }), d = await safeJson(r);
  if (!r.ok) { setBrowserStatus((d && d.detail) || "Action failed."); return; }
  renderBrowserHub(d);
  setBrowserStatus(t("bp_loaded") + " " + (d.title || d.url || ""));
}

function renderBpPilotTrace(summary, stateTxt) {
  const card = document.getElementById("bp-pilot-card"), list = document.getElementById("bp-pilot-steps");
  const st = document.getElementById("bp-pilot-state"), sumEl = document.getElementById("bp-pilot-summary");
  if (!card || !list) { return; }
  card.hidden = !bpPilotSteps.length && !summary;
  if (st) { st.textContent = stateTxt || ""; }
  list.innerHTML = bpPilotSteps.map(function (s) {
    const cls = s.status === "needs_approval" ? "ch-badge-pend" : "ch-badge-ok";
    return "<div class='flex items-center justify-between gap-1.5 text-2xs'><span class='truncate text-[#EEF2F8]'>" + s.step_index + ". " + escapeHtml(s.action) + (s.target_label ? (" · " + escapeHtml(s.target_label)) : "") + "</span><span class='ch-badge " + cls + "'>" + escapeHtml(s.tier) + "</span></div>";
  }).join("");
  if (sumEl) { sumEl.hidden = !summary; sumEl.textContent = summary || ""; }
}

async function runBrowserPilotLoop(goal, startUrl, stepIdx, approvedStep) {
  const runB = document.getElementById("bp-pilot-run-btn"), stopB = document.getElementById("bp-pilot-stop-btn");
  bpPilotActive = true; bpPilotGoal = goal;
  if (runB) { runB.disabled = true; } if (stopB) { stopB.hidden = false; }
  let idx = stepIdx || 1, pendingAppr = approvedStep || null;
  while (bpPilotActive && idx <= 5) {
    renderBpPilotTrace("", t("bp_pilot_running"));
    const body = { goal: goal, start_url: idx === 1 ? normalizeBrowserInput(startUrl) : "", step_index: idx, max_steps: 5, agent_id: (typeof activeAgentId !== "undefined" && activeAgentId) || "lisbeth", history: bpPilotSteps.map(function (s) { return s.action + ": " + (s.detail || s.target_label); }), approved_step: pendingAppr };
    pendingAppr = null;
    const r = await fetch("/api/browser/pilot/step", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const d = await safeJson(r);
    if (!r.ok && r.status !== 202) { setBrowserStatus((d && d.detail) || "Web Pilot error."); bpPilotActive = false; break; }
    if (d && d.overview) { renderBrowserHub(d.overview); }
    if (d && d.step) { bpPilotSteps.push(d.step); }
    if (d && d.needs_approval && d.step) {
      bpPilotActive = false; renderBpPilotTrace("", t("aut_needs_appr"));
      const paused = d.step, nextIdx = idx + 1;
      showBpApproval(t("bp_app_t3"), (paused.detail || "") + (paused.text ? (" [" + paused.text + "]") : ""), function () { runBrowserPilotLoop(goal, "", nextIdx, paused); });
      setBrowserStatus(t("bp_app_t3")); break;
    }
    if (d && d.done) { bpPilotActive = false; renderBpPilotTrace(d.summary || "", t("bp_pilot_done")); setBrowserStatus(t("bp_pilot_done")); break; }
    idx += 1;
  }
  if (runB) { runB.disabled = false; } if (stopB) { stopB.hidden = true; }
}

function closeBrowserPane() {
  if (typeof closeSplitChat === "function") { closeSplitChat(); }
  else { syncSplitBrowserPaneVisibility(false); }
}

async function openBrowserHub(initialUrl) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("browser_pilot")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  if (typeof closeAllCanvasSurfaces === "function") { closeAllCanvasSurfaces(); }
  hideBpApproval();
  if (typeof wbLayout !== "undefined") {
    const narrow = window.matchMedia && window.matchMedia("(max-width: 959px)").matches;
    wbLayout.splitOpen = true;
    wbLayout.splitMode = "browser";
    if (narrow) { wbLayout.splitSolo = true; }
    syncSplitBrowserPaneVisibility(true);
    if (typeof applyWorkbenchGrid === "function") { applyWorkbenchGrid(); }
  }
  await loadBrowserOverview();
  if (initialUrl) { await browserNavigate(initialUrl); }
  else {
    const focusInp = document.getElementById(browserOverview && browserOverview.running ? "bp-url-inp" : "bp-home-url");
    if (focusInp) { try { focusInp.focus({ preventScroll: true }); } catch (_e) {} }
  }
}

function bindBrowserUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  if (typeof bindAnchoredPopover === "function") { bindAnchoredPopover("bp-bm-popover", "bp-bm-menu-btn", { align: "right" }); }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-browser", mod: "browser_pilot", label: t("bp_title"), sub: "Split-Pane Isolated Browser", kbd: "", run: function () { openBrowserHub(""); } }; });

  const railBtn = document.getElementById("rail-browser-btn");
  if (railBtn) { railBtn.addEventListener("click", function () { if (typeof wbLayout !== "undefined" && wbLayout.splitOpen && wbLayout.splitMode === "browser") { closeBrowserPane(); } else { openBrowserHub(""); } }); }
  const closeB = document.getElementById("close-browser-modal"); if (closeB) { closeB.addEventListener("click", closeBrowserPane); }
  const restoreB = document.getElementById("bp-restore-chat-btn");
  if (restoreB) { restoreB.addEventListener("click", function () { if (typeof wbLayout !== "undefined") { wbLayout.splitSolo = false; syncSplitBrowserPaneVisibility(true); if (typeof applyWorkbenchGrid === "function") { applyWorkbenchGrid(); } } }); }
  const newTabB = document.getElementById("bp-new-tab-btn");
  if (newTabB) { newTabB.addEventListener("click", async function () { const r = await fetch("/api/browser/close", { method: "POST" }), d = await safeJson(r); if (r.ok && d) { renderBrowserHub(d); } const hi = document.getElementById("bp-home-url"); if (hi) { hi.value = ""; hi.focus(); } }); }
  const pilotTog = document.getElementById("bp-pilot-toggle-btn"), pilotDraw = document.getElementById("bp-pilot-drawer");
  if (pilotTog && pilotDraw) { pilotTog.addEventListener("click", function () { const show = pilotDraw.hidden; pilotDraw.hidden = !show; pilotTog.setAttribute("aria-pressed", String(show)); if (show) { const g = document.getElementById("bp-goal-inp"); if (g) { g.focus(); } } }); }
  const navForm = document.getElementById("bp-nav-form"), homeForm = document.getElementById("bp-home-form");
  if (navForm) { navForm.addEventListener("submit", function (e) { e.preventDefault(); browserNavigate((document.getElementById("bp-url-inp") || {}).value || ""); }); }
  if (homeForm) { homeForm.addEventListener("submit", function (e) { e.preventDefault(); const hi = document.getElementById("bp-home-url"); if (hi && hi.value.trim()) { browserNavigate(hi.value); } }); }
  document.querySelectorAll("[data-bp-quick]").forEach(function (b) { b.addEventListener("click", function () { browserNavigate(b.getAttribute("data-bp-quick") || ""); }); });
  [["bp-back-btn", "back"], ["bp-fwd-btn", "forward"], ["bp-reload-btn", "reload"]].forEach(function (p) { const b = document.getElementById(p[0]); if (b) { b.addEventListener("click", function () { browserNavStep(p[1]); }); } });
  const stopB = document.getElementById("bp-stop-btn");
  if (stopB) { stopB.addEventListener("click", async function () { const r = await fetch("/api/browser/close", { method: "POST" }), d = await safeJson(r); if (r.ok && d) { renderBrowserHub(d); setBrowserStatus(t("bp_stopped")); } }); }
  const scUp = document.getElementById("bp-scroll-up"), scDn = document.getElementById("bp-scroll-down");
  if (scUp) { scUp.addEventListener("click", function () { browserInteract({ kind: "scroll", delta_y: -480 }); }); }
  if (scDn) { scDn.addEventListener("click", function () { browserInteract({ kind: "scroll", delta_y: 480 }); }); }
  const tForm = document.getElementById("bp-type-form");
  if (tForm) { tForm.addEventListener("submit", function (e) { e.preventDefault(); const inp = document.getElementById("bp-type-inp"); if (inp && inp.value.trim()) { browserInteract({ kind: "type", text: inp.value }); inp.value = ""; } }); }
  const entB = document.getElementById("bp-enter-btn"); if (entB) { entB.addEventListener("click", function () { browserInteract({ kind: "key", key: "Enter" }); }); }
  const appCan = document.getElementById("bp-app-cancel"); if (appCan) { appCan.addEventListener("click", hideBpApproval); }
  const appOk = document.getElementById("bp-app-confirm"); if (appOk) { appOk.addEventListener("click", function () { const fn = bpPendingApproval; hideBpApproval(); if (fn) { fn(); } }); }
  const img = document.getElementById("bp-viewport-img");
  if (img) {
    img.addEventListener("click", function (ev) {
      const rect = img.getBoundingClientRect(); if (!rect.width || !rect.height) { return; }
      const vw = (browserOverview && browserOverview.viewport_w) || 1280, vh = (browserOverview && browserOverview.viewport_h) || 800;
      browserInteract({ kind: "click", x: Math.round((ev.clientX - rect.left) * (vw / rect.width)), y: Math.round((ev.clientY - rect.top) * (vh / rect.height)) });
    });
    img.addEventListener("wheel", function (ev) {
      if (!browserOverview || !browserOverview.running) { return; }
      ev.preventDefault(); bpWheelAccum += ev.deltaY; clearTimeout(bpWheelTimer);
      bpWheelTimer = setTimeout(function () { const dy = Math.max(-960, Math.min(960, Math.round(bpWheelAccum))); bpWheelAccum = 0; if (Math.abs(dy) >= 24) { browserInteract({ kind: "scroll", delta_y: dy }); } }, 180);
    }, { passive: false });
  }
  const bmBtn = document.getElementById("bp-bm-btn");
  if (bmBtn) {
    bmBtn.addEventListener("click", async function () {
      const u = ((document.getElementById("bp-url-inp") || {}).value || (browserOverview && browserOverview.url) || "").trim(); if (!u) { return; }
      const r = await fetch("/api/browser/bookmarks", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: ((browserOverview && browserOverview.title) || u).slice(0, 150), url: normalizeBrowserInput(u) }) });
      const d = await safeJson(r); if (r.ok && d) { renderBrowserHub(d); setBrowserStatus(t("bp_bm_saved")); } else { setBrowserStatus((d && d.detail) || "Failed."); }
    });
  }
  const clipB = document.getElementById("bp-clip-btn"), seoB = document.getElementById("bp-seo-btn");
  if (clipB) { clipB.addEventListener("click", async function () { const r = await fetch("/api/browser/clip", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) }), d = await safeJson(r); if (!r.ok) { setBrowserStatus((d && d.detail) || "Clip failed."); return; } setBrowserStatus(t("bp_clipped") + " " + (d.path || "")); if (typeof renderWorkspaceFilesTree === "function") { renderWorkspaceFilesTree(); } }); }
  if (seoB) { seoB.addEventListener("click", async function () { const r = await fetch("/api/browser/dom"), d = await safeJson(r); if (!r.ok) { setBrowserStatus((d && d.detail) || "No rendered page."); return; } if (typeof window.openSeoWithRenderedDom === "function") { window.openSeoWithRenderedDom(d.url || "", d.raw_html || "", ""); } }); }
  const pForm = document.getElementById("bp-pilot-form"), pStop = document.getElementById("bp-pilot-stop-btn");
  if (pForm) { pForm.addEventListener("submit", function (e) { e.preventDefault(); const g = ((document.getElementById("bp-goal-inp") || {}).value || "").trim(), u = ((document.getElementById("bp-url-inp") || {}).value || "").trim(); if (!g) { return; } hideBpApproval(); bpPilotSteps = []; runBrowserPilotLoop(g, u, 1, null); }); }
  if (pStop) { pStop.addEventListener("click", function () { bpPilotActive = false; pStop.hidden = true; setBrowserStatus(t("bp_pilot_stopped")); }); }
}
"""
