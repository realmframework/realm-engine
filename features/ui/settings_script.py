"""Accessible Full-Canvas Settings vertical navigation, live search filter & tab lifecycle."""

SETTINGS_SCRIPT: str = r"""
let searchStatusOperation = 0;
async function refreshSearchStatus() {
  const version = areaVersion, operation = ++searchStatusOperation, badge = document.getElementById("rag-engine-status-badge");
  try {
    const response = await areaFetch("/api/system-status"), status = await response.json();
    if (version !== areaVersion || operation !== searchStatusOperation) { return; }
    if (!response.ok) { throw new Error(status.detail || "Search status is unavailable."); }
    badge.textContent = status.retrieval_tier === "hybrid_local" ? t("rag_hybrid_active") : t("rag_keyword_active");
  } catch (error) { if (version === areaVersion && operation === searchStatusOperation) { badge.textContent = error.message; } }
}
function modeCopy(everyday, specialist) {
  return "<span data-everyday-only>" + escapeHtml(everyday) + "</span><span data-specialist-only>" + escapeHtml(specialist) + "</span>";
}
function filterSettingsSearch(rawQuery) {
  const q = String(rawQuery || "").trim().toLowerCase();
  const tabs = Array.from(document.querySelectorAll("#settings-tabs [role='tab']"));
  const emptyEl = document.getElementById("settings-search-empty");
  let firstMatch = null, matches = 0;
  tabs.forEach(function (tab) {
    const name = tab.dataset.settingsTab || "";
    const panel = document.getElementById("settings-panel-" + name);
    const haystack = ((tab.textContent || "") + " " + (panel ? panel.textContent : "")).toLowerCase();
    const hit = !q || haystack.includes(q);
    tab.hidden = !hit;
    if (hit) { matches += 1; if (!firstMatch) { firstMatch = name; } }
  });
  document.querySelectorAll(".cfg-group-lbl").forEach(function (lbl) {
    let nxt = lbl.nextElementSibling, anyVis = false;
    while (nxt && !nxt.classList.contains("cfg-group-lbl")) {
      if (nxt.matches("[role='tab']") && !nxt.hidden) { anyVis = true; break; }
      nxt = nxt.nextElementSibling;
    }
    lbl.hidden = !anyVis;
  });
  if (emptyEl) { emptyEl.hidden = matches > 0; }
  const activeTab = document.querySelector("#settings-tabs [role='tab'][aria-selected='true']");
  if (matches === 0) {
    tabs.forEach(function (tab) { const p = document.getElementById("settings-panel-" + tab.dataset.settingsTab); if (p) { p.hidden = true; } });
  } else if (firstMatch && (!activeTab || activeTab.hidden)) {
    activateSettingsTab(firstMatch, false);
  }
}
function activateSettingsTab(name, focus = false) {
  const selected = document.getElementById("settings-tab-" + name);
  if (!selected) { return; }
  document.querySelectorAll("#settings-tabs [role='tab']").forEach(tab => {
    const active = tab === selected; tab.setAttribute("aria-selected", String(active)); tab.tabIndex = active ? 0 : -1;
    const panel = document.getElementById("settings-panel-" + tab.dataset.settingsTab);
    if (panel) { panel.hidden = !active; }
  });
  const body = document.getElementById("settings-body");
  if (body) { body.scrollTop = 0; }
  if (focus) { selected.focus(); }
  if (name === "appearance" && typeof loadWorkspaceLogo === "function") { loadWorkspaceLogo(); }
  if (name === "ai" || name === "voice") { refreshBudget(); loadKeyStatus(); syncSelectedProviderPanel(providerEl.value, true); }
  if (name === "rag") { syncRagStudioUI(); refreshSearchStatus(); }
  if (name === "privacy") { document.getElementById("compliance-area").textContent = activeKnowledgeArea || ""; runComplianceAudit(); }
  if (name === "desktop" && typeof syncHarnessSettingsUI === "function") { syncHarnessSettingsUI(); }
}
function openSettings(name = "workspace") {
  const searchInp = document.getElementById("settings-search-input");
  if (searchInp && searchInp.value) { searchInp.value = ""; filterSettingsSearch(""); }
  activateSettingsTab(name);
  if (!settingsModal.open) { settingsModal.showModal(); }
  refreshBudget(); loadKeyStatus();
}
function bindSettingsTabs() {
  const tabs = Array.from(document.querySelectorAll("#settings-tabs [role='tab']"));
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => activateSettingsTab(tab.dataset.settingsTab));
    tab.addEventListener("keydown", event => {
      const visible = tabs.filter(el => !el.hidden);
      const idx = visible.indexOf(tab);
      if (idx < 0 || !visible.length) { return; }
      let target;
      if (event.key === "ArrowDown" || event.key === "ArrowRight") { target = visible[(idx + 1) % visible.length]; }
      else if (event.key === "ArrowUp" || event.key === "ArrowLeft") { target = visible[(idx + visible.length - 1) % visible.length]; }
      else if (event.key === "Home") { target = visible[0]; }
      else if (event.key === "End") { target = visible[visible.length - 1]; }
      if (target) { event.preventDefault(); activateSettingsTab(target.dataset.settingsTab, true); }
    });
  });
  const searchInp = document.getElementById("settings-search-input");
  if (searchInp) { searchInp.addEventListener("input", () => filterSettingsSearch(searchInp.value)); }
  document.querySelectorAll("[data-open-settings-tab]").forEach(button => button.addEventListener("click", () => {
    activateSettingsTab(button.dataset.openSettingsTab, true);
  }));
}
"""
