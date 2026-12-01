"""Accessible Full-Canvas Settings vertical navigation, live search filter & tab lifecycle."""

SETTINGS_SCRIPT: str = r"""
async function checkForAppUpdates() {
  const check = document.getElementById("update-check-btn"), status = document.getElementById("update-status");
  const notes = document.getElementById("update-release-notes"), download = document.getElementById("update-download");
  if (check.getAttribute("aria-disabled") === "true") { return; }
  const version = areaVersion;
  check.setAttribute("aria-disabled", "true");
  download.hidden = true;
  download.removeAttribute("href");
  notes.href = notes.dataset.releasesUrl;
  status.textContent = "";
  check.textContent = t("update_checking");
  try {
    const response = await areaFetch("/api/updates/check", { method: "POST" });
    const result = await safeJson(response);
    if (version !== areaVersion) { status.textContent = ""; return; }
    const state = response.ok && result ? result.status : "unavailable";
    const messages = {
      current: "update_current", available: "update_available", release_only: "update_release_only",
      locked: "update_locked", busy: "update_busy", no_release: "update_no_release", unavailable: "update_unavailable",
    };
    status.textContent = t(messages[state] || "update_unavailable", { version: result?.latest || "" });
    if (response.ok && result?.notes_url) { notes.href = result.notes_url; }
    if (state === "available") {
      download.href = result.download_url;
      download.textContent = t("update_download", { mb: Math.max(1, Math.round(result.size / (1024 * 1024))) });
      download.hidden = false;
    }
  } catch (_error) {
    status.textContent = version === areaVersion ? t("update_unavailable") : "";
  } finally { check.textContent = t("update_check"); check.removeAttribute("aria-disabled"); }
}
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
  if (name === "local-ai") { loadLocalAiStatus(false); }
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
  const notes = document.getElementById("update-release-notes"), download = document.getElementById("update-download");
  notes.dataset.releasesUrl = notes.href;
  document.getElementById("update-check-btn").addEventListener("click", checkForAppUpdates);
  for (const link of [notes, download]) {
    link.addEventListener("click", function (event) {
      event.preventDefault();
      openExternalBrowserUrl(link.href);
    });
  }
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
