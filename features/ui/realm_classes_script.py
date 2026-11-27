"""Client controller for Operating Classes (custom SVG icons, picker, What/Why guide, Duplicate-as-Class & badges)."""

REALM_CLASSES_SCRIPT: str = r"""
let realmClassesCatalog = [];
let agentRosterClassFilter = "";
let realmGuideOpen = false;
let agentEditorCloning = false;
let agentCloneBaseName = "";

const REALM_CLASS_SVGS = {
  warrior: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v5.5c0 4.6 3 7.9 7 9.5 4-1.6 7-4.9 7-9.5V6l-7-3Z"/><path d="m9.2 12.2 1.9 1.9 3.8-4.1"/></svg>',
  mage: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 20 12 12 21 4 12 12 3Z"/><circle cx="12" cy="12" r="2.2"/></svg>',
  hunter: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="6.5"/><circle cx="12" cy="12" r="1.8"/><path d="M12 2.5v3m0 13v3M2.5 12h3m13 0h3"/></svg>',
  cleric: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 12h4.2l2.1-5.5 3.4 11L14.5 12h7"/></svg>',
  bard: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4"/></svg>',
  custom: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7.5" stroke-dasharray="3.2 2.6"/></svg>',
};

function realmClassById(cid) {
  const key = String(cid || "").trim().toLowerCase();
  return realmClassesCatalog.find(function (c) { return c.id === key; }) || null;
}

function realmClassSvg(cid) {
  return REALM_CLASS_SVGS[String(cid || "").trim().toLowerCase()] || REALM_CLASS_SVGS.custom;
}

function realmClassLabel(cid) {
  const spec = realmClassById(cid);
  if (spec) { return spec.name; }
  const k = String(cid || "").trim().toLowerCase();
  return k ? (k.charAt(0).toUpperCase() + k.slice(1)) : "";
}

function realmClassTooltip(cid) {
  const spec = realmClassById(cid);
  return spec ? (spec.name + " — " + spec.archetype + (spec.owes_back ? (" · " + spec.owes_back) : "")) : realmClassLabel(cid);
}

function realmClassBadgeHtml(cid, compact) {
  const key = String(cid || "").trim().toLowerCase();
  if (!key || !REALM_CLASS_SVGS[key] || key === "custom") { return ""; }
  const cls = compact ? "rc-badge is-compact" : "rc-badge";
  return "<span class='" + cls + "' data-rc='" + escapeHtml(key) + "' title='" + escapeHtml(realmClassTooltip(key)) + "'>" + realmClassSvg(key) + "<span>" + escapeHtml(realmClassLabel(key)) + "</span></span>";
}

function realmClassIconHtml(cid) {
  const key = String(cid || "").trim().toLowerCase();
  if (!key || !REALM_CLASS_SVGS[key] || key === "custom") { return ""; }
  return "<span class='rc-icon-inline' data-rc='" + escapeHtml(key) + "' title='" + escapeHtml(realmClassTooltip(key)) + "'>" + realmClassSvg(key) + "</span>";
}

function agentByTurn(turn) {
  if (!turn || typeof agentTeam === "undefined" || !Array.isArray(agentTeam) || !agentTeam.length) { return null; }
  if (turn.agent_id) {
    const byId = agentTeam.find(function (a) { return a.id === turn.agent_id; });
    if (byId) { return byId; }
  }
  if (turn.agent_name) {
    const target = String(turn.agent_name).toLowerCase();
    return agentTeam.find(function (a) { return String(a.name || "").toLowerCase() === target; }) || null;
  }
  return null;
}

function turnAuthorClassBadgeHtml(turn) {
  const ag = agentByTurn(turn);
  return ag && ag.realm_class ? realmClassBadgeHtml(ag.realm_class, true) : "";
}

function openAgentAutonomy(agentId) {
  requestAgentEditorExit(() => {
    const modal = document.getElementById("agent-studio-modal");
    if (modal && modal.open) { modal.close(); }
    if (typeof openProgrammingHub === "function") { openProgrammingHub("autonomy", agentId ? ("agent:" + agentId) : "workspace"); }
  });
}

function agentAutonomyBadgeHtml(agentId) {
  if (typeof autonomyState === "undefined" || !autonomyState || !agentId) { return ""; }
  const ov = autonomyState.agent_ceilings && autonomyState.agent_ceilings[agentId];
  if (!ov) { return ""; }
  const lbl = typeof ceilingDisplayName === "function" ? ceilingDisplayName(ov) : ov;
  const cls = ov === "review_all" ? "is-tier_3" : (ov === "tier_1_3_patched" ? "is-tier_1" : "is-tier_2");
  return "<button type='button' data-agent-aut='" + escapeHtml(agentId) + "' title='" + escapeHtml(t("aut_custom_override")) + "' class='pr-tier " + cls + " cursor-pointer'>" + escapeHtml(lbl) + "</button>";
}

function syncAgentEditorAutonomyRow(agent) {
  const row = document.getElementById("agent-ed-autonomy-row");
  if (!row) { return; }
  const aid = (agent && agent.id) || "";
  const st = typeof autonomyState !== "undefined" ? autonomyState : null;
  const ov = aid && st && st.agent_ceilings ? st.agent_ceilings[aid] : "";
  const eff = ov || (st && st.workspace_ceiling) || "tier_1_2";
  const lbl = typeof ceilingDisplayName === "function" ? ceilingDisplayName(eff) : eff;
  const note = ov ? t("aut_custom_override") : t("aut_ws_inherited");
  row.innerHTML = "<div class='flex items-center gap-2 flex-wrap min-w-0'><span class='text-xs text-[#A0B0C8]'>" + escapeHtml(t("aut_agent_lbl")) + ":</span><span class='pr-tier is-" + (eff === "review_all" ? "tier_3" : (eff === "tier_1_3_patched" ? "tier_1" : "tier_2")) + "'>" + escapeHtml(lbl) + "</span><span class='text-2xs text-[#738196]'>" + escapeHtml(note) + "</span></div>"
    + "<button type='button' id='agent-ed-aut-btn' class='wb-btn wb-btn-sm'>" + escapeHtml(t("aut_manage_tiers")) + "</button>";
  const btn = document.getElementById("agent-ed-aut-btn");
  if (btn) { btn.addEventListener("click", function () { openAgentAutonomy(aid); }); }
}

function fillAgentV2Fields(agent) {
  const mEl = document.getElementById("agent-ed-mode"), rEl = document.getElementById("agent-ed-reach"), oEl = document.getElementById("agent-ed-owes");
  if (mEl) { mEl.value = (agent && agent.mode === "summoned") ? "summoned" : "permanent"; }
  if (rEl) { rEl.checked = Boolean(agent && agent.reach); }
  if (oEl) { oEl.value = (agent && agent.owes_back) || ""; }
  if (typeof renderAgentEditorVerbosity === "function") { renderAgentEditorVerbosity((agent && agent.verbosity) || "raw"); }
  syncAgentEditorAutonomyRow(agent);
  if (typeof syncAgentEditorPersonRow === "function") { syncAgentEditorPersonRow(agent && agent.id); }
}

function readAgentV2Fields() {
  const mEl = document.getElementById("agent-ed-mode"), rEl = document.getElementById("agent-ed-reach"), oEl = document.getElementById("agent-ed-owes"), vEl = document.getElementById("agent-ed-verbosity");
  return {
    mode: (mEl && mEl.value === "summoned") ? "summoned" : "permanent",
    reach: Boolean(rEl && rEl.checked),
    owes_back: (oEl && oEl.value.trim()) || "",
    verbosity: (vEl && vEl.value) || "raw",
  };
}

function duplicateAgentToEditor(agent) {
  if (!agent || typeof openAgentEditor !== "function") { return; }
  openAgentEditor(agent);
  agentEditorCloning = true;
  agentCloneBaseName = String(agent.name || "Agent").replace(/\s*\([^)]+\)\s*$/, "").trim() || agent.name || "Agent";
  const idEl = document.getElementById("agent-edit-id");
  const nameEl = document.getElementById("agent-ed-name");
  const headEl = document.getElementById("agent-editor-heading");
  const rawEl = document.getElementById("agent-ed-raw");
  if (idEl) { idEl.value = ""; }
  if (nameEl) {
    nameEl.value = agentCloneBaseName + " (" + t("agents_copy_suffix") + ")";
    nameEl.dataset.autoDup = "1";
    nameEl.focus();
    if (nameEl.select) { nameEl.select(); }
  }
  if (headEl) { headEl.textContent = t("agents_dup_heading", { name: agent.name }); }
  if (rawEl) { rawEl.dataset.synced = "0"; }
}

function renderRealmClassFilterBar() {
  const bar = document.getElementById("agent-class-filter-bar");
  const guide = document.getElementById("agent-realm-guide");
  if (!bar) { return; }
  const team = typeof agentTeam !== "undefined" && Array.isArray(agentTeam) ? agentTeam : [];
  const counts = {}; let noneCount = 0;
  team.forEach(function (a) { const c = String(a.realm_class || "").trim(); if (c) { counts[c] = (counts[c] || 0) + 1; } else { noneCount += 1; } });
  const pills = [{ id: "", rc: "", label: t("rc_filter_all") + " (" + team.length + ")", svg: "" }].concat(
    realmClassesCatalog.map(function (c) { return { id: c.id, rc: c.id, label: c.name + " (" + (counts[c.id] || 0) + ")", svg: realmClassSvg(c.id) }; })
  );
  if (noneCount > 0 || agentRosterClassFilter === "__none__") {
    pills.push({ id: "__none__", rc: "", label: t("rc_none_name") + " (" + noneCount + ")", svg: realmClassSvg("custom") });
  }
  bar.innerHTML = "<div class='rc-filter-pills' role='group' aria-label='" + escapeHtml(t("rc_filter_aria")) + "'>"
    + pills.map(function (p) {
      const on = agentRosterClassFilter === p.id;
      const rcAttr = p.rc ? (" data-rc='" + escapeHtml(p.rc) + "'") : "";
      return "<button type='button' class='rc-pill'" + rcAttr + " data-rc-filter='" + escapeHtml(p.id) + "' aria-pressed='" + String(on) + "'>" + p.svg + "<span>" + escapeHtml(p.label) + "</span></button>";
    }).join("")
    + "</div><button id='agent-rc-guide-btn' type='button' class='rc-pill' aria-expanded='" + String(realmGuideOpen) + "'>"
    + "<span>" + escapeHtml(t("rc_guide_toggle")) + "</span></button>";
  bar.querySelectorAll("[data-rc-filter]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      agentRosterClassFilter = btn.getAttribute("data-rc-filter") || "";
      renderRealmClassFilterBar();
      if (typeof renderAgentRoster === "function") { renderAgentRoster(); }
    });
  });
  const gBtn = document.getElementById("agent-rc-guide-btn");
  if (gBtn) {
    gBtn.addEventListener("click", function () {
      realmGuideOpen = !realmGuideOpen;
      renderRealmClassFilterBar();
    });
  }
  if (guide) {
    guide.hidden = !realmGuideOpen;
    if (realmGuideOpen && realmClassesCatalog.length) {
      guide.innerHTML = realmClassesCatalog.map(function (c) {
        const uses = (c.best_for || []).slice(0, 3).map(function (u) { return "<span class='rc-chip'>" + escapeHtml(u) + "</span>"; }).join("");
        return "<article class='rc-guide-card'><div class='rc-guide-head' data-rc='" + escapeHtml(c.id) + "'>" + realmClassSvg(c.id) + "<span>" + escapeHtml(c.name) + "</span></div>"
          + "<div class='rc-guide-arch'>" + escapeHtml(c.archetype) + "</div>"
          + "<p class='rc-guide-copy'><strong>" + escapeHtml(t("rc_what_lbl")) + ":</strong> " + escapeHtml(c.what) + "</p>"
          + "<p class='rc-guide-copy'><strong>" + escapeHtml(t("rc_why_lbl")) + ":</strong> " + escapeHtml(c.why) + "</p>"
          + (c.owes_back ? ("<p class='rc-guide-copy'><strong>Owes Back:</strong> " + escapeHtml(c.owes_back) + "</p>") : "")
          + "<div class='rc-detail-chips'>" + uses + "</div></article>";
      }).join("");
    }
  }
}

function applyRealmClassDefaultsToEditor(cid, overwriteAll) {
  const spec = realmClassById(cid);
  if (!spec) { return; }
  const roleEl = document.getElementById("agent-ed-role");
  const tagEl = document.getElementById("agent-ed-tagline");
  const palEl = document.getElementById("agent-ed-palette");
  const tmpEl = document.getElementById("agent-ed-temp");
  const insEl = document.getElementById("agent-ed-instructions");
  const owesEl = document.getElementById("agent-ed-owes");
  const isStarterBlank = function (txt) {
    const clean = String(txt || "").trim();
    return !clean || clean === "## Analytical Lens\n\n\n## Signature Moves\n- \n\n## Communication Style\n\n\n## Boundaries\nNever"
      || realmClassesCatalog.some(function (c) { return String(c.starter_instructions || "").trim() === clean; });
  };
  const isDefaultRole = function (v) { return !v || realmClassesCatalog.some(function (c) { return c.default_role === v; }); };
  const isDefaultTag = function (v) { return !v || realmClassesCatalog.some(function (c) { return c.default_tagline === v; }); };
  const isBrandNew = !document.getElementById("agent-edit-id").value && !agentEditorCloning;
  if (roleEl && (overwriteAll || isDefaultRole(roleEl.value.trim()))) { roleEl.value = spec.default_role; }
  if (tagEl && (overwriteAll || isDefaultTag(tagEl.value.trim()))) { tagEl.value = spec.default_tagline; }
  if (palEl && (overwriteAll || isBrandNew)) { palEl.value = spec.default_palette || "realm"; }
  if (tmpEl && (overwriteAll || isBrandNew)) { tmpEl.value = String(spec.default_temperature ?? 0.2); }
  if (insEl && (overwriteAll || isStarterBlank(insEl.value))) { insEl.value = spec.starter_instructions; }
  if (owesEl && (overwriteAll || !owesEl.value.trim())) { owesEl.value = spec.owes_back || ""; }
  const rawEl = document.getElementById("agent-ed-raw");
  if (rawEl) { rawEl.dataset.synced = "0"; }
}

function renderRealmClassDetail(cid) {
  const box = document.getElementById("agent-class-detail"), disclosure = document.getElementById("agent-class-info");
  if (!box) { return; }
  const spec = realmClassById(cid);
  if (disclosure) { disclosure.hidden = !spec; }
  if (!spec) { box.hidden = true; box.replaceChildren(); return; }
  box.hidden = false;
  box.setAttribute("data-rc", spec.id);
  const bestFor = (spec.best_for || []).map(function (b) { return "<span class='rc-chip'>" + escapeHtml(b) + "</span>"; }).join("");
  const strengths = (spec.strengths || []).map(function (s) { return "<span class='rc-chip'>" + escapeHtml(s) + "</span>"; }).join("");
  box.innerHTML = "<div class='rc-detail-top'><div class='flex items-center gap-2 flex-wrap'>" + realmClassBadgeHtml(spec.id)
    + "<span class='text-xs font-medium text-[#EEF2F8]'>" + escapeHtml(spec.archetype) + "</span></div>"
    + "<button id='agent-apply-class-btn' type='button' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rc_apply_defaults")) + "</button></div>"
    + "<p class='rc-detail-row'><strong>" + escapeHtml(t("rc_what_lbl")) + ":</strong> " + escapeHtml(spec.what) + "</p>"
    + "<p class='rc-detail-row'><strong>" + escapeHtml(t("rc_why_lbl")) + ":</strong> " + escapeHtml(spec.why) + "</p>"
    + (spec.owes_back ? ("<p class='rc-detail-row'><strong>Owes Back:</strong> " + escapeHtml(spec.owes_back) + "</p>") : "")
    + "<div class='rc-detail-chips'><span class='text-2xs font-mono uppercase tracking-wider text-[#738196] self-center mr-1'>" + escapeHtml(t("rc_best_for_lbl")) + ":</span>" + bestFor + "</div>"
    + (strengths ? ("<div class='rc-detail-chips'>" + strengths + "</div>") : "");
  const appBtn = document.getElementById("agent-apply-class-btn");
  if (appBtn) {
    appBtn.addEventListener("click", function () {
      applyRealmClassDefaultsToEditor(spec.id, true);
      if (typeof showToast === "function") { showToast(t("rc_applied_toast", { name: spec.name }), 2200); }
    });
  }
}

function renderRealmClassPicker(selectedId) {
  const grid = document.getElementById("agent-class-picker");
  const hiddenInput = document.getElementById("agent-ed-class");
  const current = String(selectedId || "").trim().toLowerCase();
  if (hiddenInput) { hiddenInput.value = current; }
  if (!grid) { return; }
  const choices = realmClassesCatalog.map(function (c) {
    return { id: c.id, name: c.name };
  }).concat([{ id: "", name: t("rc_none_name") }]);
  grid.innerHTML = choices.map(function (c) {
    const sel = c.id === current;
    const rcAttr = c.id ? (" data-rc='" + escapeHtml(c.id) + "'") : "";
    return "<button type='button' class='rc-pick-card'" + rcAttr + " data-rc-pick='" + escapeHtml(c.id) + "' aria-pressed='" + String(sel) + "'>"
      + "<span class='rc-pick-top'>" + realmClassSvg(c.id || "custom") + "<span>" + escapeHtml(c.name) + "</span></span></button>";
  }).join("");
  grid.querySelectorAll("[data-rc-pick]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const next = btn.getAttribute("data-rc-pick") || "";
      renderRealmClassPicker(next);
      Array.from(grid.querySelectorAll("[data-rc-pick]")).find(button => button.dataset.rcPick === next)?.focus();
      if (agentEditorCloning) {
        const nameEl = document.getElementById("agent-ed-name");
        if (nameEl && nameEl.dataset.autoDup === "1" && agentCloneBaseName) {
          const suffix = next ? realmClassLabel(next) : t("rc_none_name");
          nameEl.value = (agentCloneBaseName + " (" + suffix + ")").slice(0, 40);
        }
      } else if (next && !document.getElementById("agent-edit-id").value) {
        applyRealmClassDefaultsToEditor(next, false);
      }
      const rawEl = document.getElementById("agent-ed-raw");
      if (rawEl) { rawEl.dataset.synced = "0"; }
      hiddenInput?.dispatchEvent(new Event("change", { bubbles: true }));
    });
  });
  renderRealmClassDetail(current);
}

function bindRealmClassesUX() {
  renderRealmClassFilterBar();
  renderRealmClassPicker("");
  const nameEl = document.getElementById("agent-ed-name");
  if (nameEl) { nameEl.addEventListener("input", function () { nameEl.dataset.autoDup = "0"; }); }
}
"""
