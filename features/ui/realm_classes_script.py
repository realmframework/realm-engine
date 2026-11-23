"""Client controller for the REALM 5-Class Agent Framework (Picker, What/Why Guide & Roster Filter)."""

REALM_CLASSES_SCRIPT: str = r"""
let realmClassesCatalog = [];
let agentRosterClassFilter = "";
let realmGuideOpen = false;

const REALM_CLASS_SVGS = {
  warrior: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 6v6c0 4.6 3 7.8 7 9 4-1.2 7-4.4 7-9V6l-7-3Z"/><path d="m9.5 12.2 1.8 1.8 3.6-4"/></svg>',
  mage: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 14.4 9.6 21 12l-6.6 2.4L12 21l-2.4-6.6L3 12l6.6-2.4Z"/></svg>',
  cleric: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20s-7-4.4-7-10a4.2 4.2 0 0 1 7-3.1A4.2 4.2 0 0 1 19 10c0 5.6-7 10-7 10Z"/><path d="M12 8.5v5M9.5 11h5"/></svg>',
  hunter: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>',
  bard: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="M4 15v-3a8 8 0 0 1 16 0v3"/><path d="M9 18V9m6 9v-6m-3 9V6"/></svg>',
  custom: '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8"/><path d="M9 12h6M12 9v6"/></svg>',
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

function realmClassBadgeHtml(cid) {
  const key = String(cid || "").trim().toLowerCase();
  if (!key || !REALM_CLASS_SVGS[key]) { return ""; }
  const spec = realmClassById(key);
  const title = spec ? (spec.name + " — " + spec.archetype) : realmClassLabel(key);
  return "<span class='rc-badge' title='" + escapeHtml(title) + "'>" + realmClassSvg(key) + "<span>" + escapeHtml(realmClassLabel(key)) + "</span></span>";
}

function renderRealmClassFilterBar() {
  const bar = document.getElementById("agent-class-filter-bar");
  const guide = document.getElementById("agent-realm-guide");
  if (!bar) { return; }
  const team = typeof agentTeam !== "undefined" && Array.isArray(agentTeam) ? agentTeam : [];
  const counts = {};
  team.forEach(function (a) { const c = String(a.realm_class || ""); if (c) { counts[c] = (counts[c] || 0) + 1; } });
  const pills = [{ id: "", label: t("rc_filter_all") + " (" + team.length + ")", svg: "" }].concat(
    realmClassesCatalog.map(function (c) { return { id: c.id, label: c.name + " (" + (counts[c.id] || 0) + ")", svg: realmClassSvg(c.id) }; })
  );
  bar.innerHTML = "<div class='rc-filter-pills' role='group' aria-label='" + escapeHtml(t("rc_filter_aria")) + "'>"
    + pills.map(function (p) {
      const on = agentRosterClassFilter === p.id;
      return "<button type='button' class='rc-pill' data-rc-filter='" + escapeHtml(p.id) + "' aria-pressed='" + String(on) + "'>" + p.svg + "<span>" + escapeHtml(p.label) + "</span></button>";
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
        return "<article class='rc-guide-card'><div class='rc-guide-head'>" + realmClassSvg(c.id) + "<span>" + escapeHtml(c.name) + "</span></div>"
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
  const isStarterBlank = function (txt) {
    const clean = String(txt || "").trim();
    return !clean || clean === "## Analytical Lens\n\n\n## Signature Moves\n- \n\n## Communication Style\n\n\n## Boundaries\nNever"
      || realmClassesCatalog.some(function (c) { return String(c.starter_instructions || "").trim() === clean; });
  };
  const isDefaultRole = function (v) { return !v || realmClassesCatalog.some(function (c) { return c.default_role === v; }); };
  const isDefaultTag = function (v) { return !v || realmClassesCatalog.some(function (c) { return c.default_tagline === v; }); };
  if (roleEl && (overwriteAll || isDefaultRole(roleEl.value.trim()))) { roleEl.value = spec.default_role; }
  if (tagEl && (overwriteAll || isDefaultTag(tagEl.value.trim()))) { tagEl.value = spec.default_tagline; }
  if (palEl && (overwriteAll || !document.getElementById("agent-edit-id").value)) { palEl.value = spec.default_palette || "realm"; }
  if (tmpEl && (overwriteAll || !document.getElementById("agent-edit-id").value)) { tmpEl.value = String(spec.default_temperature ?? 0.2); }
  if (insEl && (overwriteAll || isStarterBlank(insEl.value))) { insEl.value = spec.starter_instructions; }
  const rawEl = document.getElementById("agent-ed-raw");
  if (rawEl) { rawEl.dataset.synced = "0"; }
}

function renderRealmClassDetail(cid) {
  const box = document.getElementById("agent-class-detail");
  if (!box) { return; }
  const spec = realmClassById(cid);
  if (!spec) { box.hidden = true; box.replaceChildren(); return; }
  box.hidden = false;
  const bestFor = (spec.best_for || []).map(function (b) { return "<span class='rc-chip'>" + escapeHtml(b) + "</span>"; }).join("");
  const strengths = (spec.strengths || []).map(function (s) { return "<span class='rc-badge'>" + escapeHtml(s) + "</span>"; }).join("");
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
    return { id: c.id, name: c.name, sub: c.archetype.split(",")[0] };
  }).concat([{ id: "", name: t("rc_none_name"), sub: t("rc_none_sub") }]);
  grid.innerHTML = choices.map(function (c) {
    const sel = c.id === current;
    return "<button type='button' class='rc-pick-card' data-rc-pick='" + escapeHtml(c.id) + "' aria-pressed='" + String(sel) + "'>"
      + "<span class='rc-pick-top'>" + realmClassSvg(c.id || "custom") + "<span>" + escapeHtml(c.name) + "</span></span>"
      + "<span class='rc-pick-sub'>" + escapeHtml(c.sub) + "</span></button>";
  }).join("");
  grid.querySelectorAll("[data-rc-pick]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const next = btn.getAttribute("data-rc-pick") || "";
      renderRealmClassPicker(next);
      if (next && !document.getElementById("agent-edit-id").value) { applyRealmClassDefaultsToEditor(next, false); }
      const rawEl = document.getElementById("agent-ed-raw");
      if (rawEl) { rawEl.dataset.synced = "0"; }
    });
  });
  renderRealmClassDetail(current);
}

function bindRealmClassesUX() {
  renderRealmClassFilterBar();
  renderRealmClassPicker("");
}
"""
