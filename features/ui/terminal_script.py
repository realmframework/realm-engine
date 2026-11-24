"""Real xterm.js + FitAddon Bottom Panel Terminal client: direct PTY keystrokes, multi-session & theme sync."""

TERMINAL_SCRIPT: str = r"""
let termSessions = [];
let termActiveId = "";
const termInstances = new Map();
let termResizeTimer = null;
let termSyncTheme = safeStorageGet("realm_term_theme_sync") !== "0";

function termReadCssVar(el, name, fallback) {
  if (!el || !window.getComputedStyle) { return fallback; }
  const val = window.getComputedStyle(el).getPropertyValue(name).trim();
  return val || fallback;
}

function termResolveColor(colorStr, fallback) {
  try {
    const c = document.createElement("canvas");
    c.width = 1; c.height = 1;
    const ctx = c.getContext("2d");
    if (!ctx) { return fallback; }
    ctx.fillStyle = fallback;
    ctx.fillStyle = colorStr;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return "#" + [d[0], d[1], d[2]].map(function (n) { return n.toString(16).padStart(2, "0"); }).join("");
  } catch (_e) { return fallback; }
}

function termBuildXtermTheme() {
  const pane = document.getElementById("bottom-terminal-pane");
  const isDark = document.documentElement.matches(":has(> head > meta[name='color-scheme'][content='dark'])")
    || (!document.documentElement.matches(":has(> head > meta[name='color-scheme'][content='light'])")
      && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  const bgDef = isDark ? "#0D1117" : "#FAFAFB";
  const fgDef = isDark ? "#E6EDF3" : "#1F2328";
  const bg = termResolveColor(termReadCssVar(pane, "--term-bg-solid", bgDef), bgDef);
  const fg = termResolveColor(termReadCssVar(pane, "--term-text", fgDef), fgDef);
  const cur = termResolveColor(termReadCssVar(pane, "--term-prompt", fg), fg);
  const sel = termReadCssVar(pane, "--term-selection", isDark ? "rgba(88,166,255,0.28)" : "rgba(9,105,218,0.22)");
  const red = termResolveColor(termReadCssVar(pane, "--term-red", "#F87171"), "#F87171");
  const green = termResolveColor(termReadCssVar(pane, "--term-green", "#4ADE80"), "#4ADE80");
  const yellow = termResolveColor(termReadCssVar(pane, "--term-yellow", "#FBBF24"), "#FBBF24");
  const blue = termResolveColor(termReadCssVar(pane, "--term-blue", "#60A5FA"), "#60A5FA");
  const magenta = termResolveColor(termReadCssVar(pane, "--term-magenta", "#C084FC"), "#C084FC");
  const cyan = termResolveColor(termReadCssVar(pane, "--term-cyan", "#38BDF8"), "#38BDF8");
  const muted = termResolveColor(termReadCssVar(pane, "--term-subtle", "#8B949E"), "#8B949E");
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
  const inst = termInstances.get(termActiveId);
  if (!inst || !inst.fit || !inst.term || inst.slot.hidden) { return; }
  try {
    inst.fit.fit();
    if (notifyBackend !== false && inst.term.cols >= 20 && inst.term.rows >= 4) {
      fetch("/api/terminal/sessions/" + encodeURIComponent(termActiveId) + "/resize", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cols: inst.term.cols, rows: inst.term.rows }),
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
    cursorBlink: true, cursorStyle: "block", fontSize: 13, lineHeight: 1.32, scrollback: 3000,
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace",
    allowTransparency: false, theme: termBuildXtermTheme(),
  });
  const fit = window.FitAddon && window.FitAddon.FitAddon ? new window.FitAddon.FitAddon() : null;
  if (fit) { term.loadAddon(fit); }
  term.open(slot);
  term.attachCustomKeyEventHandler(function (ev) {
    if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "c" && term.hasSelection()) {
      if (navigator.clipboard) { navigator.clipboard.writeText(term.getSelection()).catch(function () {}); }
      return false;
    }
    if (ev.metaKey && ev.key.toLowerCase() === "v") { return false; }
    if (ev.metaKey && ev.key.toLowerCase() === "k" && ev.type === "keydown") { term.clear(); return false; }
    return true;
  });
  const inst = { sid: sid, slot: slot, term: term, fit: fit, ctrl: null, lastSeq: 0, pending: "", sending: false };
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
  if (closeBtn) { closeBtn.addEventListener("click", function () { if (termActiveId) { closeTerminalSession(termActiveId); } }); }
  if (clrBtn) {
    clrBtn.addEventListener("click", function () {
      const inst = termInstances.get(termActiveId);
      if (inst && inst.term) { inst.term.clear(); enqueueTerminalInput(termActiveId, "\x0c"); inst.term.focus(); }
    });
  }
  if (cpBtn) { cpBtn.addEventListener("click", sendTerminalOutputToCopilot); }
  if (stage) {
    stage.addEventListener("click", function () {
      const inst = termInstances.get(termActiveId);
      if (inst && inst.term) { inst.term.focus(); }
    });
    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(function () {
        clearTimeout(termResizeTimer);
        termResizeTimer = setTimeout(function () { fitActiveTerminal(true); }, 90);
      }).observe(stage);
    }
  }
  const modBtn = document.getElementById("bp-manage-modules-btn");
  if (modBtn) {
    modBtn.addEventListener("click", function () {
      if (typeof closeShellPopovers === "function") { closeShellPopovers(); }
      if (typeof openModulesHub === "function") { openModulesHub(); }
    });
  }
  document.addEventListener("keydown", function (e) {
    if (e.ctrlKey && !e.metaKey && !e.altKey && (e.key === "`" || e.code === "Backquote") && !document.querySelector("dialog[open]")) {
      e.preventDefault();
      if (typeof toggleBottomPanel === "function") { toggleBottomPanel("terminal"); }
    }
  });
}
"""
