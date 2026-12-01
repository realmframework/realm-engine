"""Client controller for Copilot Agent Mode SSE tool loop, approvals, Auto-Verify, Rewind & Git Worktrees."""

HARNESS_SCRIPT: str = r"""
let cpHarnessMode = "chat";
let harnessRuns = [];
let harnessActiveRunId = "";
let harnessAbort = null;

function setCopilotMode(mode) {
  cpHarnessMode = mode === "agent" ? "agent" : "chat";
  const on = cpHarnessMode === "agent";
  const tog = document.getElementById("cp-workspace-tools-toggle");
  const verWrap = document.getElementById("hr-verify-wrap"), wtWrap = document.getElementById("hr-worktree-wrap");
  const sbxWrap = document.getElementById("hr-sandbox-wrap"), spWrap = document.getElementById("hr-specs-wrap");
  const optBtn = document.getElementById("cp-options-btn"), inp = document.getElementById("cp-input");
  if (tog) { tog.checked = on; }
  if (verWrap) { verWrap.hidden = !on; }
  if (wtWrap) { wtWrap.hidden = !on || !(typeof harnessStatus !== "undefined" && harnessStatus && harnessStatus.is_git_repo); }
  if (sbxWrap) { sbxWrap.hidden = !on || !(typeof harnessStatus !== "undefined" && harnessStatus && harnessStatus.sandbox && harnessStatus.sandbox.available); }
  if (spWrap) { spWrap.hidden = !on || !(typeof harnessStatus !== "undefined" && harnessStatus && harnessStatus.specs && harnessStatus.specs.total > 0); }
  if (optBtn) { optBtn.classList.toggle("is-tools-on", on); }
  if (inp) { inp.placeholder = on ? t("hr_agent_ph") : t("cp_ph"); }
  if (on) {
    if (typeof loadHarnessStatus === "function") { loadHarnessStatus(); }
    renderHarnessRuns();
  } else if (typeof renderCopilotThread === "function") {
    renderCopilotThread();
  }
}

function hrPlanBadge(st) {
  return st === "done" ? "✓" : (st === "in_progress" ? "●" : (st === "failed" ? "✕" : "○"));
}

function renderHarnessRuns() {
  if (cpHarnessMode !== "agent") { return; }
  const box = document.getElementById("cp-messages");
  if (!box) { return; }
  if (!harnessRuns.length) {
    const stBtns = [t("hr_st_1"), t("hr_st_2")].map(function (s) {
      return "<button type='button' data-hr-starter='" + escapeHtml(s) + "' class='cp-starter-btn'>↳ " + escapeHtml(s) + "</button>";
    }).join("");
    box.innerHTML = "<div class='cp-empty'><h3 class='cp-empty-title'>" + escapeHtml(t("hr_empty_t")) + "</h3><p class='cp-empty-desc'>" + escapeHtml(t("hr_empty_d")) + "</p><div class='cp-starters'>" + stBtns + "</div></div>";
    box.querySelectorAll("[data-hr-starter]").forEach(function (b) {
      b.addEventListener("click", function () { startHarnessRun(b.getAttribute("data-hr-starter") || ""); });
    });
    return;
  }
  box.innerHTML = harnessRuns.map(function (run, rIdx) {
    const planHtml = run.plan && run.plan.length
      ? ("<div class='hr-card'><div class='flex items-center justify-between'><span class='font-mono text-2xs uppercase tracking-wider text-[#738196]'>" + escapeHtml(t("hr_plan_h")) + "</span></div>"
        + run.plan.map(function (st) {
          const s = String(st.status || "pending");
          return "<div class='hr-plan-item is-" + escapeHtml(s) + "'><span>" + hrPlanBadge(s) + "</span><span>" + escapeHtml(st.title || "") + "</span></div>";
        }).join("") + "</div>")
      : "";
    const toolsHtml = (run.tools || []).map(function (tl) {
      const badge = tl.pending ? "…" : (tl.ok ? "OK" : "ERR");
      const cls = tl.pending ? "text-[#4BB8E8]" : (tl.ok ? "text-[#38D399]" : "text-[#FCA5A5]");
      const detail = [tl.diff, tl.output].filter(Boolean).join("\n\n");
      return "<details class='hr-tool-row'" + (tl.diff ? " open" : "") + "><summary><span class='truncate'>" + escapeHtml(tl.name + (tl.summary ? (" · " + tl.summary) : "")) + "</span><span class='" + cls + " shrink-0'>" + badge + "</span></summary>"
        + (detail ? ("<pre class='hr-tool-pre'>" + escapeHtml(detail.slice(0, 2600)) + "</pre>") : "") + "</details>";
    }).join("");
    const apprHtml = run.approval
      ? ("<div class='hr-card hr-approval-card'><div class='font-semibold text-[#EEF2F8]'>" + escapeHtml(t("hr_appr_h") + ": " + run.approval.name) + "</div>"
        + "<pre class='hr-tool-pre'>" + escapeHtml(JSON.stringify(run.approval.arguments || {}, null, 2).slice(0, 800)) + "</pre>"
        + "<div class='flex items-center gap-2'><button type='button' data-hr-appr='1:" + escapeHtml(run.runId) + "' class='wb-btn wb-btn-sm wb-btn-primary'>" + escapeHtml(t("hr_appr_ok")) + "</button>"
        + "<button type='button' data-hr-appr='0:" + escapeHtml(run.runId) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("hr_appr_no")) + "</button></div></div>")
      : "";
    const verHtml = (run.verifies || []).map(function (v) {
      return "<div class='hr-card'><span class='" + (v.ok ? "text-[#38D399]" : "text-[#FBBF24]") + " font-mono'>" + escapeHtml((v.ok ? "✓ " + t("hr_ver_ok") : "✕ " + t("hr_ver_fail")) + " (#" + v.cycle + ")") + "</span>"
        + (v.output ? ("<pre class='hr-tool-pre'>" + escapeHtml(v.output.slice(0, 900)) + "</pre>") : "") + "</div>";
    }).join("");
    const specHtml = run.specReport
      ? ("<div class='hr-card'><span class='" + (run.specReport.passed ? "text-[#38D399]" : "text-[#FBBF24]") + " font-mono'>"
        + escapeHtml((run.specReport.passed ? "✓ Specs Verified" : "✕ Spec Gaps") + " (" + String(run.specReport.covered || 0) + "/" + String(run.specReport.checked || 0) + ")") + "</span>"
        + ((run.specReport.gaps && run.specReport.gaps.length) ? ("<pre class='hr-tool-pre'>" + escapeHtml(run.specReport.gaps.join("\n").slice(0, 700)) + "</pre>") : "")
        + (run.specReport.independent_review ? ("<pre class='hr-tool-pre'>" + escapeHtml(String(run.specReport.independent_review).slice(0, 1100)) + "</pre>") : "") + "</div>")
      : "";
    const cpHtml = run.checkpoint
      ? ("<div class='hr-card flex-row items-center justify-between flex-wrap'><span class='text-[#A0B0C8]'>" + escapeHtml(t("hr_cp_saved") + " (" + (run.checkpoint.files || []).length + ")") + "</span>"
        + "<button type='button' data-hr-rewind='" + escapeHtml(run.checkpoint.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("hr_rewind_btn")) + "</button></div>")
      : "";
    const wtHtml = run.worktree && !run.worktreeDone
      ? ("<div class='hr-card'><div class='font-semibold text-[#EEF2F8]'>" + escapeHtml(t("hr_wt_ready") + " (" + ((run.worktree.changed_files || []).length) + ")") + "</div>"
        + (run.worktree.diff ? ("<pre class='hr-tool-pre'>" + escapeHtml(run.worktree.diff.slice(0, 1400)) + "</pre>") : "")
        + "<div class='flex items-center gap-2'><button type='button' data-hr-wt-merge='" + escapeHtml(run.worktree.id) + ":" + rIdx + "' class='wb-btn wb-btn-sm wb-btn-primary'>" + escapeHtml(t("hr_wt_merge")) + "</button>"
        + "<button type='button' data-hr-wt-disc='" + escapeHtml(run.worktree.id) + ":" + rIdx + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("hr_wt_discard")) + "</button></div></div>")
      : "";
    const ansHtml = run.answer
      ? ("<div class='md-body flex flex-col gap-2'>" + (typeof formatMarkdown === "function" ? formatMarkdown(run.answer, false, 4) : escapeHtml(run.answer)) + "</div>")
      : (run.running ? ("<div class='flex items-center justify-between gap-2 text-xs font-mono text-[#738196]'><span>" + escapeHtml(t("hr_running")) + "</span><button type='button' data-hr-cancel='" + escapeHtml(run.runId) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("hr_stop")) + "</button></div>") : "");
    const cacheTag = run.cacheRead > 0 ? ("<span class='ch-badge ch-badge-ok'>" + escapeHtml(t("hr_cache_hit", { n: fmtTokens(run.cacheRead) })) + "</span>") : "";
    const meta = run.agentName ? ("<div class='cp-msg-meta flex items-center gap-1.5 flex-wrap'><span>" + escapeHtml(run.agentName) + "</span>" + cacheTag + "</div>") : "";
    const uCopy = typeof cpCopyBtnHtml === "function" ? cpCopyBtnHtml("hu:" + rIdx, "cp-user-copy") : "";
    const aCopy = (!run.running && run.answer && typeof cpCopyBtnHtml === "function") ? ("<div class='cp-msg-actions'>" + cpCopyBtnHtml("ha:" + rIdx, "") + "</div>") : "";
    return "<div class='cp-msg-user-wrap'>" + uCopy + "<div class='cp-msg-user'>" + escapeHtml(run.goal) + "</div></div><div class='cp-msg-ai'>" + meta + planHtml + toolsHtml + apprHtml + verHtml + specHtml + ansHtml + (run.error ? ("<div class='text-xs text-[#FCA5A5]'>" + escapeHtml(run.error) + "</div>") : "") + cpHtml + wtHtml + aCopy + "</div>";
  }).join("");
  bindHarnessMessageActions(box);
  if (typeof cpBindCopyButtons === "function") {
    cpBindCopyButtons(box, function (key) { const p = key.split(":"), r = harnessRuns[Number(p[1])]; return !r ? "" : (p[0] === "hu" ? r.goal : r.answer); });
  }
  if (typeof bindMarkdownLinks === "function") { bindMarkdownLinks(box, "", null); }
  box.scrollTop = box.scrollHeight;
}

function bindHarnessMessageActions(box) {
  box.querySelectorAll("[data-hr-appr]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const parts = (b.getAttribute("data-hr-appr") || "").split(":"), rid = parts[1] || "";
      const run = harnessRuns.find(function (r) { return r.runId === rid; });
      const ap = (run && run.approval) || {};
      await areaFetch("/api/harness/runs/" + encodeURIComponent(rid) + "/approve", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ approved: parts[0] === "1", call_id: ap.call_id || "", token: ap.token || "" }) });
    });
  });
  box.querySelectorAll("[data-hr-cancel]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const rid = b.getAttribute("data-hr-cancel") || "";
      if (rid) { await areaFetch("/api/harness/runs/" + encodeURIComponent(rid) + "/cancel", { method: "POST" }); }
      if (harnessAbort) { harnessAbort.abort(); }
    });
  });
  box.querySelectorAll("[data-hr-rewind]").forEach(function (b) {
    b.addEventListener("click", function () { rewindHarnessCheckpoint(b.getAttribute("data-hr-rewind") || ""); });
  });
  box.querySelectorAll("[data-hr-wt-merge]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const p = (b.getAttribute("data-hr-wt-merge") || "").split(":");
      const r = await areaFetch("/api/harness/worktrees/" + encodeURIComponent(p[0] || "") + "/merge", { method: "POST" });
      const d = await safeJson(r);
      if (r.ok && d) {
        if (harnessRuns[Number(p[1])]) { harnessRuns[Number(p[1])].worktreeDone = true; }
        renderHarnessRuns();
        showToast(t("hr_wt_merged", { n: (d.merged_files || []).length }));
        if (typeof loadWorkspaceFilesTree === "function") { loadWorkspaceFilesTree(); }
      }
    });
  });
  box.querySelectorAll("[data-hr-wt-disc]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const p = (b.getAttribute("data-hr-wt-disc") || "").split(":");
      const r = await areaFetch("/api/harness/worktrees/" + encodeURIComponent(p[0] || ""), { method: "DELETE" });
      if (r.ok) {
        if (harnessRuns[Number(p[1])]) { harnessRuns[Number(p[1])].worktreeDone = true; }
        renderHarnessRuns();
        showToast(t("hr_wt_disc_ok"));
      }
    });
  });
}

async function rewindHarnessCheckpoint(cpId) {
  if (!cpId) { return; }
  const r = await areaFetch("/api/harness/checkpoints/" + encodeURIComponent(cpId) + "/rewind", { method: "POST" });
  const d = await safeJson(r);
  if (r.ok && d) {
    showToast(t("hr_rewound", { n: (d.restored || []).length }));
    if (typeof loadHarnessStatus === "function") { loadHarnessStatus(); }
    if (typeof loadWorkspaceFilesTree === "function") { loadWorkspaceFilesTree(); }
  } else { showToast((d && d.detail) || "Rewind failed."); }
}

async function startHarnessRun(goalText) {
  const goal = String(goalText || "").trim();
  if (!goal) { return; }
  const inp = document.getElementById("cp-input");
  if (inp) { inp.value = ""; inp.style.height = "auto"; }
  const cfg = typeof cpResolveRequestConfig === "function" ? cpResolveRequestConfig() : { agentId: "saga", agentName: "Saga", provider: "ollama", model: null };
  const hist = harnessRuns.slice(-5).flatMap(function (r) {
    const out = [{ role: "user", content: r.goal }];
    if (r.answer) { out.push({ role: "assistant", content: r.answer }); }
    return out;
  });
  const ft = typeof cpActiveFileTab === "function" ? cpActiveFileTab() : null;
  const run = { runId: "", goal: goal, agentName: cfg.agentName, running: true, plan: [], tools: [], verifies: [], specReport: null, approval: null, checkpoint: null, worktree: null, worktreeDone: false, answer: "", error: "", cacheRead: 0 };
  harnessRuns.push(run);
  renderHarnessRuns();
  if (harnessAbort) { harnessAbort.abort(); }
  harnessAbort = new AbortController();
  const apiKey = typeof getApiKey === "function" ? getApiKey() : "";
  const headers = Object.assign({ "Content-Type": "application/json" }, apiKey ? { "x-api-key": apiKey } : {});
  try {
    const res = await areaFetch("/api/harness/run/stream", {
      method: "POST", headers: headers, signal: harnessAbort.signal,
      body: JSON.stringify({
        goal: goal, agent_id: cfg.agentId, provider: cfg.provider, model: cfg.model || null,
        auto_verify: Boolean((document.getElementById("hr-auto-verify") || {}).checked),
        use_worktree: Boolean((document.getElementById("hr-worktree-toggle") || {}).checked),
        sandbox_mode: Boolean((document.getElementById("hr-sandbox-toggle") || {}).checked) ? "auto" : "off",
        verify_specs: Boolean((document.getElementById("hr-specs-toggle") || {}).checked),
        open_file: ft ? String(ft.filename || "") : "", history: hist,
      }),
    });
    if (!res.ok) { const e = await safeJson(res); throw new Error((e && e.detail) || "Agent run failed."); }
    await readSseStream(res, function (ev, p) {
      if (ev === "run_start") { run.runId = p.run_id || ""; harnessActiveRunId = run.runId; run.agentName = p.agent_name || run.agentName; if (typeof inspMarkActivity === "function") { inspMarkActivity("copilot"); } }
      else if (ev === "plan_update" && Array.isArray(p.steps)) { run.plan = p.steps; }
      else if (ev === "approval_required") { run.approval = p; }
      else if (ev === "tool_start") { run.approval = null; const a = p.arguments || {}; run.tools.push({ id: p.call_id, name: p.name, summary: a.path || a.pattern || a.preset_id || a.task || "", pending: true, ok: true, output: "", diff: "" }); }
      else if (ev === "tool_done" && p.result) {
        run.approval = null;
        const hit = run.tools.find(function (x) { return x.id === p.result.call_id; });
        if (hit) { hit.pending = false; hit.ok = Boolean(p.result.ok); hit.output = p.result.output || ""; hit.diff = p.result.diff || ""; }
        else { run.tools.push({ id: p.result.call_id, name: p.result.name, summary: "", pending: false, ok: Boolean(p.result.ok), output: p.result.output || "", diff: p.result.diff || "" }); }
        if (typeof syncInspectorSidebar === "function") { syncInspectorSidebar(); }
      }
      else if (ev === "verify_cycle") { run.verifies.push(p); }
      else if (ev === "spec_verification" && p.report) { run.specReport = p.report; }
      else if (ev === "checkpoint_saved" && p.checkpoint) { run.checkpoint = p.checkpoint; }
      else if (ev === "worktree_ready" && p.worktree) { run.worktree = p.worktree; }
      else if (ev === "token") { run.answer += String(p.delta || ""); }
      else if (ev === "run_done") { run.running = false; if (!run.answer && p.answer) { run.answer = p.answer; } run.cacheRead = Number(p.cache_read_tokens || 0); if (typeof syncInspectorSidebar === "function") { syncInspectorSidebar(); } }
      else if (ev === "run_error") { run.running = false; run.error = p.error || "Agent error."; }
      renderHarnessRuns();
    }, function () { return Boolean(harnessAbort && harnessAbort.signal.aborted); });
    run.running = false;
    renderHarnessRuns();
    if (typeof loadHarnessStatus === "function") { loadHarnessStatus(); }
    if (typeof loadWorkspaceFilesTree === "function") { loadWorkspaceFilesTree(); }
    if (!run.error && run.answer && typeof handleCopilotVoiceLoopAfterAnswer === "function") { handleCopilotVoiceLoopAfterAnswer(run.answer, cfg.agentId); }
  } catch (err) {
    run.running = false;
    if (!err || err.name !== "AbortError") { run.error = (err && err.message) || "Agent run failed."; }
    renderHarnessRuns();
  }
}

function bindHarnessUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const toolsTog = document.getElementById("cp-workspace-tools-toggle");
  if (toolsTog) { toolsTog.addEventListener("change", function () { setCopilotMode(toolsTog.checked ? "agent" : "chat"); }); }
  const cpForm = document.getElementById("cp-form"), cpInp = document.getElementById("cp-input"), cpClr = document.getElementById("cp-clear-btn");
  if (cpForm) {
    cpForm.addEventListener("submit", function (e) {
      if (cpHarnessMode !== "agent") { return; }
      e.preventDefault(); e.stopImmediatePropagation();
      startHarnessRun(cpInp ? cpInp.value : "");
    }, true);
  }
  if (cpInp) {
    cpInp.addEventListener("keydown", function (e) {
      if (cpHarnessMode !== "agent") { return; }
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229) {
        e.preventDefault(); e.stopImmediatePropagation();
        startHarnessRun(cpInp.value);
      }
    }, true);
  }
  if (cpClr) {
    cpClr.addEventListener("click", function (e) {
      if (cpHarnessMode !== "agent") { return; }
      e.preventDefault(); e.stopImmediatePropagation();
      if (harnessAbort) { harnessAbort.abort(); }
      harnessRuns = [];
      renderHarnessRuns();
    }, true);
  }
  const hkBtn = document.getElementById("hr-hooks-btn"), rwBtn = document.getElementById("hr-rewind-last-btn");
  if (hkBtn) { hkBtn.addEventListener("click", function () { if (typeof openProgrammingHub === "function") { openProgrammingHub("hooks"); } }); }
  if (rwBtn) { rwBtn.addEventListener("click", function () { rewindHarnessCheckpoint(rwBtn.dataset.cpId || ""); }); }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-harness-agent", label: t("hr_cmd_agent"), sub: "Copilot · Multi-step tool loop, Auto-Verify & Rewind", kbd: "", run: function () { if (typeof setRightSidebarOpen === "function") { setRightSidebarOpen(true, "copilot"); } setCopilotMode("agent"); } }; });
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-harness-hooks", label: t("hr_cmd_hooks"), sub: "PreTool · PostTool · OnStop rules", kbd: "", run: function () { if (typeof openProgrammingHub === "function") { openProgrammingHub("hooks"); } } }; });
}
"""
