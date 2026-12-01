"""Workflow Studio responsive workspace layout and on-demand controls."""

WORKFLOW_LAYOUT_SCRIPT: str = r"""
let wfPanelWorkflowId = "";
const WF_PANEL_LABELS = { inspect: "wf_tab_inspect", runs: "wf_tab_runs", settings: "wf_workflow_settings" };

function setWorkflowSideTab(tab, focus = false) {
  const old = wfSideTab, title = document.getElementById("wf-side-title");
  wfSideTab = tab;
  document.getElementById("wf-side-panel").hidden = !tab;
  document.getElementById("wf-workspace-grid").classList.toggle("has-panel", Boolean(tab));
  document.querySelectorAll("[data-wf-side]").forEach(function (b) {
    const kind = b.dataset.wfSide;
    b.setAttribute("aria-expanded", String(kind === tab));
    document.getElementById("wf-panel-" + kind).hidden = kind !== tab;
  });
  if (tab) {
    title.dataset.i18n = WF_PANEL_LABELS[tab];
    title.textContent = t(title.dataset.i18n);
    if (old !== tab) { document.getElementById("wf-side-body").scrollTop = 0; }
    if (focus) { title.focus({ preventScroll: true }); }
  } else if (focus && old) {
    document.querySelector("[data-wf-side='" + old + "']")?.focus({ preventScroll: true });
  }
}

function openWorkflowStep(id, focus = false) {
  wfSelectedNodeId = id;
  setWorkflowSideTab("inspect", focus);
  renderWorkflowsView();
}

function openWorkflowStepPicker() {
  const modal = document.getElementById("wf-add-modal"), picker = document.getElementById("wf-step-picker");
  if (!activeWorkflow() || modal.open) { return; }
  picker.replaceChildren(...Object.entries(WF_KIND_KEYS).filter(([kind]) => kind !== "trigger").map(([kind, label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "wb-btn";
    button.textContent = t(label);
    button.autofocus = kind === "vault_search";
    button.addEventListener("click", () => {
      modal.close();
      if (wfAddStepNode(kind)) { document.getElementById("wfi-label")?.focus(); }
    });
    return button;
  }));
  modal.showModal();
}

function bindWorkflowLayout() {
  bindAnchoredPopover("wf-more-menu", "wf-more-btn", { align: "right" });
  for (const id of ["wf-new-btn", "wf-templates-btn"]) {
    document.getElementById(id).addEventListener("click", () => safeHidePopover(document.getElementById("wf-more-menu")));
  }
  document.getElementById("wf-add-node-btn").addEventListener("click", openWorkflowStepPicker);
  document.getElementById("wf-side-close").addEventListener("click", () => setWorkflowSideTab("", true));
  document.querySelectorAll("[data-wf-side]").forEach(button => {
    button.addEventListener("click", () => {
      const tab = button.dataset.wfSide;
      setWorkflowSideTab(tab === wfSideTab ? "" : tab, tab !== wfSideTab);
    });
  });
  const viewport = document.getElementById("wf-canvas-viewport");
  let previousWidth = 0, previousHeight = 0;
  new ResizeObserver(function () {
    if (!wfViewOpen || wfViewMode !== "canvas") { return; }
    const width = viewport.clientWidth, height = viewport.clientHeight;
    if (!width || !height) { return; }
    if (wfAutoFit) { wfFitCanvas(activeWorkflow()); }
    else if (previousWidth) {
      wfPanX += (width - previousWidth) * 0.5;
      wfPanY += (height - previousHeight) * 0.5;
      wfApplyCanvasTransform();
    }
    previousWidth = width;
    previousHeight = height;
  }).observe(viewport);
}
function renderWorkflowsView() {
  const wfs = wfState.workflows || [], wf = activeWorkflow(), hasWf = Boolean(wf);
  const sel = document.getElementById("wf-select"), empty = document.getElementById("wf-empty-banner");
  const grid = document.getElementById("wf-workspace-grid"), tb = document.getElementById("wf-toolbar");
  const pill = document.getElementById("wf-trigger-pill");
  const running = Boolean(wfActiveRunId);
  if (sel) {
    sel.hidden = !hasWf;
    sel.innerHTML = hasWf ? wfs.map(function (w) { return "<option value='" + escapeHtml(w.id) + "'" + (w.id === wf.id ? " selected" : "") + ">" + escapeHtml(w.name) + "</option>"; }).join("") : "";
    sel.disabled = !hasWf;
  }
  if (pill) { pill.hidden = !hasWf; }
  document.getElementById("wf-empty-title").classList.toggle("visually-hidden", hasWf);
  document.getElementById("wf-more-btn").hidden = !hasWf;
  document.getElementById("wf-save-btn").hidden = !hasWf;
  document.getElementById("wf-run-btn").hidden = !hasWf || running;
  document.getElementById("wf-stop-btn").hidden = !running;
  if (wfPanelWorkflowId !== (wf?.id || "")) {
    wfPanelWorkflowId = wf?.id || "";
    setWorkflowSideTab("");
  }
  if (empty) { empty.hidden = hasWf; }
  if (grid) { grid.hidden = !hasWf; }
  if (tb) { tb.hidden = !hasWf; }
  if (!wf) { if (typeof updateTopbarContext === "function") { updateTopbarContext(); } return; }
  if (pill) { pill.textContent = t(WF_TRIG_KEYS[wf.trigger_kind] || "wf_trig_manual"); }
  if (!wf.nodes.some(function (n) { return n.id === wfSelectedNodeId; })) {
    const preferred = wf.nodes.find(function (n) { return n.kind !== "trigger"; }) || wf.nodes[0];
    wfSelectedNodeId = preferred ? preferred.id : "";
  }
  const nameIn = document.getElementById("wf-name-in"), trigSel = document.getElementById("wf-trig-sel");
  const schIn = document.getElementById("wf-sched-mins"), schWrap = document.getElementById("wf-sched-wrap");
  if (nameIn && !nameIn.matches(":focus")) { nameIn.value = wf.name || ""; }
  if (trigSel) { trigSel.value = wf.trigger_kind || "manual"; }
  if (schWrap) { schWrap.hidden = wf.trigger_kind !== "schedule"; }
  if (typeof syncWorkflowCalendarUI === "function") { syncWorkflowCalendarUI(wf); }
  if (schIn && !schIn.matches(":focus")) { schIn.value = String(wf.schedule_minutes || 60); }
  renderWorkflowCanvas(wf);
  if (typeof renderWorkflowInspector === "function") { renderWorkflowInspector(wf); }
  if (typeof renderWorkflowRuns === "function") { renderWorkflowRuns(); }
  if (typeof updateTopbarContext === "function") { updateTopbarContext(); }
}
"""
