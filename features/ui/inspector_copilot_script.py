"""Engine Inspector Copilot & Agent-Mode telemetry, reasoning trace & source switcher."""

INSPECTOR_COPILOT_SCRIPT: str = r"""
let inspSourcePref = "auto";
let inspLastActivity = "chat";

function inspMarkActivity(src) {
  inspLastActivity = src === "copilot" ? "copilot" : "chat";
  if (typeof syncInspectorSidebar === "function") { syncInspectorSidebar(); }
}

function inspCopilotSnapshot() {
  const isAgent = typeof cpHarnessMode !== "undefined" && cpHarnessMode === "agent";
  const runs = typeof harnessRuns !== "undefined" && Array.isArray(harnessRuns) ? harnessRuns : [];
  const msgs = typeof cpGetThread === "function" ? cpGetThread() : [];
  const hasAgent = runs.length > 0, hasChat = msgs.length > 0;
  return { isAgent: isAgent && hasAgent ? true : (!hasChat && hasAgent), hasAny: hasChat || hasAgent, runs: runs, msgs: msgs };
}

function inspSourceSwitcherHtml(activeSrc, hasChat, hasCopilot) {
  if (!hasChat && !hasCopilot) { return ""; }
  return "<div class='insp-src-seg' role='group' aria-label='Inspector source'>"
    + "<button type='button' class='insp-src-btn' data-insp-src='chat' aria-pressed='" + String(activeSrc === "chat") + "'>Main Chat" + (hasChat ? " ●" : "") + "</button>"
    + "<button type='button' class='insp-src-btn' data-insp-src='copilot' aria-pressed='" + String(activeSrc === "copilot") + "'>Copilot" + (hasCopilot ? " ●" : "") + "</button></div>";
}

function bindInspSourceSwitcher(body) {
  if (!body) { return; }
  body.querySelectorAll("[data-insp-src]").forEach(function (b) {
    b.addEventListener("click", function () {
      inspSourcePref = b.getAttribute("data-insp-src") || "auto";
      if (typeof syncInspectorSidebar === "function") { syncInspectorSidebar(); }
    });
  });
}

function renderCopilotInspectorBody(body, hasMainChat) {
  const snap = inspCopilotSnapshot();
  const swHtml = inspSourceSwitcherHtml("copilot", hasMainChat, snap.hasAny);
  if (!snap.hasAny) {
    body.innerHTML = swHtml + "<div class='wb-empty'>Start a Copilot conversation or workspace tool run to inspect its live tokens, reasoning, and tool calls.</div>";
    bindInspSourceSwitcher(body);
    if (typeof appendHarnessInspectorCard === "function") { appendHarnessInspectorCard(body); }
    return;
  }
  const ctxLbl = typeof cpContextLabel === "function" ? cpContextLabel() : "Workspace";
  const bpLive = typeof browserOverview !== "undefined" && browserOverview && browserOverview.running && browserOverview.url;
  const scopeDesc = bpLive ? (ctxLbl + " · Browser: " + browserOverview.url.replace(/^https?:\/\//i, "").slice(0, 42)) : ctxLbl;
  if (snap.isAgent) {
    const runs = snap.runs;
    const toolCount = runs.reduce(function (acc, r) { return acc + (r.tools ? r.tools.length : 0); }, 0);
    const cacheSum = runs.reduce(function (acc, r) { return acc + Number(r.cacheRead || 0); }, 0);
    const last = runs[runs.length - 1];
    const rows = runs.map(function (r, idx) {
      const okCnt = (r.tools || []).filter(function (x) { return !x.pending && x.ok; }).length;
      return "<tr class='border-t border-white/[0.06]'><td class='py-1.5 pr-2 font-mono text-[#738196]'>#" + (idx + 1) + "</td><td class='py-1.5 pr-2 truncate max-w-[7rem]'>" + escapeHtml(r.agentName || "Copilot") + "</td><td class='py-1.5 pr-2 font-mono'>" + (r.tools || []).length + " tools (" + okCnt + " ok)</td><td class='py-1.5 font-mono text-[#738196]'>" + (r.running ? "Live…" : (r.error ? "Err" : "Done")) + "</td></tr>";
    }).join("");
    const traces = runs.map(function (r, idx) {
      const items = (r.tools || []).map(function (tl) { return (tl.ok ? "✓ " : "✕ ") + tl.name + (tl.summary ? (" — " + tl.summary) : ""); }).join("\n");
      if (!items) { return ""; }
      return "<details" + (idx === runs.length - 1 ? " open" : "") + " class='rounded-xl bg-[#04060F] border border-white/10 p-2.5'><summary class='cursor-pointer font-mono text-xs text-[#A0B0C8] hover:text-[#EEF2F8] select-none'>Run #" + (idx + 1) + " · " + (r.tools || []).length + " tool calls</summary><pre class='mt-2 whitespace-pre-wrap font-mono text-xs text-[#A0B0C8] leading-relaxed max-h-52 overflow-y-auto'>" + escapeHtml(items) + "</pre></details>";
    }).filter(Boolean).join("");
    body.innerHTML = swHtml
      + "<div class='rounded-xl bg-[#04060F] border border-white/10 p-3 flex flex-col gap-2'>"
      + "<div class='flex items-center justify-between gap-2'><span class='font-mono uppercase tracking-wider text-xs text-[#738196]'>COPILOT AGENT · " + escapeHtml((last && last.agentName) || "Copilot") + "</span><span class='font-mono text-xs text-[#4BB8E8]'>" + runs.length + " runs · " + toolCount + " tools</span></div>"
      + "<div class='font-mono text-xs text-[#A0B0C8] truncate'>" + escapeHtml(scopeDesc) + "</div>"
      + (cacheSum > 0 ? ("<div class='font-mono text-xs text-[#38D399]'>Prompt cache read: " + fmtTokens(cacheSum) + "</div>") : "")
      + "</div>"
      + "<div class='flex flex-col gap-2 pt-2 border-t border-white/10'><span class='font-mono uppercase tracking-wider text-xs text-[#738196]'>Tool Execution Trace</span>" + (traces || "<span class='text-[#738196]'>No tool calls recorded yet.</span>") + "</div>"
      + "<div class='flex flex-col gap-2 pt-2 border-t border-white/10'><span class='font-mono uppercase tracking-wider text-xs text-[#738196]'>Copilot Runs</span><div class='overflow-x-auto'><table class='w-full text-left text-xs'><thead class='text-[#738196] font-mono'><tr><th class='pb-1 pr-2'>#</th><th class='pb-1 pr-2'>Agent</th><th class='pb-1 pr-2'>Tools</th><th class='pb-1'>Status</th></tr></thead><tbody>" + rows + "</tbody></table></div></div>";
    bindInspSourceSwitcher(body);
    if (typeof appendHarnessInspectorCard === "function") { appendHarnessInspectorCard(body); }
    return;
  }
  const turns = snap.msgs.filter(function (m) { return m.role === "assistant"; });
  const totalChars = snap.msgs.reduce(function (s, m) { return s + String(m.content || "").length + String(m.thinking || "").length; }, 0);
  const lastTurn = turns[turns.length - 1] || {}, meta = lastTurn.meta || {}, tel = lastTurn.telemetry || {};
  const usedTok = tel.prompt_tokens ? (Number(tel.prompt_tokens) + Number(tel.completion_tokens || 0)) : Math.max(1, Math.round(totalChars / 4));
  const maxTok = 32768, pct = Math.min(100, (usedTok / maxTok) * 100), pctLbl = pct > 0 && pct < 1 ? "<1%" : (Math.round(pct) + "%");
  const thinkingHtml = turns.map(function (m, i) {
    const parts = [];
    if (Array.isArray(m.tools) && m.tools.length) { parts.push("Browser steps:\n- " + m.tools.join("\n- ")); }
    if (m.thinking && m.thinking.trim()) { parts.push(m.thinking.trim()); }
    const txt = parts.join("\n\n").trim();
    if (!txt) { return ""; }
    return "<details" + (i === turns.length - 1 ? " open" : "") + " class='rounded-xl bg-[#04060F] border border-white/10 p-2.5'><summary class='cursor-pointer font-mono text-xs text-[#A0B0C8] hover:text-[#EEF2F8] select-none'>Copilot Turn #" + (i + 1) + (m.streaming ? " · Live…" : " · " + Math.max(1, Math.round(txt.length / 4)) + " tok") + "</summary><pre class='mt-2 whitespace-pre-wrap font-mono text-xs text-[#A0B0C8] leading-relaxed max-h-52 overflow-y-auto'>" + escapeHtml(txt) + "</pre></details>";
  }).filter(Boolean).join("");
  const logRows = turns.map(function (m, i) {
    const tm = m.telemetry || {}, mm = m.meta || {};
    const num = function (v) { return v !== "" && v !== null && v !== undefined && Number.isFinite(Number(v)) && Number(v) >= 0 ? Number(v) : null; };
    const pN = num(tm.prompt_tokens), cN = num(tm.completion_tokens), dN = num(tm.duration_ms), bN = num(tm.browser_steps);
    const pTok = pN !== null ? String(Math.round(pN)) : "—", cTok = String(cN !== null ? Math.round(cN) : Math.max(1, Math.round(String(m.content || "").length / 4)));
    const dur = m.streaming ? "Live…" : (dN ? ((dN / 1000).toFixed(1) + "s") : "—");
    const steps = bN ? (" · " + Math.round(bN) + " web") : "";
    return "<tr class='border-t border-white/[0.06]'><td class='py-1.5 pr-2 font-mono text-[#738196]'>#" + (i + 1) + "</td><td class='py-1.5 pr-2 truncate max-w-[7rem]'>" + escapeHtml(String(tm.model || mm.model || "—")) + "</td><td class='py-1.5 pr-2 font-mono'>" + escapeHtml(pTok) + "→" + escapeHtml(cTok) + "</td><td class='py-1.5 font-mono text-[#738196]'>" + escapeHtml(dur + steps) + "</td></tr>";
  }).join("");
  body.innerHTML = swHtml
    + "<div class='rounded-xl bg-[#04060F] border border-white/10 p-3 flex flex-col gap-2.5'>"
    + "<div class='flex items-center justify-between gap-2'><span class='font-mono uppercase tracking-wider text-xs text-[#738196]'>COPILOT · " + escapeHtml(meta.agent_name || "Copilot") + "</span><span class='font-mono text-[#EEF2F8]'>" + fmtTokens(usedTok) + " / " + fmtTokens(maxTok) + " (" + pctLbl + ")</span></div>"
    + "<div role='progressbar' aria-valuemin='0' aria-valuemax='100' aria-valuenow='" + Math.round(pct) + "' aria-label='Copilot context usage' class='w-full h-2 rounded-full bg-white/10 overflow-hidden'><div class='h-full rounded-full transition-all duration-300' style='width:" + Math.max(3, pct) + "%;background:var(--accent)'></div></div>"
    + "<div class='font-mono text-xs text-[#738196] leading-relaxed'>Context: " + escapeHtml(scopeDesc) + (meta.model ? (" · Model: " + escapeHtml(meta.model)) : "") + "</div>"
    + "</div>"
    + "<div class='flex flex-col gap-2 pt-2 border-t border-white/10'><span class='font-mono uppercase tracking-wider text-xs text-[#738196]'>Copilot Reasoning &amp; Browser Trace</span>" + (thinkingHtml || "<span class='text-[#738196]'>No reasoning or tool trace captured on this turn.</span>") + "</div>"
    + (logRows ? "<div class='flex flex-col gap-2 pt-2 border-t border-white/10'><span class='font-mono uppercase tracking-wider text-xs text-[#738196]'>Copilot Turn Log</span><div class='overflow-x-auto'><table class='w-full text-left text-xs'><thead class='text-[#738196] font-mono'><tr><th class='pb-1 pr-2'>#</th><th class='pb-1 pr-2'>Model</th><th class='pb-1 pr-2'>In→Out</th><th class='pb-1'>Time</th></tr></thead><tbody>" + logRows + "</tbody></table></div></div>" : "");
  bindInspSourceSwitcher(body);
  if (typeof appendHarnessInspectorCard === "function") { appendHarnessInspectorCard(body); }
}
"""
