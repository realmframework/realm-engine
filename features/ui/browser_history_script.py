"""Shared recent-visit controls for the Browser Pilot start page and popover."""

BROWSER_HISTORY_SCRIPT: str = r"""
let bpHistoryPending = false;
const BP_HISTORY_REMOVE_ICON = "<svg aria-hidden='true' width='14' height='14' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round'><path d='m6 6 12 12M18 6 6 18'/></svg>";

function renderBrowserHistory(history) {
  const home = document.getElementById("bp-home-hist-wrap");
  if (home) { home.hidden = !history.length; }
  document.querySelectorAll("[data-bp-clear-history]").forEach(function (btn) { btn.hidden = !history.length; });
  for (const id of ["bp-home-hist", "bp-hist-list"]) {
    const list = document.getElementById(id);
    if (!list) { continue; }
    const launch = id === "bp-home-hist";
    const rows = history.slice(0, launch ? 6 : 60);
    list.innerHTML = rows.length ? rows.map(function (visit) {
      const url = escapeHtml(visit.url), title = escapeHtml(visit.title || visit.url);
      const label = escapeHtml(t("bp_hist_remove", { title: visit.title || visit.url }));
      const link = launch ? (BP_TAB_GLOBE + "<span>" + title + "</span>") : title;
      return "<div class='bp-side-item'><button type='button' class='" + (launch ? "bp-launch-row" : "bp-side-link") + "' title='" + url + "' data-bp-visit>" + link + "</button>"
        + "<button type='button' class='wb-icon-btn bp-history-remove' title='" + label + "' aria-label='" + label + "' data-bp-remove-visit>" + BP_HISTORY_REMOVE_ICON + "</button></div>";
    }).join("") : "<span class='bp-pop-head'>" + escapeHtml(t("bp_hist_empty")) + "</span>";
    list.querySelectorAll("[data-bp-visit]").forEach(function (btn, index) {
      btn.addEventListener("click", function () { closeBpBookmarksPop(); browserNavigate(rows[index].url, true); });
    });
    list.querySelectorAll("[data-bp-remove-visit]").forEach(function (btn, index) {
      btn.addEventListener("click", function () { updateBrowserHistory(rows[index].url, list, index); });
    });
  }
}

async function updateBrowserHistory(url, list, index) {
  if (bpHistoryPending || areaSwitching) { return; }
  const version = areaVersion;
  bpHistoryPending = true;
  try {
    if (url === null && !await confirmDeletion(t("bp_hist_clear") + "?", t("bp_hist_confirm"), t("bp_hist_clear"))) { return; }
    if (version !== areaVersion || areaSwitching) { return; }
    const response = url === null
      ? await areaFetch("/api/browser/history", { method: "DELETE" })
      : await areaFetch("/api/browser/history/remove", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: url }) });
    const history = await safeJson(response);
    if (version !== areaVersion) { return; }
    if (!response.ok || !Array.isArray(history)) { throw new Error("History could not be changed."); }
    if (browserOverview) { browserOverview.history = history; }
    renderBrowserHistory(history);
    const msg = t(url === null ? "bp_hist_cleared" : "bp_hist_removed");
    setBrowserStatus(msg);
    if (typeof showToast === "function") { showToast(msg); }
    if (list) {
      const buttons = list.querySelectorAll("[data-bp-remove-visit]");
      const next = buttons[Math.min(index, buttons.length - 1)] || document.getElementById(list.id === "bp-home-hist" ? "bp-home-url" : "bp-bm-menu-btn");
      if (next) { next.focus({ preventScroll: true }); }
    }
  } catch (_error) {
    if (version === areaVersion) { setBrowserStatus(t("bp_hist_error")); showToast(t("bp_hist_error")); }
  } finally { bpHistoryPending = false; }
}

function bindBrowserHistory() {
  document.querySelectorAll("[data-bp-clear-history]").forEach(function (btn) {
    btn.addEventListener("click", function () { updateBrowserHistory(null); });
  });
}
"""
