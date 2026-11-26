"""True-DRY controller turning Settings & Studios into non-modal Full-Canvas Workspace Pages."""

WORKSPACE_SURFACE_SCRIPT: str = r"""
const CANVAS_SURFACE_RAIL_MAP = {
  "settings-modal": "open-settings-btn",
  "modules-modal": "rail-modules-btn",
  "memory-modal": "rail-memory-btn",
  "forge-modal": "rail-forge-btn",
  "health-modal": "rail-health-btn",
  "req-modal": "rail-req-btn",
  "seo-modal": "rail-seo-btn",
  "prog-modal": "rail-prog-btn",
  "channels-modal": "rail-channels-btn",
  "social-modal": "rail-social-btn",
  "finance-modal": "rail-finance-btn",
  "agent-studio-modal": "rail-studio-btn",
  "format-studio-modal": "rail-studio-btn",
  "guide-modal": "open-guide-btn",
  "study-modal": "",
  "briefing-modal": "",
  "cross-examine-modal": "",
  "gap-analysis-modal": "",
};

const CANVAS_BACK_SVG = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5m6-6-6 6 6 6"/></svg>';

function syncCanvasRailHighlight() {
  Object.values(CANVAS_SURFACE_RAIL_MAP).forEach(function (rid) {
    if (!rid) { return; }
    const b = document.getElementById(rid);
    if (b) { b.classList.remove("is-active"); }
  });
  const openPage = document.querySelector("dialog.is-canvas-page[open]");
  document.body.classList.toggle("has-canvas-page", Boolean(openPage));
  if (!openPage) { return; }
  const railId = CANVAS_SURFACE_RAIL_MAP[openPage.id];
  if (railId) {
    const btn = document.getElementById(railId);
    if (btn) { btn.classList.add("is-active"); }
  }
}

function closeCanvasSurface(dlg) {
  if (dlg.id === "agent-studio-modal") { return requestSafeCloseDialog(dlg); }
  dlg.close();
}

function closeAllCanvasSurfaces(exceptId, onClosed) {
  const closeSurfaces = () => {
    document.querySelectorAll("dialog.is-canvas-page[open]").forEach(function (dlg) {
      if (dlg.id !== exceptId) { dlg.close(); }
    });
    syncCanvasRailHighlight();
    onClosed?.();
  };
  if (exceptId !== "agent-studio-modal") { return requestAgentEditorExit(closeSurfaces); }
  closeSurfaces();
  return true;
}

function openCanvasSurface(dlg) {
  if (!dlg) { return; }
  return closeAllCanvasSurfaces(dlg.id, () => {
    if (!dlg.open) {
      if (typeof HTMLDialogElement !== "undefined" && HTMLDialogElement.prototype.show) {
        HTMLDialogElement.prototype.show.call(dlg);
      } else {
        dlg.setAttribute("open", "");
      }
    }
    syncCanvasRailHighlight();
    const focusTarget = dlg.querySelector("[autofocus], h1, h2, input, button");
    if (focusTarget && typeof focusTarget.focus === "function") {
      try { focusTarget.focus({ preventScroll: true }); } catch (_e) {}
    }
  });
}

function injectCanvasBackButton(dlg) {
  if (!dlg || dlg.id === "settings-modal" || dlg.querySelector(".canvas-head-back")) { return; }
  const head = dlg.querySelector(":scope > .mem-head, :scope > .mod-head, :scope > div:first-child");
  if (!head) { return; }
  const lead = head.firstElementChild;
  if (!lead) { return; }
  const btn = document.createElement("button");
  btn.type = "button";
  btn.className = "canvas-head-back";
  btn.setAttribute("aria-label", "Back to workspace");
  btn.innerHTML = CANVAS_BACK_SVG + "<span>" + escapeHtml(typeof t === "function" ? t("canvas_back") : "Back") + "</span>";
  btn.addEventListener("click", function () { closeCanvasSurface(dlg); });
  if (head.matches(".mem-head, .mod-head")) { lead.insertBefore(btn, lead.firstChild); }
  else {
    const grp = document.createElement("div");
    grp.className = "flex items-center gap-3 min-w-0";
    head.insertBefore(grp, lead);
    grp.appendChild(btn);
    grp.appendChild(lead);
  }
}

const CANVAS_KEEP_DRAWER_IDS = new Set([
  "agent-studio-modal", "format-studio-modal",
  "guide-modal", "study-modal", "briefing-modal", "cross-examine-modal", "gap-analysis-modal",
]);

function bindWorkspaceSurfacesUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  Object.keys(CANVAS_SURFACE_RAIL_MAP).forEach(function (id) {
    const dlg = document.getElementById(id);
    if (!dlg) { return; }
    dlg.classList.add("is-canvas-page");
    if (CANVAS_KEEP_DRAWER_IDS.has(id)) { dlg.classList.add("keeps-drawer"); }
    dlg.removeAttribute("closedby");
    injectCanvasBackButton(dlg);
    dlg.showModal = function () { return openCanvasSurface(dlg); };
    dlg.addEventListener("close", syncCanvasRailHighlight);
  });

  document.querySelectorAll("[data-rail-section]").forEach(function (btn) {
    btn.addEventListener("click", function (event) {
      if (agentEditorBlocksExit()) {
        event.preventDefault();
        event.stopImmediatePropagation();
        requestAgentEditorExit(() => btn.click());
        return;
      }
      const hadOpen = Boolean(document.querySelector("dialog.is-canvas-page[open]"));
      closeAllCanvasSurfaces();
      if (hadOpen) {
        window._realmClosedCanvasOnRail = true;
        setTimeout(function () { window._realmClosedCanvasOnRail = false; }, 0);
      }
    }, true);
  });

  Object.entries(CANVAS_SURFACE_RAIL_MAP).forEach(function (entry) {
    const dlgId = entry[0], railId = entry[1];
    if (!railId || dlgId === "agent-studio-modal" || dlgId === "format-studio-modal") { return; }
    const btn = document.getElementById(railId);
    const dlg = document.getElementById(dlgId);
    if (!btn || !dlg) { return; }
    btn.addEventListener("click", function (e) {
      if (dlg.open) {
        e.preventDefault();
        e.stopImmediatePropagation();
        dlg.close();
      }
    }, true);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") { return; }
    if (document.querySelector("dialog:modal")) { return; }
    const openPage = document.querySelector("dialog.is-canvas-page[open]");
    if (openPage) {
      e.preventDefault();
      closeCanvasSurface(openPage);
    }
  });
}
"""
