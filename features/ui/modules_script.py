"""Self-contained Modules Hub controller: dynamic UI gating, stranded-view rescue & agent binding."""

MODULES_SCRIPT: str = r"""
let modulesCatalog = [];
let modulesCore = [];
let modulesReadyIds = ["work_os", "workflows", "developer", "learning_craft", "ai_engineering", "health_vitality", "requirements_eng", "seo_aeo_geo", "programming", "browser_pilot", "channels_bridge", "social_studio", "finance_studio"];
const ROLE_PACK_MAP = {
  core: [],
  everyday: ["work_os", "learning_craft", "health_vitality", "channels_bridge"],
  creator: ["work_os", "social_studio", "finance_studio", "seo_aeo_geo", "browser_pilot", "workflows"],
  builder: ["work_os", "developer", "programming", "requirements_eng", "ai_engineering", "workflows"],
};
let enabledModuleIds = new Set();
let moduleBindings = {};
let modulesLoaded = false;

const BP_TOOL_TO_MODULE = { terminal: "developer", work: "work_os", focus: "work_os", impact: "work_os", workflows: "workflows", library: "" };

function initModulesFromCache() {
  try {
    const raw = safeStorageGet("realm_modules_enabled");
    if (raw) {
      const arr = JSON.parse(raw);
      if (Array.isArray(arr)) { enabledModuleIds = new Set(arr.map(String)); }
    }
  } catch (_e) {}
}

function isModuleEnabled(modId) {
  if (!modId) { return true; }
  return enabledModuleIds.has(String(modId));
}

function getModuleBoundAgent(modId) {
  return String(moduleBindings[String(modId || "")] || "");
}

function moduleForBottomTool(tool) {
  return BP_TOOL_TO_MODULE[String(tool || "")] || "";
}

function isBottomToolEnabled(tool) {
  const mod = moduleForBottomTool(tool);
  return !mod || isModuleEnabled(mod);
}

function adoptModulesPayload(data) {
  if (!data || !Array.isArray(data.modules)) { return; }
  modulesCatalog = data.modules;
  modulesCore = Array.isArray(data.core) ? data.core : [];
  if (Array.isArray(data.ready_ids) && data.ready_ids.length) { modulesReadyIds = data.ready_ids.map(String); }
  enabledModuleIds = new Set((Array.isArray(data.enabled_ids) ? data.enabled_ids : []).map(String));
  moduleBindings = {};
  modulesCatalog.forEach(function (m) { moduleBindings[m.id] = String(m.bound_agent_id || ""); });
  modulesLoaded = true;
  safeStorageSet("realm_modules_enabled", JSON.stringify(Array.from(enabledModuleIds)));
  applyModuleVisibility();
  renderModulesHub();
  renderOnboardingModules();
}

function rescueStrandedModuleView() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const workOff = !isModuleEnabled("work_os");
  const wfOff = !isModuleEnabled("workflows");
  const onWork = (typeof wbViewOpen !== "undefined" && wbViewOpen)
    || (typeof focViewOpen !== "undefined" && focViewOpen)
    || (typeof impViewOpen !== "undefined" && impViewOpen)
    || (typeof activeRailSection !== "undefined" && activeRailSection === "work");
  const onWf = (typeof wfViewOpen !== "undefined" && wfViewOpen)
    || (typeof activeRailSection !== "undefined" && activeRailSection === "workflows");
  if ((workOff && onWork) || (wfOff && onWf)) {
    if (typeof closeWorkBoardView === "function" && workOff) { closeWorkBoardView(); }
    if (typeof closeFocusView === "function" && workOff) { closeFocusView(); }
    if (typeof closeImpactView === "function" && workOff) { closeImpactView(); }
    if (typeof closeWorkflowsView === "function" && wfOff) { closeWorkflowsView(); }
    if (typeof setActiveRailSection === "function") { setActiveRailSection("chat", true); }
  }
  if (workOff) {
    const topTm = document.getElementById("topbar-timer-pill");
    if (topTm) { topTm.hidden = true; }
  }
}

function applyModuleVisibility() {
  document.querySelectorAll("[data-mod-gate]").forEach(function (el) {
    const mod = el.getAttribute("data-mod-gate") || "";
    el.hidden = !isModuleEnabled(mod);
  });
  rescueStrandedModuleView();
  if (typeof syncBottomPanelModules === "function") { syncBottomPanelModules(); }
  const count = modulesReadyIds.filter(function (id) { return enabledModuleIds.has(id); }).length;
  const badge = document.getElementById("rail-modules-count");
  if (badge) { badge.textContent = String(count); badge.hidden = count === 0; }
  const pill = document.getElementById("mod-active-pill");
  if (pill) { pill.textContent = count + " / " + modulesReadyIds.length; }
  const cfgSum = document.getElementById("settings-modules-summary");
  if (cfgSum) { cfgSum.textContent = count ? t("mod_sum_active", { n: count, total: modulesReadyIds.length }) : t("mod_sum_core"); }
  if (typeof broadcastToEmbedFrames === "function") {
    broadcastToEmbedFrames({ type: "realm:sync-modules", enabledIds: Array.from(enabledModuleIds) });
  }
}

async function loadModulesRegistry() {
  try {
    const res = await fetch("/api/modules");
    const data = await safeJson(res);
    if (res.ok && data) { adoptModulesPayload(data); }
  } catch (_e) {}
}

async function toggleModuleState(modId, enabled) {
  const st = document.getElementById("mod-status");
  try {
    const res = await fetch("/api/modules/" + encodeURIComponent(modId), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled: Boolean(enabled) }),
    });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Could not update module."); }
    adoptModulesPayload(data);
    if (enabled && modId === "work_os" && typeof loadWorkBoardSummary === "function") { loadWorkBoardSummary(false); }
    if (enabled && modId === "workflows" && typeof loadWorkflows === "function") { loadWorkflows(); }
    if (st) { st.textContent = t(enabled ? "mod_toast_on" : "mod_toast_off"); }
  } catch (err) {
    renderModulesHub();
    if (st) { st.textContent = err.message || "Could not update module."; }
  }
}

async function updateModuleBoundAgent(modId, agentId) {
  const st = document.getElementById("mod-status");
  try {
    const res = await fetch("/api/modules/" + encodeURIComponent(modId), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ bound_agent_id: String(agentId || "") }),
    });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Could not assign agent."); }
    adoptModulesPayload(data);
    if (st) { st.textContent = t("mod_agent_saved"); }
  } catch (err) {
    if (st) { st.textContent = err.message || "Could not assign agent."; }
  }
}

async function applyModulesPreset(ids) {
  const st = document.getElementById("mod-status");
  try {
    const res = await fetch("/api/modules/preset", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ enabled_ids: ids }),
    });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Could not apply preset."); }
    adoptModulesPayload(data);
    if (ids.includes("work_os") && typeof loadWorkBoardSummary === "function") { loadWorkBoardSummary(false); }
    if (ids.includes("workflows") && typeof loadWorkflows === "function") { loadWorkflows(); }
    if (st) { st.textContent = t("mod_data_safe"); }
  } catch (err) {
    if (st) { st.textContent = err.message || "Could not apply preset."; }
  }
}

function modAgentOptionsHtml(selectedId, recClass) {
  const list = typeof agentTeam !== "undefined" && Array.isArray(agentTeam) ? agentTeam : [];
  let html = "<option value=''>" + escapeHtml(t("mod_agent_auto")) + "</option>";
  list.forEach(function (ag) {
    const cls = ag.realm_class && typeof realmClassLabel === "function" ? realmClassLabel(ag.realm_class) : "";
    const match = recClass && ag.realm_class === recClass ? " ★" : "";
    const lbl = ag.name + (cls ? (" · " + cls) : "") + match;
    html += "<option value='" + escapeHtml(ag.id) + "'" + (ag.id === selectedId ? " selected" : "") + ">" + escapeHtml(lbl) + "</option>";
  });
  return html;
}

function renderModuleCardHtml(m) {
  const planned = m.status !== "ready", polLocked = Boolean(m.policy_locked);
  const on = !planned && !polLocked && isModuleEnabled(m.id);
  const clsBadge = m.recommended_class ? (typeof realmClassBadgeHtml === "function" ? realmClassBadgeHtml(m.recommended_class) : ("<span class='mod-badge mod-badge-cls'>" + escapeHtml(m.recommended_class) + "</span>")) : "";
  const privBadge = m.privacy_default === "local_only" ? "<span class='mod-badge mod-badge-priv'>" + escapeHtml(t("mod_local_only")) + "</span>" : "";
  const soonBadge = planned ? "<span class='mod-badge mod-badge-soon'>" + escapeHtml(t("mod_coming_soon")) + "</span>" : (polLocked ? "<span class='mod-badge mod-badge-soon'>" + escapeHtml(t("pol_mod_locked")) + "</span>" : "");
  const caps = (Array.isArray(m.capabilities) ? m.capabilities : []).map(function (c) { return "<span class='mod-cap'>" + escapeHtml(c) + "</span>"; }).join("");
  const ctrl = (planned || polLocked)
    ? "<input type='checkbox' switch role='switch' disabled aria-label='" + escapeHtml(m.name) + "' class='shrink-0'/>"
    : "<input type='checkbox' switch role='switch' data-mod-toggle='" + escapeHtml(m.id) + "'" + (on ? " checked" : "") + " aria-label='" + escapeHtml(m.name) + "' class='shrink-0'/>";
  const agentRow = (planned || polLocked) ? "" : (
    "<div class='mod-agent-row'><label class='mod-agent-lbl' for='mod-ag-" + escapeHtml(m.id) + "'>" + escapeHtml(t("mod_agent_lbl")) + "</label>"
    + "<select id='mod-ag-" + escapeHtml(m.id) + "' data-mod-agent='" + escapeHtml(m.id) + "' class='mod-agent-sel'>" + modAgentOptionsHtml(getModuleBoundAgent(m.id), m.recommended_class) + "</select></div>"
  );
  return "<article class='mod-card" + (on ? " is-enabled" : "") + (planned ? " is-planned" : "") + "' data-mod-card='" + escapeHtml(m.id) + "'>"
    + "<div class='mod-card-top'><div class='min-w-0'><div class='mod-card-title'>" + escapeHtml(m.name) + "</div><p class='mod-card-tag mt-1'>" + escapeHtml(m.tagline) + "</p></div>" + ctrl + "</div>"
    + "<div class='mod-badges'>" + clsBadge + privBadge + soonBadge + "</div>"
    + (caps ? ("<div class='mod-caps'>" + caps + "</div>") : "")
    + agentRow + "</article>";
}

function renderModulesHub() {
  const coreEl = document.getElementById("mod-core-strip");
  const readyEl = document.getElementById("mod-ready-grid");
  const planEl = document.getElementById("mod-planned-grid");
  if (coreEl && modulesCore.length) {
    coreEl.innerHTML = modulesCore.map(function (c) {
      return "<span class='mod-core-chip' title='" + escapeHtml(c.summary) + "'><span class='mod-core-dot' aria-hidden='true'></span><span>" + escapeHtml(c.name) + "</span></span>";
    }).join("");
  }
  if (readyEl) {
    const ready = modulesCatalog.filter(function (m) { return m.status === "ready"; });
    readyEl.innerHTML = ready.map(renderModuleCardHtml).join("");
    readyEl.querySelectorAll("[data-mod-toggle]").forEach(function (chk) {
      chk.addEventListener("change", function () { toggleModuleState(chk.getAttribute("data-mod-toggle") || "", chk.checked); });
    });
    readyEl.querySelectorAll("[data-mod-agent]").forEach(function (sel) {
      sel.addEventListener("change", function () { updateModuleBoundAgent(sel.getAttribute("data-mod-agent") || "", sel.value); });
    });
  }
  if (planEl) {
    const planned = modulesCatalog.filter(function (m) { return m.status !== "ready"; });
    planEl.innerHTML = planned.map(renderModuleCardHtml).join("");
    const pSec = document.getElementById("mod-planned-sec"); if (pSec) { pSec.hidden = planned.length === 0; }
  }
}

function renderOnboardingModules() {
  const box = document.getElementById("onboarding-modules-list");
  if (!box) { return; }
  const ready = modulesCatalog.filter(function (m) { return m.status === "ready"; });
  if (!ready.length) { return; }
  box.innerHTML = ready.map(function (m) {
    const on = isModuleEnabled(m.id);
    return "<button type='button' class='ob-mod-chip' data-ob-mod='" + escapeHtml(m.id) + "' aria-pressed='" + String(on) + "'>"
      + "<span class='min-w-0'><span class='block text-xs font-medium text-[#EEF2F8] truncate'>" + escapeHtml(m.name) + "</span>"
      + "<span class='block text-2xs text-[#A0B0C8] truncate'>" + escapeHtml(m.recommended_class ? ("REALM · " + m.recommended_class) : "") + "</span></span>"
      + "<span class='text-2xs font-mono " + (on ? "text-[#4BB8E8]" : "text-[#738196]") + " shrink-0'>" + (on ? "ON" : "OFF") + "</span></button>";
  }).join("");
  box.querySelectorAll("[data-ob-mod]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const id = btn.getAttribute("data-ob-mod") || "";
      toggleModuleState(id, !isModuleEnabled(id));
    });
  });
}

function openModulesHub() {
  const modal = document.getElementById("modules-modal");
  if (!modal) { return; }
  if (!modulesLoaded) { loadModulesRegistry(); }
  renderModulesHub();
  if (!modal.open) { modal.showModal(); }
}

function bindModulesUX() {
  initModulesFromCache();
  applyModuleVisibility();
  const railBtn = document.getElementById("rail-modules-btn");
  if (railBtn) { railBtn.addEventListener("click", openModulesHub); }
  const setBtn = document.getElementById("settings-open-modules-btn");
  if (setBtn) { setBtn.addEventListener("click", function () { if (typeof settingsModal !== "undefined" && settingsModal && settingsModal.open) { settingsModal.close(); } openModulesHub(); }); }
  const closeBtn = document.getElementById("close-modules-modal"), doneBtn = document.getElementById("mod-done-btn");
  const modal = document.getElementById("modules-modal");
  if (closeBtn && modal) { closeBtn.addEventListener("click", function () { modal.close(); }); }
  if (doneBtn && modal) { doneBtn.addEventListener("click", function () { modal.close(); }); }
  const coreBtn = document.getElementById("mod-preset-core-btn"), allBtn = document.getElementById("mod-preset-all-btn");
  if (coreBtn) { coreBtn.addEventListener("click", function () { applyModulesPreset([]); }); }
  if (allBtn) { allBtn.addEventListener("click", function () { applyModulesPreset(modulesReadyIds.slice()); }); }
  const applyRolePack = function (key) {
    const raw = ROLE_PACK_MAP[key] || [];
    applyModulesPreset(raw.filter(function (id) { return modulesReadyIds.includes(id); }));
  };
  [["mod-preset-everyday-btn", "everyday"], ["mod-preset-creator-btn", "creator"], ["mod-preset-builder-btn", "builder"]].forEach(function (pair) {
    const b = document.getElementById(pair[0]);
    if (b) { b.addEventListener("click", function () { applyRolePack(pair[1]); }); }
  });
  document.querySelectorAll("[data-ob-pack]").forEach(function (b) {
    b.addEventListener("click", function () { applyRolePack(b.getAttribute("data-ob-pack") || "core"); });
  });
  window.addEventListener("message", function (e) {
    if (e.origin !== window.location.origin || !e.data || e.data.type !== "realm:sync-modules") { return; }
    if (Array.isArray(e.data.enabledIds)) {
      enabledModuleIds = new Set(e.data.enabledIds.map(String));
      applyModuleVisibility();
    }
  });
  if (typeof IS_EMBED === "undefined" || !IS_EMBED) { loadModulesRegistry(); }
}
"""
