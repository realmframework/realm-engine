"""Per-workspace open tabs persistence & restore (files, chats, diffs & non-private browser tabs)."""

WORKSPACE_SESSION_SCRIPT: str = r"""
let wsSessionReady = false, wsSessionRestoring = false, wsSessionSaveTimer = null, wsSessionLastRestored = "";

function wsSessionScopeKey(overrideArea) {
  if (overrideArea === "__free__" || (overrideArea === undefined && typeof freeChatMode !== "undefined" && freeChatMode)) { return "free_chat"; }
  if (typeof overrideArea === "string" && overrideArea.trim()) { return overrideArea.trim(); }
  const dirs = typeof selectedAreas === "function" ? selectedAreas() : [];
  if (dirs.length) { return dirs.slice().sort().join(","); }
  return (typeof activeKnowledgeArea !== "undefined" && activeKnowledgeArea) ? activeKnowledgeArea : "";
}
function wsSessionLocalKey(scope) { return "realm_ws_session::" + scope; }

function buildWorkspaceSessionPayload(scope) {
  const tabs = [];
  let activeIdx = 0;
  if (typeof centerChatTabs !== "undefined" && Array.isArray(centerChatTabs)) {
    centerChatTabs.slice(0, 24).forEach(function (tb) {
      let item = null;
      if (tb.kind === "file" && tb.docId) {
        item = { kind: "file", doc_id: tb.docId, title: tb.title || tb.filename || "", md_mode: tb.mdMode || "preview", preview: Boolean(tb.preview), pinned: Boolean(tb.pinned) };
      } else if (tb.kind === "diff" && (tb.relPath || tb.commit)) {
        item = { kind: "diff", rel_path: tb.relPath || "", staged: Boolean(tb.staged), commit: tb.commit || "", view_mode: tb.viewMode === "inline" ? "inline" : "split", title: tb.title || "", pinned: Boolean(tb.pinned) };
      } else if (tb.kind === "chat" && (tb.chatId || centerChatTabs.length === 1)) {
        item = { kind: "chat", chat_id: tb.chatId || "", title: tb.title || "", agent_id: tb.chatId ? (tb.agentId || "") : "", pinned: Boolean(tb.pinned) };
      }
      if (item) {
        if (typeof activeCenterTabId !== "undefined" && tb.id === activeCenterTabId) { activeIdx = tabs.length; }
        tabs.push(item);
      }
    });
  }
  const bTabs = [];
  let bActiveIdx = 0;
  const bOpen = Boolean(typeof wbLayout !== "undefined" && wbLayout.splitOpen && wbLayout.splitMode === "browser");
  if (typeof browserOverview !== "undefined" && browserOverview && Array.isArray(browserOverview.tabs)) {
    browserOverview.tabs.forEach(function (bt) {
      if (!bt || bt.private || !bt.running || !bt.url || !/^https?:\/\//i.test(bt.url)) { return; }
      if (bt.id === browserOverview.active_tab_id) { bActiveIdx = bTabs.length; }
      bTabs.push({ url: bt.url.slice(0, 500), title: String(bt.title || "").slice(0, 200) });
    });
  }
  return {
    scope: scope, tabs: tabs, active_index: Math.min(activeIdx, Math.max(0, tabs.length - 1)),
    browser_open: bOpen && bTabs.length > 0, browser_tabs: bTabs.slice(0, 12),
    browser_active_index: Math.min(bActiveIdx, Math.max(0, bTabs.length - 1)),
    updated_at: new Date().toISOString(),
  };
}

function saveWorkspaceSessionNow(overrideScope) {
  if (!wsSessionReady || wsSessionRestoring || (typeof IS_EMBED !== "undefined" && IS_EMBED)) { return; }
  const scope = wsSessionScopeKey(overrideScope);
  if (!scope) { return; }
  if (typeof snapshotActiveCenterTab === "function") { snapshotActiveCenterTab(); }
  const payload = buildWorkspaceSessionPayload(scope);
  safeStorageSet(wsSessionLocalKey(scope), JSON.stringify(payload));
  try {
    fetch("/api/workspace/session", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload), keepalive: true }).catch(function () {});
  } catch (_e) {}
}

function scheduleWorkspaceSessionSave() {
  if (!wsSessionReady || wsSessionRestoring || (typeof IS_EMBED !== "undefined" && IS_EMBED)) { return; }
  clearTimeout(wsSessionSaveTimer);
  wsSessionSaveTimer = setTimeout(function () { wsSessionSaveTimer = null; saveWorkspaceSessionNow(); }, 300);
}

async function restoreWorkspaceSession(overrideScope, force) {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return false; }
  if (typeof centerChatTabs === "undefined") { return false; }
  clearTimeout(wsSessionSaveTimer); wsSessionSaveTimer = null;
  const scope = wsSessionScopeKey(overrideScope);
  if (!scope) { wsSessionReady = true; return false; }
  if (!force && wsSessionLastRestored === scope) { wsSessionReady = true; return false; }
  const version = areaVersion;
  wsSessionRestoring = true;
  let data = null;
  try {
    try {
      const r = await fetch("/api/workspace/session?scope=" + encodeURIComponent(scope));
      const d = await safeJson(r);
      if (r.ok && d && Array.isArray(d.tabs)) { data = d; }
    } catch (_e) {}
    if (version !== areaVersion) { return false; }
    let local = null;
    try {
      const raw = safeStorageGet(wsSessionLocalKey(scope));
      if (raw) { local = JSON.parse(raw); }
    } catch (_e) {}
    const localHasReal = Boolean(local && Array.isArray(local.tabs) && (local.tabs.some(function (x) { return x && (x.kind !== "chat" || x.chat_id); }) || (local.browser_open && Array.isArray(local.browser_tabs) && local.browser_tabs.length)));
    if (localHasReal && (!data || !data.tabs.length || String(local.updated_at || "") > String(data.updated_at || ""))) {
      data = local;
    }
    const guides = typeof allGuides !== "undefined" && Array.isArray(allGuides) ? allGuides : [];
    const chats = typeof savedChats !== "undefined" && Array.isArray(savedChats) ? savedChats : [];
    const rebuilt = [];
    let targetActive = 0;
    const savedTabs = (data && Array.isArray(data.tabs)) ? data.tabs : [];
    const wantIdx = Number((data && data.active_index) || 0);
    savedTabs.forEach(function (item, idx) {
      let tab = null;
      if (item.kind === "file" && item.doc_id) {
        const g = guides.find(function (x) { return x.doc_id === item.doc_id; });
        if (g) {
          const fn = typeof ftFileNameOf === "function" ? ftFileNameOf(g) : (item.title || item.doc_id);
          const ext = typeof ftExtOf === "function" ? ftExtOf(fn) : "";
          const cl = typeof ftCodeLabelFor === "function" ? ftCodeLabelFor(fn) : "";
          const isCode = Boolean(cl) || ext === ".txt" || ext === ".html";
          const editable = ext === ".md" || isCode;
          tab = {
            id: "ft_" + (++wbTabSeq), kind: "file", docId: g.doc_id, title: fn, filename: fn,
            breadcrumb: typeof ftBuildBreadcrumb === "function" ? ftBuildBreadcrumb(g, fn) : fn,
            editable: editable, isCode: isCode, codeLang: cl || (ext === ".html" ? "HTML" : (ext === ".txt" ? "TEXT" : "")),
            readOnly: !editable, mdMode: isCode ? "raw" : (item.md_mode || "preview"),
            rawContent: null, dirty: false, preview: Boolean(item.preview), pinned: Boolean(item.pinned), loading: false, error: "",
          };
        }
      } else if (item.kind === "diff" && (item.rel_path || item.commit)) {
        const key = (item.commit ? ("c:" + item.commit + ":") : (item.staged ? "s:" : "w:")) + (item.rel_path || "");
        tab = {
          id: "df_" + (++wbTabSeq), kind: "diff", diffKey: key, title: item.title || item.rel_path || "Diff",
          relPath: item.rel_path || "", staged: Boolean(item.staged), commit: item.commit || "",
          viewMode: item.view_mode === "inline" ? "inline" : "split", pinned: Boolean(item.pinned),
          hunkCursor: 0, loading: false, error: "", diffData: null,
        };
      } else if (item.kind === "chat") {
        if (!item.chat_id || chats.some(function (c) { return c.chat_id === item.chat_id; })) {
          const hit = item.chat_id ? chats.find(function (c) { return c.chat_id === item.chat_id; }) : null;
          tab = {
            id: "ct_" + (++wbTabSeq), kind: "chat", chatId: item.chat_id || "",
            title: (hit && hit.title) || item.title || "", agentId: item.agent_id || "", draft: "", pinned: Boolean(item.pinned),
          };
        }
      }
      if (tab) {
        if (idx === wantIdx) { targetActive = rebuilt.length; }
        rebuilt.push(tab);
      }
    });
    wsSessionLastRestored = scope;
    if (!rebuilt.length) {
      if (typeof resetCenterChatTabsOnAreaChange === "function") { resetCenterChatTabsOnAreaChange(); }
      return false;
    }
    centerChatTabs = rebuilt;
    const chosen = rebuilt[Math.min(targetActive, rebuilt.length - 1)];
    activeCenterTabId = chosen.id;
    if (typeof renderCenterChatTabs === "function") { renderCenterChatTabs(); }
    if (chosen.kind === "diff" && typeof loadGitDiffTab === "function") {
      activateCenterChatTab(chosen.id);
      loadGitDiffTab(chosen);
    } else if (typeof activateCenterChatTab === "function") {
      await activateCenterChatTab(chosen.id);
    }
    if (data && data.browser_open && Array.isArray(data.browser_tabs) && data.browser_tabs.length && typeof openBrowserHub === "function" && (typeof isModuleEnabled !== "function" || isModuleEnabled("browser_pilot"))) {
      const firstUrl = data.browser_tabs[0].url;
      if (firstUrl) {
        openBrowserHub(firstUrl, { newTab: false, private: false }).then(async function () {
          for (let i = 1; i < data.browser_tabs.length; i++) {
            if (data.browser_tabs[i] && data.browser_tabs[i].url && typeof browserCreateTab === "function") {
              await browserCreateTab(data.browser_tabs[i].url, { private: false });
            }
          }
        }).catch(function () {});
      }
    }
    return true;
  } finally {
    wsSessionRestoring = false;
    wsSessionReady = true;
  }
}

function bindWorkspaceSessionUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.addEventListener("pagehide", function () { saveWorkspaceSessionNow(); });
  window.addEventListener("beforeunload", function () { saveWorkspaceSessionNow(); });
}
"""
