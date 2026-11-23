"""Client controller for Built-In Browser & Web Pilot (Isolated CDP + REALM Tier 3 + SEO Handoff)."""

BROWSER_SCRIPT: str = r"""
let browserOverview = null;
let bpPendingApproval = null;
let bpPilotActive = false, bpPilotSteps = [], bpPilotGoal = "";

function setBrowserStatus(msg) { const el = document.getElementById("bp-status"); if (el && msg) { el.textContent = msg; } }

function showBpApproval(title, reason, retryFn) {
  bpPendingApproval = retryFn;
  const box = document.getElementById("bp-approval-box"); if (box) { box.hidden = false; }
  const tt = document.getElementById("bp-app-title"), rs = document.getElementById("bp-app-reason");
  if (tt) { tt.textContent = title; } if (rs) { rs.textContent = reason; }
}

function hideBpApproval() {
  bpPendingApproval = null;
  const box = document.getElementById("bp-approval-box"); if (box) { box.hidden = true; }
}

function renderBrowserHub(ov) {
  if (!ov) { return; }
  browserOverview = ov;
  const eng = document.getElementById("bp-engine-pill");
  if (eng) { eng.textContent = ov.available_browser ? (ov.available_browser + (ov.running ? " · Live" : "")) : t("bp_no_bin"); }
  const lock = document.getElementById("bp-lock-banner");
  if (lock) { lock.hidden = !ov.strict_local_only; }
  const urlInp = document.getElementById("bp-url-inp");
  if (urlInp && ov.url && document.activeElement !== urlInp) { urlInp.value = ov.url; }

  const img = document.getElementById("bp-viewport-img"), emp = document.getElementById("bp-empty-state");
  const hasShot = Boolean(ov.running && ov.screenshot_b64);
  if (img) {
    img.hidden = !hasShot;
    if (hasShot) { img.src = "data:image/jpeg;base64," + ov.screenshot_b64; img.title = ov.title || ov.url || ""; }
  }
  if (emp) { emp.hidden = hasShot; }

  const bmList = document.getElementById("bp-bm-list");
  if (bmList) {
    const bms = ov.bookmarks || [];
    bmList.innerHTML = bms.length ? bms.map(function (b) {
      return "<div class='bp-side-item'><button type='button' class='bp-side-link' data-bp-go='" + escapeHtml(b.url) + "' title='" + escapeHtml(b.url) + "'>" + escapeHtml(b.title) + "</button>"
        + "<button type='button' data-bp-del-bm='" + escapeHtml(b.id) + "' aria-label='Remove bookmark' class='wb-btn wb-btn-sm'>✕</button></div>";
    }).join("") : ("<span class='text-xs text-[#738196]'>" + escapeHtml(t("bp_bms_empty")) + "</span>");
    bmList.querySelectorAll("[data-bp-go]").forEach(function (btn) { btn.addEventListener("click", function () { browserNavigate(btn.getAttribute("data-bp-go") || ""); }); });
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
    const hist = ov.history || [];
    hList.innerHTML = hist.length ? hist.slice(0, 12).map(function (h) {
      return "<div class='bp-side-item'><button type='button' class='bp-side-link' data-bp-go='" + escapeHtml(h.url) + "' title='" + escapeHtml(h.url) + "'>" + escapeHtml(h.title || h.url) + "</button></div>";
    }).join("") : ("<span class='text-xs text-[#738196]'>" + escapeHtml(t("bp_hist_empty")) + "</span>");
    hList.querySelectorAll("[data-bp-go]").forEach(function (btn) { btn.addEventListener("click", function () { browserNavigate(btn.getAttribute("data-bp-go") || ""); }); });
  }
}

async function loadBrowserOverview() {
  try {
    const r = await fetch("/api/browser"), d = await safeJson(r);
    if (r.ok && d) { renderBrowserHub(d); }
  } catch (_e) {}
}

async function browserNavigate(rawUrl) {
  const url = String(rawUrl || "").trim();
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
    const body = { goal: goal, start_url: idx === 1 ? (startUrl || "") : "", step_index: idx, max_steps: 5, agent_id: (typeof activeAgentId !== "undefined" && activeAgentId) || "lisbeth", history: bpPilotSteps.map(function (s) { return s.action + ": " + (s.detail || s.target_label); }), approved_step: pendingAppr };
    pendingAppr = null;
    const r = await fetch("/api/browser/pilot/step", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const d = await safeJson(r);
    if (!r.ok && r.status !== 202) { setBrowserStatus((d && d.detail) || "Web Pilot error."); bpPilotActive = false; break; }
    if (d && d.overview) { renderBrowserHub(d.overview); }
    if (d && d.step) { bpPilotSteps.push(d.step); }
    if (d && d.needs_approval && d.step) {
      bpPilotActive = false;
      renderBpPilotTrace("", t("aut_needs_appr"));
      const paused = d.step, nextIdx = idx + 1;
      showBpApproval(t("bp_app_t3"), (paused.detail || "") + (paused.text ? (" [" + paused.text + "]") : ""), function () { runBrowserPilotLoop(goal, "", nextIdx, paused); });
      setBrowserStatus(t("bp_app_t3"));
      break;
    }
    if (d && d.done) {
      bpPilotActive = false;
      renderBpPilotTrace(d.summary || "", t("bp_pilot_done"));
      setBrowserStatus(t("bp_pilot_done"));
      break;
    }
    idx += 1;
  }
  if (runB) { runB.disabled = false; } if (stopB) { stopB.hidden = true; }
}

async function openBrowserHub(initialUrl) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("browser_pilot")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("browser-modal");
  if (!modal) { return; }
  hideBpApproval();
  await loadBrowserOverview();
  if (!modal.open) { modal.showModal(); }
  if (initialUrl) { await browserNavigate(initialUrl); }
}

function bindBrowserUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-browser", mod: "browser_pilot", label: t("bp_title"), sub: "Hunter · Isolated CDP Viewport", kbd: "", run: function () { openBrowserHub(""); } }; });
  const modal = document.getElementById("browser-modal");
  const railBtn = document.getElementById("rail-browser-btn"); if (railBtn) { railBtn.addEventListener("click", function () { openBrowserHub(""); }); }
  ["close-browser-modal", "bp-done-btn"].forEach(function (id) { const b = document.getElementById(id); if (b && modal) { b.addEventListener("click", function () { modal.close(); }); } });
  if (modal && !("closedBy" in HTMLDialogElement.prototype)) {
    modal.addEventListener("click", function (ev) {
      if (ev.target !== modal) { return; }
      const r = modal.getBoundingClientRect();
      if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) { modal.close(); }
    });
  }
  const navForm = document.getElementById("bp-nav-form");
  if (navForm) { navForm.addEventListener("submit", function (e) { e.preventDefault(); browserNavigate((document.getElementById("bp-url-inp") || {}).value || ""); }); }
  document.querySelectorAll("[data-bp-quick]").forEach(function (b) { b.addEventListener("click", function () { browserNavigate(b.getAttribute("data-bp-quick") || ""); }); });
  const backB = document.getElementById("bp-back-btn"), fwdB = document.getElementById("bp-fwd-btn"), relB = document.getElementById("bp-reload-btn");
  if (backB) { backB.addEventListener("click", function () { browserNavStep("back"); }); }
  if (fwdB) { fwdB.addEventListener("click", function () { browserNavStep("forward"); }); }
  if (relB) { relB.addEventListener("click", function () { browserNavStep("reload"); }); }
  const stopB = document.getElementById("bp-stop-btn");
  if (stopB) { stopB.addEventListener("click", async function () { const r = await fetch("/api/browser/close", { method: "POST" }), d = await safeJson(r); if (r.ok && d) { renderBrowserHub(d); setBrowserStatus(t("bp_stopped")); } }); }
  const scUp = document.getElementById("bp-scroll-up"), scDn = document.getElementById("bp-scroll-down");
  if (scUp) { scUp.addEventListener("click", function () { browserInteract({ kind: "scroll", delta_y: -480 }); }); }
  if (scDn) { scDn.addEventListener("click", function () { browserInteract({ kind: "scroll", delta_y: 480 }); }); }
  const tForm = document.getElementById("bp-type-form");
  if (tForm) {
    tForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const inp = document.getElementById("bp-type-inp");
      if (inp && inp.value.trim()) { browserInteract({ kind: "type", text: inp.value }); inp.value = ""; }
    });
  }
  const entB = document.getElementById("bp-enter-btn"); if (entB) { entB.addEventListener("click", function () { browserInteract({ kind: "key", key: "Enter" }); }); }
  const appCan = document.getElementById("bp-app-cancel"); if (appCan) { appCan.addEventListener("click", hideBpApproval); }
  const appOk = document.getElementById("bp-app-confirm"); if (appOk) { appOk.addEventListener("click", function () { const fn = bpPendingApproval; hideBpApproval(); if (fn) { fn(); } }); }
  const img = document.getElementById("bp-viewport-img");
  if (img) {
    img.addEventListener("click", function (ev) {
      const rect = img.getBoundingClientRect();
      if (!rect.width || !rect.height) { return; }
      const vw = (browserOverview && browserOverview.viewport_w) || 1280, vh = (browserOverview && browserOverview.viewport_h) || 800;
      const x = Math.round((ev.clientX - rect.left) * (vw / rect.width));
      const y = Math.round((ev.clientY - rect.top) * (vh / rect.height));
      browserInteract({ kind: "click", x: x, y: y });
    });
  }
  const bmBtn = document.getElementById("bp-bm-btn");
  if (bmBtn) {
    bmBtn.addEventListener("click", async function () {
      const u = ((document.getElementById("bp-url-inp") || {}).value || (browserOverview && browserOverview.url) || "").trim();
      if (!u) { return; }
      const ttl = (browserOverview && browserOverview.title) || u;
      const r = await fetch("/api/browser/bookmarks", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: ttl.slice(0, 150), url: u }) });
      const d = await safeJson(r);
      if (r.ok && d) { renderBrowserHub(d); setBrowserStatus(t("bp_bm_saved")); } else { setBrowserStatus((d && d.detail) || "Failed."); }
    });
  }
  const clipB = document.getElementById("bp-clip-btn");
  if (clipB) {
    clipB.addEventListener("click", async function () {
      const r = await fetch("/api/browser/clip", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
      const d = await safeJson(r);
      if (!r.ok) { setBrowserStatus((d && d.detail) || "Clip failed."); return; }
      setBrowserStatus(t("bp_clipped") + " " + (d.path || ""));
      if (typeof renderWorkspaceFilesTree === "function") { renderWorkspaceFilesTree(); }
    });
  }
  const seoB = document.getElementById("bp-seo-btn");
  if (seoB) {
    seoB.addEventListener("click", async function () {
      const r = await fetch("/api/browser/dom"), d = await safeJson(r);
      if (!r.ok) { setBrowserStatus((d && d.detail) || "No rendered page."); return; }
      if (modal && modal.open) { modal.close(); }
      if (typeof window.openSeoWithRenderedDom === "function") { window.openSeoWithRenderedDom(d.url || "", d.raw_html || "", ""); }
    });
  }
  const pForm = document.getElementById("bp-pilot-form"), pStop = document.getElementById("bp-pilot-stop-btn");
  if (pForm) {
    pForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const g = ((document.getElementById("bp-goal-inp") || {}).value || "").trim();
      const u = ((document.getElementById("bp-url-inp") || {}).value || "").trim();
      if (!g) { return; }
      hideBpApproval(); bpPilotSteps = [];
      runBrowserPilotLoop(g, u, 1, null);
    });
  }
  if (pStop) { pStop.addEventListener("click", function () { bpPilotActive = false; pStop.hidden = true; setBrowserStatus(t("bp_pilot_stopped")); }); }
}
"""
