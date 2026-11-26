"""Multi-tab strip, geometry-aware native WKWebView occlusion & tab API helpers for Built-In Browser."""

BROWSER_TABS_SCRIPT: str = r"""
const BP_TAB_GLOBE = "<svg aria-hidden='true' width='13' height='13' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.65'><circle cx='12' cy='12' r='9'/><path d='M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18'/></svg>";
const BP_TAB_PRIV = "<svg aria-hidden='true' width='13' height='13' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7'><path d='M12 3 4 7v5c0 5 3.4 8.6 8 10 4.6-1.4 8-5 8-10V7l-8-4Z'/><path d='M9.5 12.5a2.5 2.5 0 0 1 5 0'/></svg>";

function bpRectsOverlap(a, b) {
  if (!a || !b || a.width <= 0 || a.height <= 0 || b.width <= 0 || b.height <= 0) { return false; }
  return !(a.right <= b.left - 2 || a.left >= b.right + 2 || a.bottom <= b.top - 2 || a.top >= b.bottom + 2);
}

function isBrowserStageObscured(stageRect) {
  if (document.body && document.body.classList.contains("is-resizing-panes")) { return true; }
  if (document.querySelector("dialog[open]")) { return true; }
  if (typeof isPopoverOpen !== "function") { return false; }
  return Array.from(document.querySelectorAll("[popover]")).some(function (el) {
    if (!isPopoverOpen(el)) { return false; }
    return !stageRect || bpRectsOverlap(el.getBoundingClientRect(), stageRect);
  });
}

function syncNativeBrowserBounds(force) {
  if (!browserOverview || !browserOverview.native_mode) { return; }
  const pane = document.getElementById("browser-modal"), stage = document.querySelector("#browser-modal .bp-stage");
  const rect = stage ? stage.getBoundingClientRect() : null;
  const scheme = document.documentElement.dataset.theme === "light" ? "light" : "dark";
  const show = Boolean(browserOverview.running && pane && !pane.hidden && rect && rect.width >= 120 && rect.height >= 120 && !isBrowserStageObscured(rect));
  const x = rect ? Math.max(0, Math.round(rect.left)) : 0, y = rect ? Math.max(0, Math.round(rect.top)) : 0;
  const w = rect ? Math.max(0, Math.round(rect.width)) : 0, h = rect ? Math.max(0, Math.round(rect.height)) : 0;
  const key = (show ? "1:" : "0:") + x + "," + y + "," + w + "," + h + ":" + scheme;
  if (!force && key === bpLastNativeKey) { return; }
  bpLastNativeKey = key;
  const toast = document.getElementById("upload-toast");
  if (toast && !toast.classList.contains("hidden") && typeof positionToastSafely === "function") { positionToastSafely(toast); }
  fetch("/api/browser/native-bounds", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ visible: show, x: x, y: y, width: w, height: h, color_scheme: scheme }) }).catch(function () {});
}

function renderBpTabs(ov) {
  const strip = document.getElementById("bp-tablist");
  if (!strip || !ov) { return; }
  const tabs = Array.isArray(ov.tabs) && ov.tabs.length ? ov.tabs : [{ id: ov.active_tab_id || "bt_1", url: ov.url || "", title: ov.title || "", running: Boolean(ov.running) }];
  const actId = ov.active_tab_id || tabs[0].id;
  strip.innerHTML = tabs.map(function (tb) {
    const active = tb.id === actId, priv = Boolean(tb.private);
    const lbl = (tb.running && (tb.title || tb.url)) ? (tb.title || tb.url) : (priv ? "Private Tab" : t("bp_new_tab"));
    const dot = tb.running ? "<span class='bp-live-dot' aria-hidden='true'></span>" : "";
    const xBtn = (tabs.length > 1 || tb.running)
      ? ("<span class='bp-tab-x' role='button' data-bp-tab-close='" + escapeHtml(tb.id) + "' aria-label='Close browser tab' title='Close tab'>✕</span>") : "";
    return "<button type='button' role='tab' aria-selected='" + String(active) + "' data-bp-tab='" + escapeHtml(tb.id) + "' title='" + escapeHtml((priv ? "[Private] " : "") + (tb.url || lbl)) + "' class='bp-tab-chip" + (active ? " is-active" : "") + (priv ? " is-private" : "") + "'>"
      + "<span class='bp-tab-ico'>" + (priv ? BP_TAB_PRIV : BP_TAB_GLOBE) + "</span><span class='bp-tab-title'>" + escapeHtml(lbl) + "</span>" + dot + xBtn + "</button>";
  }).join("");
  strip.querySelectorAll("[data-bp-tab]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      const x = e.target.closest("[data-bp-tab-close]");
      if (x) { e.stopPropagation(); browserCloseTab(x.getAttribute("data-bp-tab-close") || ""); return; }
      const tid = btn.getAttribute("data-bp-tab") || "";
      if (tid && tid !== (browserOverview && browserOverview.active_tab_id)) { browserSwitchTab(tid); }
    });
  });
  const activeEl = strip.querySelector(".bp-tab-chip.is-active");
  if (activeEl && activeEl.scrollIntoView) { activeEl.scrollIntoView({ block: "nearest", inline: "nearest" }); }
}

window.realmNativeBrowserMeta = function (url, title, tabId, tabsSnap, activeId, isPrivate) {
  if (!browserOverview) { return; }
  if (Array.isArray(tabsSnap) && tabsSnap.length) {
    browserOverview.tabs = tabsSnap;
    if (activeId) { browserOverview.active_tab_id = activeId; }
    if (typeof isPrivate === "boolean") { browserOverview.private = isPrivate; }
  }
  const tabs = Array.isArray(browserOverview.tabs) ? browserOverview.tabs : (browserOverview.tabs = []);
  const tid = tabId || browserOverview.active_tab_id || "";
  let hit = tabs.find(function (tb) { return tb.id === tid; });
  if (!hit && tid) {
    hit = { id: tid, url: url || "", title: title || url || "", running: Boolean(url), private: Boolean(isPrivate) };
    tabs.push(hit);
    browserOverview.active_tab_id = activeId || tid;
  }
  if (hit) { if (url) { hit.url = url; hit.running = true; } if (title) { hit.title = title; } }
  const actTab = tabs.find(function (tb) { return tb.id === browserOverview.active_tab_id; }) || hit;
  if (actTab) {
    const actUrl = actTab.url || (tid === browserOverview.active_tab_id ? url : "") || "";
    const actTitle = actTab.title || (tid === browserOverview.active_tab_id ? title : "") || "";
    const actPriv = Boolean(actTab.private);
    browserOverview.url = actUrl; browserOverview.title = actTitle; browserOverview.running = Boolean(actTab.running || actUrl); browserOverview.private = actPriv;
    const urlInp = document.getElementById("bp-url-inp");
    if (urlInp && document.activeElement !== urlInp) { urlInp.value = browserOverview.running ? actUrl : ""; }
    const bmPane = document.getElementById("browser-modal"), pBdg = document.getElementById("bp-private-badge"), pNote = document.getElementById("bp-private-note"), lNote = document.getElementById("bp-launch-note");
    if (bmPane) { bmPane.classList.toggle("is-private", actPriv); }
    if (pBdg) { pBdg.hidden = !actPriv; }
    if (pNote) { pNote.hidden = !actPriv; }
    if (lNote) { lNote.hidden = actPriv; }
    const bmBtn = document.getElementById("bp-bm-btn"), bms = (browserOverview && browserOverview.bookmarks) || [];
    if (bmBtn) { bmBtn.classList.toggle("is-saved", Boolean(actUrl && bms.some(function (b) { return b.url === actUrl; }))); }
    const emp = document.getElementById("bp-empty-state"), stopB = document.getElementById("bp-stop-btn");
    if (emp && browserOverview.native_mode) { emp.hidden = browserOverview.running; }
    if (stopB) { stopB.hidden = !browserOverview.running; }
  }
  renderBpTabs(browserOverview);
  if (typeof scheduleWorkspaceSessionSave === "function") { scheduleWorkspaceSessionSave(); }
};

async function browserCreateTab(initialUrl, opts) {
  stopBrowserStream(false);
  const url = initialUrl ? normalizeBrowserInput(initialUrl) : "";
  const isPriv = Boolean(opts && opts.private);
  const body = Object.assign({ url: url, private: isPriv, allow_loopback: Boolean(opts && opts.allowLoopback) }, getBrowserStageMetrics());
  const r = await fetch("/api/browser/tabs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await safeJson(r);
  if (!r.ok) { const msg = (d && d.detail) || "Could not open tab."; setBrowserStatus(msg); if (typeof showToast === "function") { showToast(msg, 3400); } return; }
  renderBrowserHub(d);
  if (typeof scheduleWorkspaceSessionSave === "function") { scheduleWorkspaceSessionSave(); }
  if (!url) { const hi = document.getElementById("bp-home-url"); if (hi) { hi.value = ""; try { hi.focus({ preventScroll: true }); } catch (_e) {} } }
}

async function browserSwitchTab(tabId) {
  stopBrowserStream(false);
  const r = await fetch("/api/browser/tabs/" + encodeURIComponent(tabId) + "/activate", { method: "POST" }), d = await safeJson(r);
  if (r.ok && d) { renderBrowserHub(d); if (typeof scheduleWorkspaceSessionSave === "function") { scheduleWorkspaceSessionSave(); } }
}

async function browserCloseTab(tabId) {
  stopBrowserStream(false);
  const r = await fetch("/api/browser/tabs/" + encodeURIComponent(tabId), { method: "DELETE" }), d = await safeJson(r);
  if (r.ok && d) { renderBrowserHub(d); if (typeof scheduleWorkspaceSessionSave === "function") { scheduleWorkspaceSessionSave(); } }
}
"""
