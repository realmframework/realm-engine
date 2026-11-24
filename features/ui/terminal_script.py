"""Real xterm.js + FitAddon Bottom Panel Terminal client: direct PTY keystrokes, multi-session & theme sync."""

TERMINAL_SCRIPT: str = r"""
let termSessions = [];
let termActiveId = "";
const termInstances = new Map();
let termResizeTimer = null;
let termSyncTheme = safeStorageGet("realm_term_theme_sync") !== "0";

function termResolveCssVar(pane, cssVar, fallback, keepAlpha) {
  if (!pane || !window.getComputedStyle) { return fallback; }
  let probe = pane._termColorProbe;
  if (!probe || !probe.isConnected) {
    probe = document.createElement("span");
    probe.setAttribute("aria-hidden", "true");
    probe.style.cssText = "position:absolute;width:0;height:0;opacity:0;pointer-events:none;visibility:hidden";
    pane.appendChild(probe);
    pane._termColorProbe = probe;
  }
  probe.style.color = "";
  probe.style.color = "var(" + cssVar + ")";
  const computed = window.getComputedStyle(probe).color;
  if (!computed) { return fallback; }
  if (keepAlpha) { return computed; }
  try {
    const c = document.createElement("canvas"); c.width = 1; c.height = 1;
    const ctx = c.getContext("2d");
    if (!ctx) { return fallback; }
    ctx.fillStyle = fallback; ctx.fillStyle = computed; ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return "#" + [d[0], d[1], d[2]].map(function (n) { return n.toString(16).padStart(2, "0"); }).join("");
  } catch (_e) { return fallback; }
}

function termBuildXtermTheme() {
  const pane = document.getElementById("bottom-terminal-pane"), dt = document.documentElement.dataset.theme;
  const isDark = dt === "dark" || (dt !== "light" && (document.documentElement.matches(":has(> head > meta[name='color-scheme'][content='dark'])")
    || (!document.documentElement.matches(":has(> head > meta[name='color-scheme'][content='light'])") && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches)));
  const bgDef = isDark ? "#0D1117" : "#FAFAFB", fgDef = isDark ? "#E6EDF3" : "#1F2328";
  let bg = termResolveCssVar(pane, "--term-bg-solid", bgDef, false), fg = termResolveCssVar(pane, "--term-text", fgDef, false);
  if (bg.toLowerCase() === fg.toLowerCase()) { bg = bgDef; fg = fgDef; }
  const cur = termResolveCssVar(pane, "--term-prompt", fg, false);
  const sel = termResolveCssVar(pane, "--term-selection", isDark ? "rgba(88,166,255,0.28)" : "rgba(9,105,218,0.22)", true);
  const red = termResolveCssVar(pane, "--term-red", "#F87171", false);
  const green = termResolveCssVar(pane, "--term-green", "#4ADE80", false);
  const yellow = termResolveCssVar(pane, "--term-yellow", "#FBBF24", false);
  const blue = termResolveCssVar(pane, "--term-blue", "#60A5FA", false);
  const magenta = termResolveCssVar(pane, "--term-magenta", "#C084FC", false);
  const cyan = termResolveCssVar(pane, "--term-cyan", "#38BDF8", false);
  const muted = termResolveCssVar(pane, "--term-subtle", "#8B949E", false);
  return {
    background: bg, foreground: fg, cursor: cur, cursorAccent: bg, selectionBackground: sel,
    black: isDark ? "#161B22" : "#24292F", brightBlack: muted,
    red: red, brightRed: red, green: green, brightGreen: green,
    yellow: yellow, brightYellow: yellow, blue: blue, brightBlue: blue,
    magenta: magenta, brightMagenta: magenta, cyan: cyan, brightCyan: cyan,
    white: fg, brightWhite: isDark ? "#FFFFFF" : "#0B1020",
  };
}

function applyThemeToAllTerminals() {
  const theme = termBuildXtermTheme();
  termInstances.forEach(function (inst) {
    if (inst.term) { inst.term.options.theme = theme; }
  });
}

function setTerminalThemeSync(enabled, persist) {
  termSyncTheme = enabled !== false;
  const pane = document.getElementById("bottom-terminal-pane");
  if (pane) { pane.setAttribute("data-term-theme", termSyncTheme ? "sync" : "neutral"); }
  const btn = document.getElementById("term-theme-btn");
  if (btn) {
    btn.setAttribute("aria-pressed", String(termSyncTheme));
    const lbl = termSyncTheme ? t("term_theme_btn_on") : t("term_theme_btn_off");
    btn.title = lbl;
    btn.setAttribute("aria-label", lbl);
  }
  const chk = document.getElementById("theme-terminal-sync-toggle");
  if (chk) { chk.checked = termSyncTheme; }
  if (typeof workspaceConfig === "object" && workspaceConfig) { workspaceConfig.sync_terminal_theme = termSyncTheme; }
  if (persist !== false) {
    safeStorageSet("realm_term_theme_sync", termSyncTheme ? "1" : "0");
    if (typeof persistAppearancePatch === "function") { persistAppearancePatch({ sync_terminal_theme: termSyncTheme }); }
  }
  requestAnimationFrame(applyThemeToAllTerminals);
}

function renderTerminalTabs() {
  const sel = document.getElementById("term-session-select");
  const closeBtn = document.getElementById("term-close-btn");
  if (sel) {
    if (!termSessions.length) {
      sel.innerHTML = "<option value=''>zsh</option>";
      sel.disabled = true;
    } else {
      sel.disabled = false;
      sel.innerHTML = termSessions.map(function (s) {
        const mark = s.running ? "" : " (exited)";
        return "<option value='" + escapeHtml(s.id) + "'" + (s.id === termActiveId ? " selected" : "") + ">" + escapeHtml(s.label + mark) + "</option>";
      }).join("");
      sel.value = termActiveId;
    }
    const active = termSessions.find(function (s) { return s.id === termActiveId; });
    sel.title = active && active.cwd ? active.cwd : "Terminal session";
  }
  if (closeBtn) { closeBtn.disabled = termSessions.length === 0; }
  const emptyEl = document.getElementById("term-empty");
  if (emptyEl) { emptyEl.hidden = termSessions.length > 0; }
}

function enqueueTerminalInput(sid, data) {
  const inst = termInstances.get(sid);
  if (!inst || !data) { return; }
  inst.pending += data;
  if (inst.sending) { return; }
  inst.sending = true;
  (async function drain() {
    while (inst.pending) {
      const batch = inst.pending;
      inst.pending = "";
      try {
        await fetch("/api/terminal/sessions/" + encodeURIComponent(sid) + "/input", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ data: batch }),
        });
      } catch (_e) { break; }
    }
    inst.sending = false;
  })();
}

function fitActiveTerminal(notifyBackend) {
  const stage = document.getElementById("term-stage"), inst = termInstances.get(termActiveId);
  if (!stage || !inst || !inst.fit || !inst.term || inst.slot.hidden) { return; }
  if (stage.offsetWidth < 120 || stage.offsetHeight < 48) { return; }
  try {
    const dims = typeof inst.fit.proposeDimensions === "function" ? inst.fit.proposeDimensions() : null;
    if (!dims || dims.cols < 20 || dims.rows < 4) { return; }
    if (dims.cols === inst.lastCols && dims.rows === inst.lastRows) { return; }
    inst.term.resize(dims.cols, dims.rows);
    inst.lastCols = dims.cols; inst.lastRows = dims.rows;
    if (notifyBackend !== false) {
      fetch("/api/terminal/sessions/" + encodeURIComponent(termActiveId) + "/resize", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cols: dims.cols, rows: dims.rows }),
      }).catch(function () {});
    }
  } catch (_e) {}
}

function ensureXtermInstance(sid) {
  if (termInstances.has(sid)) { return termInstances.get(sid); }
  const stage = document.getElementById("term-stage");
  if (!stage || typeof window.Terminal === "undefined") { return null; }
  const slot = document.createElement("div");
  slot.className = "term-slot";
  slot.dataset.termSlot = sid;
  slot.hidden = sid !== termActiveId;
  stage.appendChild(slot);
  const term = new window.Terminal({
    cursorBlink: true, cursorStyle: "block", fontSize: 13, lineHeight: 1.32, scrollback: 3000, convertEol: true,
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace",
    allowTransparency: false, theme: termBuildXtermTheme(),
  });
  const fit = window.FitAddon && window.FitAddon.FitAddon ? new window.FitAddon.FitAddon() : null;
  if (fit) { term.loadAddon(fit); }
  term.open(slot);
  term.attachCustomKeyEventHandler(function (ev) {
    const k = String(ev.key || "").toLowerCase();
    if (ev.type === "keydown" && (ev.metaKey || ev.ctrlKey) && !ev.altKey && k === "c" && term.hasSelection()) {
      const selTxt = term.getSelection();
      if (typeof copyTextSafe === "function") { copyTextSafe(selTxt); }
      else if (navigator.clipboard) { navigator.clipboard.writeText(selTxt).catch(function () {}); }
      term.clearSelection(); ev.preventDefault(); ev.stopPropagation();
      return false;
    }
    if ((ev.metaKey || (ev.ctrlKey && !ev.metaKey)) && !ev.altKey && k === "v") {
      if (ev.ctrlKey && ev.shiftKey && ev.type === "keydown" && navigator.clipboard && navigator.clipboard.readText) {
        ev.preventDefault(); navigator.clipboard.readText().then(function (txt) { if (txt) { term.paste(txt); } }).catch(function () {});
      }
      return false;
    }
    if (ev.metaKey && !ev.altKey && k === "k" && ev.type === "keydown") { ev.preventDefault(); ev.stopPropagation(); term.clear(); return false; }
    return true;
  });
  const inst = { sid: sid, slot: slot, term: term, fit: fit, ctrl: null, lastSeq: 0, lastCols: 0, lastRows: 0, pending: "", sending: false };
  term.onData(function (data) { enqueueTerminalInput(sid, data); });
  termInstances.set(sid, inst);
  return inst;
}

async function connectTerminalStream(sid) {
  const inst = ensureXtermInstance(sid);
  if (!inst || inst.ctrl) { return; }
  const ctrl = new AbortController();
  inst.ctrl = ctrl;
  try {
    const res = await fetch("/api/terminal/sessions/" + encodeURIComponent(sid) + "/stream?after=" + inst.lastSeq, { signal: ctrl.signal });
    if (!res.ok) { inst.ctrl = null; return; }
    await readSseStream(res, function (ev, data) {
      if (ev === "chunk" && data && typeof data.data === "string") {
        if (typeof data.seq === "number") { inst.lastSeq = data.seq; }
        inst.term.write(data.data);
      } else if (ev === "exit") {
        const s = termSessions.find(function (x) { return x.id === sid; });
        if (s) { s.running = false; s.exit_code = data ? data.exit_code : 0; }
        const code = data && data.exit_code !== null && data.exit_code !== undefined ? (" (" + data.exit_code + ")") : "";
        inst.term.writeln("\r\n\x1b[2m[Process exited" + code + "]\x1b[0m");
        renderTerminalTabs();
      }
    }, function () { return ctrl.signal.aborted; });
  } catch (_e) {} finally {
    if (inst.ctrl === ctrl) { inst.ctrl = null; }
  }
}

function stopTerminalStream() {
  termInstances.forEach(function (inst) { if (inst.ctrl) { inst.ctrl.abort(); inst.ctrl = null; } });
}
function selectTerminalSession(sid) {
  if (!sid) { return; }
  termActiveId = sid;
  const inst = ensureXtermInstance(sid);
  termInstances.forEach(function (item, id) { item.slot.hidden = id !== sid; });
  renderTerminalTabs();
  connectTerminalStream(sid);
  requestAnimationFrame(function () { fitActiveTerminal(true); if (inst && inst.term) { inst.term.focus(); } });
}

async function createTerminalSession() {
  const stage = document.getElementById("term-stage");
  const cols = stage && stage.clientWidth > 120 ? Math.max(40, Math.floor((stage.clientWidth - 20) / 8)) : 100;
  const rows = stage && stage.clientHeight > 60 ? Math.max(8, Math.floor((stage.clientHeight - 16) / 18)) : 20;
  try {
    const res = await fetch("/api/terminal/sessions", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cols: cols, rows: rows }),
    });
    const data = await safeJson(res);
    if (!res.ok || !data || !data.session) { throw new Error((data && data.detail) || "Could not start terminal."); }
    termSessions.push(data.session);
    selectTerminalSession(data.session.id);
  } catch (err) {
    if (typeof showToast === "function") { showToast((err && err.message) || "Terminal unavailable.", 3200); }
  }
}

async function closeTerminalSession(sid) {
  if (!sid) { return; }
  try { await fetch("/api/terminal/sessions/" + encodeURIComponent(sid), { method: "DELETE" }); } catch (_e) {}
  const inst = termInstances.get(sid);
  if (inst) {
    if (inst.ctrl) { inst.ctrl.abort(); }
    try { inst.term.dispose(); } catch (_e) {}
    if (inst.slot && inst.slot.parentNode) { inst.slot.parentNode.removeChild(inst.slot); }
    termInstances.delete(sid);
  }
  termSessions = termSessions.filter(function (s) { return s.id !== sid; });
  if (termActiveId === sid) {
    termActiveId = termSessions.length ? termSessions[termSessions.length - 1].id : "";
    if (termActiveId) { selectTerminalSession(termActiveId); }
    else { renderTerminalTabs(); }
  } else {
    renderTerminalTabs();
  }
}

async function ensureTerminalReady() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  if (!termSessions.length) {
    try {
      const res = await fetch("/api/terminal/sessions");
      const data = await safeJson(res);
      if (res.ok && data && Array.isArray(data.sessions) && data.sessions.length) {
        termSessions = data.sessions;
        selectTerminalSession(termSessions[0].id);
        return;
      }
    } catch (_e) {}
    await createTerminalSession();
  } else if (termActiveId) {
    selectTerminalSession(termActiveId);
  }
}

function sendTerminalOutputToCopilot() {
  const inst = termInstances.get(termActiveId);
  let snippet = "";
  if (inst && inst.term) {
    snippet = (inst.term.getSelection() || "").trim();
    if (!snippet) {
      const buf = inst.term.buffer && inst.term.buffer.active;
      if (buf) {
        const lines = [];
        const start = Math.max(0, buf.length - 45);
        for (let i = start; i < buf.length; i++) {
          const ln = buf.getLine(i);
          if (ln) { lines.push(ln.translateToString(true)); }
        }
        snippet = lines.join("\n").trim();
      }
    }
  }
  if (!snippet) {
    if (typeof showToast === "function") { showToast(t("term_empty_copilot"), 2200); }
    return;
  }
  if (typeof cpSelection !== "undefined") { cpSelection = { docId: "", filename: "Terminal", text: snippet.slice(0, 5600) }; }
  if (typeof cpRenderChips === "function") { cpRenderChips(); }
  if (typeof openCopilotForCurrentContext === "function") { openCopilotForCurrentContext(); }
}

function bindTerminalUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const stage = document.getElementById("term-stage"), sel = document.getElementById("term-session-select");
  const newBtn = document.getElementById("term-new-btn"), closeBtn = document.getElementById("term-close-btn");
  const clrBtn = document.getElementById("term-clear-btn"), cpBtn = document.getElementById("term-copilot-btn");
  const thBtn = document.getElementById("term-theme-btn"), thChk = document.getElementById("theme-terminal-sync-toggle");
  setTerminalThemeSync(termSyncTheme, false);
  if (thBtn) { thBtn.addEventListener("click", function () { setTerminalThemeSync(!termSyncTheme, true); }); }
  if (thChk) { thChk.addEventListener("change", function () { setTerminalThemeSync(Boolean(thChk.checked), true); }); }
  if (sel) { sel.addEventListener("change", function () { if (sel.value) { selectTerminalSession(sel.value); } }); }
  if (newBtn) { newBtn.addEventListener("click", createTerminalSession); }
  const empNew = document.getElementById("term-empty-new-btn");
  if (empNew) { empNew.addEventListener("click", createTerminalSession); }
  if (closeBtn) { closeBtn.addEventListener("click", function () { if (termActiveId) { closeTerminalSession(termActiveId); } }); }
  if (clrBtn) { clrBtn.addEventListener("click", function () { const i = termInstances.get(termActiveId); if (i && i.term) { i.term.clear(); enqueueTerminalInput(termActiveId, "\x0c"); i.term.focus(); } }); }
  if (cpBtn) { cpBtn.addEventListener("click", sendTerminalOutputToCopilot); }
  if (stage) {
    stage.addEventListener("click", function () { const i = termInstances.get(termActiveId); if (i && i.term) { i.term.focus(); } });
    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(function () { clearTimeout(termResizeTimer); termResizeTimer = setTimeout(function () { fitActiveTerminal(true); }, 90); }).observe(stage);
    }
  }
  const modBtn = document.getElementById("bp-manage-modules-btn");
  if (modBtn) { modBtn.addEventListener("click", function () { if (typeof closeShellPopovers === "function") { closeShellPopovers(); } if (typeof openModulesHub === "function") { openModulesHub(); } }); }
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey && !e.metaKey && !e.altKey && (e.key === "`" || e.code === "Backquote") && !document.querySelector("dialog[open]")) {
      e.preventDefault(); if (typeof toggleBottomPanel === "function") { toggleBottomPanel("terminal"); }
    }
  });
}
"""
