"""Client controller for Living Memory (USER.md / MEMORY.md), Curation Queue & Proactive Briefings."""

MEMORY_SCRIPT: str = r"""
let memoryOverview = null;
let memoryActiveTab = "person";

function setMemoryTab(tab) {
  const safe = ["person", "docs", "routines", "proposals", "daily", "briefings"].includes(tab) ? tab : "person";
  memoryActiveTab = safe;
  document.querySelectorAll("#memory-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-mem-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    const panel = document.getElementById("mem-panel-" + (btn.getAttribute("data-mem-tab") || ""));
    if (panel) { panel.hidden = !on; }
  });
  if (safe === "routines" && typeof loadRoutinesOverview === "function") { loadRoutinesOverview(); }
  if (safe === "person" && typeof loadPersonCard === "function") { loadPersonCard(); }
}

function syncMemoryBadges(ov) {
  const unread = Number((ov && ov.unread_briefings_count) || 0);
  const props = Number((ov && ov.pending_proposals_count) || 0);
  const total = unread + props;
  const railCnt = document.getElementById("rail-briefing-count");
  if (railCnt) { railCnt.textContent = String(total); railCnt.hidden = total === 0; }
  const bCnt = document.getElementById("mem-briefings-cnt");
  if (bCnt) { bCnt.textContent = String(unread); bCnt.hidden = unread === 0; }
  const pCnt = document.getElementById("mem-proposals-cnt");
  if (pCnt) { pCnt.textContent = String(props); pCnt.hidden = props === 0; }
}

async function handleBriefingAction(kind, payload, brfId) {
  const modal = document.getElementById("memory-modal");
  if (kind === "open_proposals") { setMemoryTab("proposals"); return; }
  if (kind === "open_daily") { setMemoryTab("daily"); return; }
  if (kind === "open_routines") { setMemoryTab("routines"); return; }
  if (kind === "approve_routine" && payload && typeof runRoutineNow === "function") {
    await runRoutineNow(payload, true);
    if (brfId) { await dismissMemoryBriefing(brfId); }
    return;
  }
  if (kind === "approve_workflow" && payload) {
    if (modal && modal.open) { modal.close(); }
    if (typeof openWorkflowsView === "function") {
      await openWorkflowsView();
      if (typeof wfActiveId !== "undefined") { wfActiveId = payload; }
      if (typeof renderWorkflowsView === "function") { renderWorkflowsView(); }
      if (typeof runActiveWorkflowStream === "function") { runActiveWorkflowStream("", true); }
    }
    if (brfId) { dismissMemoryBriefing(brfId); }
    return;
  }
  if (kind === "open_workflows") {
    if (modal && modal.open) { modal.close(); }
    if (typeof openWorkflowsView === "function") { openWorkflowsView(); }
    return;
  }
  if (kind === "open_note" && payload) {
    if (modal && modal.open) { modal.close(); }
    if (typeof openFileInCenter === "function") { openFileInCenter(payload); }
    else if (typeof openLibraryCatalog === "function") { openLibraryCatalog(null); }
    return;
  }
  if (kind === "chat_agent" && payload) {
    if (modal && modal.open) { modal.close(); }
    if (typeof selectActiveAgent === "function") { selectActiveAgent(payload); }
    if (typeof queryEl !== "undefined" && queryEl) { queryEl.focus(); }
    return;
  }
  if (kind === "open_health") {
    if (modal && modal.open) { modal.close(); }
    if (typeof openHealthHub === "function") { openHealthHub("medical"); }
    return;
  }
  if (kind === "open_work") {
    if (modal && modal.open) { modal.close(); }
    if (typeof isModuleEnabled === "function" && !isModuleEnabled("work_os")) {
      if (typeof openModulesHub === "function") { openModulesHub(); }
      return;
    }
    if (typeof setActiveRailSection === "function") { setActiveRailSection("work", true); }
  }
}

function renderMemoryBriefings(ov) {
  const list = document.getElementById("mem-briefings-list");
  if (!list) { return; }
  const items = Array.isArray(ov && ov.briefings) ? ov.briefings : [];
  if (!items.length) {
    list.innerHTML = "<div class='mem-card text-center text-xs text-[#738196] py-5'>" + escapeHtml(t("mem_brf_empty")) + "</div>";
    return;
  }
  list.innerHTML = items.map(function (b) {
    const cls = typeof realmClassBadgeHtml === "function" ? realmClassBadgeHtml(b.realm_class) : "";
    const isAppr = b.action_kind === "approve_routine" || b.action_kind === "approve_workflow";
    const actCls = isAppr ? "px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition" : "wb-btn wb-btn-sm";
    const actBtn = b.action_kind ? ("<button type='button' data-brf-act='" + escapeHtml(b.action_kind) + "' data-brf-pay='" + escapeHtml(b.action_payload || "") + "' data-brf-id='" + escapeHtml(b.id) + "' class='" + actCls + "'>" + escapeHtml(b.action_label || t("mem_open")) + "</button>") : "";
    return "<article class='mem-card" + (!b.read ? " is-unread" : "") + (b.severity === "urgent" ? " is-urgent" : "") + "'>"
      + "<div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap'>" + cls + "<span class='mem-card-title'>" + escapeHtml(b.title) + "</span></div>"
      + "<button type='button' data-brf-dismiss='" + escapeHtml(b.id) + "' aria-label='" + escapeHtml(t("mem_dismiss")) + "' class='text-xs text-[#738196] hover:text-[#EEF2F8] px-1.5 py-0.5'>✕</button></div>"
      + "<p class='mem-card-copy'>" + escapeHtml(b.summary) + "</p>"
      + "<div class='mem-card-foot'><span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(String(b.created_at || "").slice(0, 16).replace("T", " ")) + "</span>" + actBtn + "</div></article>";
  }).join("");
  list.querySelectorAll("[data-brf-act]").forEach(function (btn) {
    btn.addEventListener("click", function () { handleBriefingAction(btn.getAttribute("data-brf-act") || "", btn.getAttribute("data-brf-pay") || "", btn.getAttribute("data-brf-id") || ""); });
  });
  list.querySelectorAll("[data-brf-dismiss]").forEach(function (btn) {
    btn.addEventListener("click", function () { dismissMemoryBriefing(btn.getAttribute("data-brf-dismiss") || ""); });
  });
}

function renderMemoryProposals(ov) {
  const list = document.getElementById("mem-proposals-list");
  if (!list) { return; }
  const items = Array.isArray(ov && ov.proposals) ? ov.proposals : [];
  if (!items.length) {
    list.innerHTML = "<div class='mem-card text-center text-xs text-[#738196] py-5'>" + escapeHtml(t("mem_prop_empty")) + "</div>";
    return;
  }
  list.innerHTML = items.map(function (p) {
    const dest = p.target === "user" ? "USER.md" : ("MEMORY.md (" + (p.area || "workspace") + ")");
    return "<article class='mem-card is-unread' data-prop-id='" + escapeHtml(p.id) + "'>"
      + "<div class='mem-card-top'><span class='mod-badge mod-badge-cls'>" + escapeHtml(dest) + "</span>"
      + "<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(p.source || "") + "</span></div>"
      + "<p class='mem-card-copy text-[#EEF2F8]'>" + escapeHtml(p.text) + "</p>"
      + "<div class='flex items-center justify-end gap-2'>"
      + "<button type='button' data-prop-dismiss='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("mem_dismiss")) + "</button>"
      + "<button type='button' data-prop-approve='" + escapeHtml(p.id) + "' class='px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition'>" + escapeHtml(t("mem_approve")) + "</button>"
      + "</div></article>";
  }).join("");
  list.querySelectorAll("[data-prop-approve]").forEach(function (btn) {
    btn.addEventListener("click", function () { decideMemoryProposal(btn.getAttribute("data-prop-approve") || "", true); });
  });
  list.querySelectorAll("[data-prop-dismiss]").forEach(function (btn) {
    btn.addEventListener("click", function () { decideMemoryProposal(btn.getAttribute("data-prop-dismiss") || "", false); });
  });
}

function renderMemoryHub(ov) {
  if (!ov) { return; }
  memoryOverview = ov;
  syncMemoryBadges(ov);
  const areaPill = document.getElementById("mem-area-pill"), wsLbl = document.getElementById("mem-ws-lbl");
  if (areaPill) { areaPill.textContent = ov.area || "knowledge_base"; }
  if (wsLbl) { wsLbl.textContent = "(" + (ov.area || "knowledge_base") + ")"; }
  const uTa = document.getElementById("mem-user-ta"), wTa = document.getElementById("mem-ws-ta");
  if (uTa && document.activeElement !== uTa) { uTa.value = ov.user_md || ""; }
  if (wTa && document.activeElement !== wTa) { wTa.value = ov.workspace_md || ""; }
  const inj = document.getElementById("mem-inject-toggle");
  if (inj && ov.config) { inj.checked = ov.config.inject_into_prompts !== false; }
  const hb = ov.heartbeat || {};
  const setChk = function (id, val) { const el = document.getElementById(id); if (el) { el.checked = val !== false; } };
  setChk("mem-hb-enabled", hb.enabled); setChk("mem-hb-work", hb.check_work_deadlines);
  setChk("mem-hb-curate", hb.check_memory_curation); setChk("mem-hb-daily", hb.check_daily_reflection);
  const intSel = document.getElementById("mem-hb-interval");
  if (intSel && hb.interval_minutes) { intSel.value = String(hb.interval_minutes); }
  const lastEl = document.getElementById("mem-hb-last");
  if (lastEl) { lastEl.textContent = hb.last_tick_at ? (t("mem_hb_last_lbl") + " " + String(hb.last_tick_at).slice(0, 16).replace("T", " ")) : ""; }
  const dHead = document.getElementById("mem-daily-heading"), dPre = document.getElementById("mem-daily-view");
  if (dHead) { dHead.textContent = "daily/" + (ov.today_date || "") + ".md"; }
  if (dPre) { dPre.textContent = ov.today_md || t("mem_daily_empty"); }
  renderMemoryBriefings(ov);
  renderMemoryProposals(ov);
}

async function loadMemoryOverview() {
  try {
    const res = await fetch("/api/memory");
    const data = await safeJson(res);
    if (res.ok && data) { renderMemoryHub(data); }
  } catch (_e) {}
}

async function openMemoryHub(tab) {
  const modal = document.getElementById("memory-modal");
  if (!modal) { return; }
  const defaultTab = (memoryOverview && Number(memoryOverview.unread_briefings_count || 0) > 0) ? "briefings" : "person";
  setMemoryTab(tab || defaultTab);
  await loadMemoryOverview();
  if (!modal.open) { modal.showModal(); }
}

async function memApiMutate(url, method, body, okMsg) {
  const st = document.getElementById("mem-status");
  try {
    const res = await fetch(url, { method: method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Request failed."); }
    renderMemoryHub(data.overview || data);
    if (st && okMsg) { st.textContent = okMsg; }
    return data;
  } catch (err) {
    if (st) { st.textContent = err.message || "Request failed."; }
    return null;
  }
}

function decideMemoryProposal(id, approve) {
  memApiMutate("/api/memory/proposals/" + encodeURIComponent(id) + (approve ? "/approve" : "/dismiss"), "POST", null, t(approve ? "mem_approved_ok" : "mem_dismissed_ok"));
}
function dismissMemoryBriefing(id) { memApiMutate("/api/memory/briefings/" + encodeURIComponent(id), "DELETE", null, ""); }

function bindMemoryUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const railBtn = document.getElementById("rail-memory-btn"), modal = document.getElementById("memory-modal");
  if (railBtn) { railBtn.addEventListener("click", function () { openMemoryHub(); }); }
  const closeBtn = document.getElementById("close-memory-modal"), doneBtn = document.getElementById("mem-done-btn");
  if (closeBtn && modal) { closeBtn.addEventListener("click", function () { modal.close(); }); }
  if (doneBtn && modal) { doneBtn.addEventListener("click", function () { modal.close(); }); }
  document.querySelectorAll("#memory-tablist [role='tab']").forEach(function (btn) {
    btn.addEventListener("click", function () { setMemoryTab(btn.getAttribute("data-mem-tab") || "briefings"); });
  });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#memory-tablist [role='tab']", function (btn) { setMemoryTab(btn.getAttribute("data-mem-tab") || "briefings"); }); }
  const hbRun = document.getElementById("mem-run-hb-btn");
  if (hbRun) { hbRun.addEventListener("click", async function () { const d = await memApiMutate("/api/memory/heartbeat/run", "POST", null, t("mem_hb_ran")); if (d && d.new_proposals > 0) { setMemoryTab("proposals"); } }); }
  const readAll = document.getElementById("mem-read-all-btn");
  if (readAll) { readAll.addEventListener("click", function () { memApiMutate("/api/memory/briefings/read-all", "POST", null, ""); }); }
  const curBtn = document.getElementById("mem-curate-btn");
  if (curBtn) { curBtn.addEventListener("click", function () { memApiMutate("/api/memory/curate", "POST", null, t("mem_curated_ok")); }); }
  const suBtn = document.getElementById("mem-save-user-btn"), swBtn = document.getElementById("mem-save-ws-btn");
  if (suBtn) { suBtn.addEventListener("click", function () { memApiMutate("/api/memory/user", "PUT", { content: (document.getElementById("mem-user-ta") || {}).value || "" }, t("mem_saved_user")); }); }
  if (swBtn) { swBtn.addEventListener("click", function () { memApiMutate("/api/memory/workspace", "PUT", { content: (document.getElementById("mem-ws-ta") || {}).value || "" }, t("mem_saved_ws")); }); }
  const inj = document.getElementById("mem-inject-toggle");
  if (inj) { inj.addEventListener("change", function () { memApiMutate("/api/memory/config", "PATCH", { inject_into_prompts: Boolean(inj.checked) }, t("mem_cfg_saved")); }); }
  const patchHb = function (obj) { memApiMutate("/api/memory/heartbeat", "PATCH", obj, t("mem_hb_saved")); };
  const bindHb = function (id, key) { const el = document.getElementById(id); if (el) { el.addEventListener("change", function () { const o = {}; o[key] = el.tagName === "SELECT" ? Number(el.value) : Boolean(el.checked); patchHb(o); }); } };
  bindHb("mem-hb-enabled", "enabled"); bindHb("mem-hb-work", "check_work_deadlines"); bindHb("mem-hb-curate", "check_memory_curation"); bindHb("mem-hb-daily", "check_daily_reflection"); bindHb("mem-hb-interval", "interval_minutes");
  const pForm = document.getElementById("mem-prop-form");
  if (pForm) {
    pForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const inp = document.getElementById("mem-prop-input"), tgt = document.getElementById("mem-prop-target");
      if (!inp || !inp.value.trim()) { return; }
      const ok = await memApiMutate("/api/memory/proposals", "POST", { target: tgt ? tgt.value : "workspace", text: inp.value.trim(), source: "manual" }, t("mem_prop_added"));
      if (ok) { inp.value = ""; }
    });
  }
  const dForm = document.getElementById("mem-daily-form");
  if (dForm) {
    dForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const inp = document.getElementById("mem-daily-input");
      if (!inp || !inp.value.trim()) { return; }
      const ok = await memApiMutate("/api/memory/daily", "POST", { entry: inp.value.trim() }, t("mem_daily_saved"));
      if (ok) { inp.value = ""; }
    });
  }
  loadMemoryOverview();
}
"""
