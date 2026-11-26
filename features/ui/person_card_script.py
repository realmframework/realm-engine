"""Client controller for Person Card (faceted user profile, per-agent visibility & transparency preview)."""

PERSON_CARD_SCRIPT: str = r"""
let personCardState = null;
let personAgentVis = {};
const PC_CLASSES = ["warrior", "mage", "cleric", "hunter", "bard"];
let pcOpenPickerIdx = -1;
const pcPickerQuery = {};

async function loadPersonCard() {
  try {
    const res = await fetch("/api/memory/person-card");
    const data = await safeJson(res);
    if (!res.ok || !data || !data.card) { return; }
    personCardState = data.card;
    personAgentVis = data.agent_visibility || {};
    renderPersonCardUI();
    syncAgentEditorPersonRow();
  } catch (_e) {}
}

function syncAgentEditorPersonRow(agentId) {
  const row = document.getElementById("agent-ed-person-row");
  if (!row) { return; }
  const idEl = document.getElementById("agent-ed-id");
  const aid = String(agentId || (idEl && idEl.value) || "").trim();
  const list = aid && Array.isArray(personAgentVis[aid]) ? personAgentVis[aid] : [];
  const names = list.map(function (f) { return f.title + (f.local_only ? " (" + t("pc_local_badge") + ")" : ""); });
  const summary = names.length ? names.join(" · ") : t("pc_ag_row_none");
  row.innerHTML = "<div class='min-w-0 flex-1'><span class='block text-2xs uppercase tracking-wider text-[#738196]'>" + escapeHtml(t("pc_ag_row_lbl")) + "</span>"
    + "<span class='block text-xs text-[#EEF2F8] truncate'>" + escapeHtml(summary) + "</span></div>"
    + "<button type='button' id='agent-ed-person-btn' class='wb-btn wb-btn-sm shrink-0'>" + escapeHtml(t("pc_ag_row_edit")) + "</button>";
  const btn = document.getElementById("agent-ed-person-btn");
  if (btn) {
    btn.addEventListener("click", function () {
      requestAgentEditorExit(() => {
        const modal = document.getElementById("agent-studio-modal");
        if (modal && modal.open) { modal.close(); }
        if (typeof openMemoryHub === "function") { openMemoryHub("person"); }
      });
    });
  }
}

function pcToggleArr(arr, val) {
  const set = new Set(Array.isArray(arr) ? arr : []);
  if (set.has(val)) { set.delete(val); } else { set.add(val); }
  return Array.from(set);
}

function pcRenderAgentListHtml(f, idx, agents) {
  const selAgs = Array.isArray(f.allowed_agent_ids) ? f.allowed_agent_ids : [];
  const q = String(pcPickerQuery[idx] || "").trim().toLowerCase();
  const matched = q ? agents.filter(function (a) { return String(a.name || "").toLowerCase().includes(q) || String(a.id || "").toLowerCase().includes(q); }) : agents;
  const shown = matched.slice(0, 40);
  const rows = shown.map(function (a) {
    const on = selAgs.includes(a.id);
    return "<label class='pc-picker-row'><input type='checkbox' data-pc-ag-chk='" + idx + ":" + escapeHtml(a.id) + "'" + (on ? " checked" : "") + "/><span class='pc-picker-name'>" + escapeHtml(a.name) + "</span></label>";
  }).join("");
  return "<div class='pc-picker-list'>" + rows + "</div>"
    + (matched.length > shown.length ? ("<div class='pc-picker-more'>" + escapeHtml(t("pc_who_more", { shown: shown.length, total: matched.length })) + "</div>") : "");
}

function pcBindAgentChecks(rootEl) {
  if (!rootEl) { return; }
  rootEl.querySelectorAll("[data-pc-ag-chk]").forEach(function (chk) {
    chk.addEventListener("change", function () {
      const parts = (chk.getAttribute("data-pc-ag-chk") || "").split(":");
      const f = personCardState && personCardState.facets[Number(parts[0])];
      if (f) { f.allowed_agent_ids = pcToggleArr(f.allowed_agent_ids, parts[1]); renderPersonCardUI(); }
    });
  });
}

function pcRenderAccessRow(f, idx, agents) {
  if (f.visibility !== "selected") { return ""; }
  const selCls = Array.isArray(f.allowed_classes) ? f.allowed_classes : [];
  const selAgs = Array.isArray(f.allowed_agent_ids) ? f.allowed_agent_ids : [];
  const agMap = new Map(agents.map(function (a) { return [a.id, a]; }));
  const summaryTags = selCls.map(function (c) {
    return "<span class='pc-sum-tag'>" + escapeHtml(typeof realmClassLabel === "function" ? realmClassLabel(c) : c) + "</span>";
  }).concat(selAgs.map(function (id) {
    const a = agMap.get(id);
    return "<span class='pc-sum-tag pc-sum-ag'>" + escapeHtml(a ? a.name : id) + "</span>";
  }));
  const visibleSum = summaryTags.slice(0, 5).join("") + (summaryTags.length > 5 ? ("<span class='pc-sum-more'>+" + (summaryTags.length - 5) + "</span>") : "");
  const isOpen = pcOpenPickerIdx === idx;
  const pickerHtml = isOpen ? (
    "<div class='pc-picker-panel'>"
    + "<div class='pc-picker-sec'><span class='pc-picker-lbl'>" + escapeHtml(t("pc_who_groups")) + "</span><div class='pc-chip-row'>"
    + PC_CLASSES.map(function (c) {
      const on = selCls.includes(c), lbl = typeof realmClassLabel === "function" ? realmClassLabel(c) : c;
      return "<button type='button' data-pc-cls='" + idx + ":" + c + "' class='pc-chip" + (on ? " is-on" : "") + "'>" + escapeHtml(lbl) + "</button>";
    }).join("") + "</div></div>"
    + "<div class='pc-picker-sec'><div class='pc-picker-head'><span class='pc-picker-lbl'>" + escapeHtml(t("pc_who_agents")) + " (" + selAgs.length + "/" + agents.length + ")</span>"
    + "<input type='search' data-pc-search='" + idx + "' value='" + escapeHtml(pcPickerQuery[idx] || "") + "' placeholder='" + escapeHtml(t("pc_who_search_ph")) + "' class='pc-picker-search'/></div>"
    + "<div data-pc-list-wrap='" + idx + "'>" + pcRenderAgentListHtml(f, idx, agents) + "</div>"
    + "</div></div>"
  ) : "";
  return "<div class='pc-access-box'><div class='pc-access-bar'>"
    + "<span class='pc-access-lbl'>" + escapeHtml(t("pc_who_lbl")) + "</span>"
    + "<div class='pc-access-tags'>" + (visibleSum || ("<span class='pc-access-empty'>" + escapeHtml(t("pc_who_none")) + "</span>")) + "</div>"
    + "<button type='button' data-pc-toggle-picker='" + idx + "' aria-expanded='" + String(isOpen) + "' class='wb-btn wb-btn-sm shrink-0'>" + escapeHtml(isOpen ? t("pc_who_done") : t("pc_who_edit")) + "</button>"
    + "</div>" + pickerHtml + "</div>";
}

function renderPersonCardUI() {
  if (!personCardState) { return; }
  const nIn = document.getElementById("pc-display-name"), lIn = document.getElementById("pc-languages"), tIn = document.getElementById("pc-timezone");
  if (nIn && document.activeElement !== nIn) { nIn.value = personCardState.display_name || ""; }
  if (lIn && document.activeElement !== lIn) { lIn.value = personCardState.preferred_languages || ""; }
  if (tIn && document.activeElement !== tIn) { tIn.value = personCardState.timezone_label || ""; }
  const list = document.getElementById("pc-facets-list");
  const agents = (typeof agentTeam !== "undefined" && Array.isArray(agentTeam)) ? agentTeam : [];
  if (list) {
    list.innerHTML = (personCardState.facets || []).map(function (f, idx) {
      const isCustom = f.kind === "custom";
      const visOpts = ["all", "selected", "none"].map(function (v) {
        const lbl = v === "all" ? t("pc_vis_all") : (v === "selected" ? t("pc_vis_sel") : t("pc_vis_none"));
        return "<button type='button' data-pc-vis='" + idx + ":" + v + "' class='pc-chip" + (f.visibility === v ? " is-on" : "") + "'>" + escapeHtml(lbl) + "</button>";
      }).join("");
      const clsChips = pcRenderAccessRow(f, idx, agents);
      const titleEl = isCustom
        ? "<input type='text' data-pc-title='" + idx + "' maxlength='80' value='" + escapeHtml(f.title) + "' placeholder='" + escapeHtml(t("pc_facet_title_ph")) + "' class='wb-input text-xs font-semibold flex-1 min-w-[10rem]'/>"
        : "<span class='mem-card-title'>" + escapeHtml(f.title) + "</span>";
      const rmBtn = isCustom ? ("<button type='button' data-pc-rm='" + idx + "' class='text-2xs text-[#738196] hover:text-[#FCA5A5] px-1.5'>" + escapeHtml(t("pc_remove_facet")) + "</button>") : "";
      const locBadge = f.local_only ? ("<span class='ch-badge ch-badge-ok'>" + escapeHtml(t("pc_local_badge")) + "</span>") : "";
      return "<article class='mem-card' data-pc-facet='" + escapeHtml(f.id) + "'>"
        + "<div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap flex-1 min-w-0'>" + titleEl + locBadge + "</div>"
        + "<div class='flex items-center gap-1.5 shrink-0'>" + visOpts + rmBtn + "</div></div>"
        + "<textarea data-pc-body='" + idx + "' rows='3' maxlength='3000' placeholder='" + escapeHtml(t("pc_facet_body_ph")) + "' class='mem-ta pc-ta'>" + escapeHtml(f.content || "") + "</textarea>"
        + clsChips
        + "<label class='mem-switch-row pt-1'><span class='text-2xs'>" + escapeHtml(t("pc_local_only")) + "</span>"
        + "<input type='checkbox' switch role='switch' data-pc-local='" + idx + "'" + (f.local_only ? " checked" : "") + "/></label></article>";
    }).join("");
    list.querySelectorAll("[data-pc-vis]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const parts = (btn.getAttribute("data-pc-vis") || "").split(":");
        const f = personCardState.facets[Number(parts[0])];
        if (f) { f.visibility = parts[1]; if (parts[1] !== "selected" && pcOpenPickerIdx === Number(parts[0])) { pcOpenPickerIdx = -1; } renderPersonCardUI(); }
      });
    });
    list.querySelectorAll("[data-pc-toggle-picker]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const idx = Number(btn.getAttribute("data-pc-toggle-picker"));
        pcOpenPickerIdx = pcOpenPickerIdx === idx ? -1 : idx;
        renderPersonCardUI();
        if (pcOpenPickerIdx === idx) { const inp = list.querySelector("[data-pc-search='" + idx + "']"); if (inp) { inp.focus({ preventScroll: true }); } }
      });
    });
    list.querySelectorAll("[data-pc-search]").forEach(function (inp) {
      inp.addEventListener("input", function () {
        const idx = Number(inp.getAttribute("data-pc-search"));
        pcPickerQuery[idx] = inp.value;
        const wrap = list.querySelector("[data-pc-list-wrap='" + idx + "']");
        const f = personCardState.facets[idx];
        if (wrap && f) { wrap.innerHTML = pcRenderAgentListHtml(f, idx, agents); pcBindAgentChecks(wrap); }
      });
    });
    list.querySelectorAll("[data-pc-cls]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const parts = (btn.getAttribute("data-pc-cls") || "").split(":");
        const f = personCardState.facets[Number(parts[0])];
        if (f) { f.allowed_classes = pcToggleArr(f.allowed_classes, parts[1]); renderPersonCardUI(); }
      });
    });
    pcBindAgentChecks(list);
    list.querySelectorAll("[data-pc-body]").forEach(function (ta) {
      ta.addEventListener("input", function () {
        const f = personCardState.facets[Number(ta.getAttribute("data-pc-body"))];
        if (f) { f.content = ta.value; }
      });
    });
    list.querySelectorAll("[data-pc-title]").forEach(function (inp) {
      inp.addEventListener("input", function () {
        const f = personCardState.facets[Number(inp.getAttribute("data-pc-title"))];
        if (f) { f.title = inp.value; }
      });
    });
    list.querySelectorAll("[data-pc-local]").forEach(function (chk) {
      chk.addEventListener("change", function () {
        const f = personCardState.facets[Number(chk.getAttribute("data-pc-local"))];
        if (f) { f.local_only = Boolean(chk.checked); renderPersonCardUI(); }
      });
    });
    list.querySelectorAll("[data-pc-rm]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        personCardState.facets.splice(Number(btn.getAttribute("data-pc-rm")), 1);
        renderPersonCardUI();
      });
    });
  }
  const prevSel = document.getElementById("pc-preview-agent");
  if (prevSel && agents.length) {
    const cur = prevSel.value || (agents[0] && agents[0].id) || "saga";
    prevSel.innerHTML = agents.map(function (a) {
      return "<option value='" + escapeHtml(a.id) + "'" + (a.id === cur ? " selected" : "") + ">" + escapeHtml(a.name) + "</option>";
    }).join("");
  }
  refreshPersonCardPreview();
}

async function savePersonCard() {
  if (!personCardState) { return; }
  const nIn = document.getElementById("pc-display-name"), lIn = document.getElementById("pc-languages"), tIn = document.getElementById("pc-timezone");
  personCardState.display_name = nIn ? nIn.value.trim() : "";
  personCardState.preferred_languages = lIn ? lIn.value.trim() : "";
  personCardState.timezone_label = tIn ? tIn.value.trim() : "";
  const st = document.getElementById("mem-status");
  try {
    const res = await fetch("/api/memory/person-card", {
      method: "PUT", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        display_name: personCardState.display_name,
        preferred_languages: personCardState.preferred_languages,
        timezone_label: personCardState.timezone_label,
        facets: personCardState.facets.filter(function (f) { return f.title && f.title.trim(); }),
      }),
    });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Could not save Person Card."); }
    personCardState = data.card; personAgentVis = data.agent_visibility || {};
    renderPersonCardUI(); syncAgentEditorPersonRow();
    if (st) { st.textContent = t("pc_saved"); }
  } catch (err) {
    if (st) { st.textContent = err.message || "Could not save Person Card."; }
  }
}

async function refreshPersonCardPreview() {
  const agSel = document.getElementById("pc-preview-agent"), modeSel = document.getElementById("pc-preview-mode"), box = document.getElementById("pc-preview-box");
  if (!agSel || !box) { return; }
  const aid = agSel.value || "saga", isLocal = !modeSel || modeSel.value !== "cloud";
  try {
    const res = await fetch("/api/memory/person-card/preview?agent_id=" + encodeURIComponent(aid) + "&local=" + (isLocal ? "true" : "false"));
    const d = await safeJson(res);
    if (!res.ok) { return; }
    const withheld = Array.isArray(d.withheld) && d.withheld.length
      ? "<div class='pc-withheld'>" + escapeHtml(t("pc_withheld_lbl")) + " " + escapeHtml(d.withheld.join(", ")) + "</div>"
      : "";
    box.innerHTML = (d.prompt_preview
      ? "<pre class='mem-daily-pre pc-prev-pre'>" + escapeHtml(d.prompt_preview) + "</pre>"
      : "<p class='text-xs text-[#738196] m-0'>" + escapeHtml(t("pc_preview_empty")) + "</p>") + withheld;
  } catch (_e) {}
}

function addCustomPersonFacet() {
  if (!personCardState) { return; }
  if ((personCardState.facets || []).length >= 16) { return; }
  const slug = "custom_" + Date.now().toString(36).slice(-5);
  personCardState.facets.push({
    id: slug, title: "Custom Context", kind: "custom", content: "",
    visibility: "selected", allowed_classes: [], allowed_agent_ids: [], local_only: false, enabled: true,
  });
  renderPersonCardUI();
}

function bindPersonCardUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const saveBtn = document.getElementById("pc-save-btn"), addBtn = document.getElementById("pc-add-facet-btn");
  const prevAg = document.getElementById("pc-preview-agent"), prevMd = document.getElementById("pc-preview-mode");
  if (saveBtn) { saveBtn.addEventListener("click", savePersonCard); }
  if (addBtn) { addBtn.addEventListener("click", addCustomPersonFacet); }
  if (prevAg) { prevAg.addEventListener("change", refreshPersonCardPreview); }
  if (prevMd) { prevMd.addEventListener("change", refreshPersonCardPreview); }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () {
    return { group: "cmd_grp_actions", id: "act-person-card", label: t("mem_t_person"), sub: t("pc_cmd_sub"), kbd: "", run: function () { if (typeof openMemoryHub === "function") { openMemoryHub("person"); } } };
  });
  loadPersonCard();
}
"""
