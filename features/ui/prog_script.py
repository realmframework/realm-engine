"""Client controller for Modern Programming Studio (Engineering Command Center) & REALM v2.0 Autonomy."""

PROG_SCRIPT: str = r"""
let progActiveTab = "runner", progOverview = null, autonomyState = null, progPendingApproval = null;
let progSelectedRunId = "", progRunningPreset = "", progDecFilter = "all", progDecQuery = "";
const PR_CEIL_RANK = { review_all: 0, tier_1_only: 1, tier_1_2: 2, tier_1_3_patched: 3 };
const PR_KIND_SVG = {
  test: "<svg aria-hidden='true' width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7'><path d='M9 3h6m-5 0v6l-5 9a2 2 0 0 0 1.7 3h10.6a2 2 0 0 0 1.7-3l-5-9V3'/></svg>",
  lint: "<svg aria-hidden='true' width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7'><path d='m9 12 2 2 4-4'/><circle cx='12' cy='12' r='9'/></svg>",
  typecheck: "<svg aria-hidden='true' width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7'><path d='m8 8-4 4 4 4m8-8 4 4-4 4m-2.5-10-3 12'/></svg>",
  build: "<svg aria-hidden='true' width='15' height='15' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7'><rect x='3' y='4' width='18' height='16' rx='2'/><path d='m7 10 3 3-3 3m5 0h5'/></svg>"
};

function setProgStatus(msg) { const el = document.getElementById("pr-status"); if (el && msg) { el.textContent = msg; } }
function ceilingDisplayName(cid) {
  const hit = ((autonomyState && autonomyState.ceilings) || []).find(function (c) { return c.id === cid; });
  return hit ? hit.name : (cid || "Standard REALM v2.0");
}
function syncAutonomyBadges(aut) {
  if (!aut) { return; }
  autonomyState = aut;
  const lbl = ceilingDisplayName(aut.workspace_ceiling), head = document.getElementById("pr-head-autonomy"), pop = document.getElementById("sh-pop-autonomy"), kpi = document.getElementById("pr-kpi-autonomy");
  if (head) { head.textContent = lbl; head.className = "pr-tier " + (aut.workspace_ceiling === "tier_1_3_patched" ? "is-tier_3" : (aut.workspace_ceiling === "review_all" ? "is-tier_1" : "is-tier_2")); }
  if (pop) { pop.textContent = lbl; } if (kpi) { kpi.textContent = lbl; }
}
function setProgTab(tab) {
  progActiveTab = ["runner", "services", "apilab", "decisions", "specs", "git", "autonomy", "hooks"].includes(tab) ? tab : "runner";
  document.querySelectorAll("#prog-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-pr-tab") === progActiveTab, panel = document.getElementById("pr-panel-" + (btn.getAttribute("data-pr-tab") || ""));
    btn.setAttribute("aria-selected", String(on)); btn.tabIndex = on ? 0 : -1;
    if (panel) { panel.hidden = !on; }
  });
  if (progActiveTab === "services" && typeof loadDevServices === "function") { loadDevServices(false); }
  if (progActiveTab === "apilab" && typeof loadApiLabState === "function") { loadApiLabState(); }
  if (progActiveTab === "hooks" && typeof loadHarnessStatus === "function") { loadHarnessStatus(); }
  const body = document.querySelector("#prog-modal .mem-body"); if (body) { body.scrollTop = 0; }
}
function showProgApproval(title, reason, retryFn) {
  progPendingApproval = retryFn;
  const box = document.getElementById("pr-approval-box"), tt = document.getElementById("pr-app-title"), rs = document.getElementById("pr-app-reason");
  if (box) { box.hidden = false; } if (tt) { tt.textContent = title; } if (rs) { rs.textContent = reason; }
}
function hideProgApproval() { progPendingApproval = null; const box = document.getElementById("pr-approval-box"); if (box) { box.hidden = true; } }
function currentScopeCeiling() {
  if (!autonomyState) { return "tier_1_2"; }
  const sc = (document.getElementById("pr-aut-scope") || {}).value || "workspace";
  return sc.startsWith("agent:") ? ((autonomyState.agent_ceilings && autonomyState.agent_ceilings[sc.slice(6)]) || autonomyState.workspace_ceiling || "tier_1_2") : (autonomyState.workspace_ceiling || "tier_1_2");
}
function syncAutonomyEvidenceBox() {
  const cur = currentScopeCeiling(), next = (document.getElementById("pr-aut-ceil") || {}).value || cur, evWrap = document.getElementById("pr-ev-wrap");
  if (evWrap) { evWrap.hidden = !((PR_CEIL_RANK[next] || 0) > (PR_CEIL_RANK[cur] || 0)); }
}
function formatColoredLines(raw, isDiff) {
  return String(raw || "").split("\n").map(function (ln) {
    const esc = escapeHtml(ln);
    if (isDiff) {
      if (ln.startsWith("+") && !ln.startsWith("+++")) { return "<span class='pr-line-add'>" + esc + "</span>"; }
      if (ln.startsWith("-") && !ln.startsWith("---")) { return "<span class='pr-line-del'>" + esc + "</span>"; }
      if (ln.startsWith("@@") || ln.startsWith("diff ")) { return "<span class='pr-line-hunk'>" + esc + "</span>"; }
    } else {
      if (/\b(FAILED|ERROR|Traceback|error:)\b/.test(ln)) { return "<span class='pr-line-del'>" + esc + "</span>"; }
      if (/\b(passed|All checks passed|0 errors)\b/i.test(ln)) { return "<span class='pr-line-add'>" + esc + "</span>"; }
    }
    return esc;
  }).join("\n");
}
function sendProgContextToCopilot(label, snippet, promptPrefix) {
  const modal = document.getElementById("prog-modal");
  if (modal && modal.open) { modal.close(); }
  if (typeof cpSelection !== "undefined") { cpSelection = { docId: "", filename: label, text: String(snippet || "").slice(0, 5600) }; }
  if (typeof cpRenderChips === "function") { cpRenderChips(); }
  if (typeof openCopilotForCurrentContext === "function") { openCopilotForCurrentContext(); }
  const inp = document.getElementById("cp-input");
  if (inp && promptPrefix) { inp.value = promptPrefix; inp.focus(); }
}
function renderAutonomyPanel(aut) {
  if (!aut) { return; }
  syncAutonomyBadges(aut);
  const scopeEl = document.getElementById("pr-aut-scope");
  if (scopeEl) {
    const prevVal = scopeEl.value || "workspace", agents = (typeof agentTeam !== "undefined" && Array.isArray(agentTeam)) ? agentTeam : [];
    scopeEl.innerHTML = "<option value='workspace'>" + escapeHtml(t("pr_scope_ws")) + "</option>" + agents.map(function (a) { return "<option value='agent:" + escapeHtml(a.id) + "'>" + escapeHtml(a.name) + "</option>"; }).join("");
    scopeEl.value = Array.from(scopeEl.options).some(function (o) { return o.value === prevVal; }) ? prevVal : "workspace";
  }
  const activeCeil = currentScopeCeiling(), hiddenC = document.getElementById("pr-aut-ceil"); if (hiddenC) { hiddenC.value = activeCeil; }
  const grid = document.getElementById("pr-ceil-grid");
  if (grid) {
    grid.innerHTML = (aut.ceilings || []).map(function (c) {
      return "<button type='button' class='pr-ceil-card' data-pr-ceil='" + escapeHtml(c.id) + "' aria-pressed='" + String(c.id === activeCeil) + "'><span class='pr-ceil-name'>" + escapeHtml(c.name) + "</span><span class='pr-ceil-sub'>" + escapeHtml(c.summary) + "</span></button>";
    }).join("");
    grid.querySelectorAll("[data-pr-ceil]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (hiddenC) { hiddenC.value = btn.getAttribute("data-pr-ceil") || "tier_1_2"; }
        grid.querySelectorAll("[data-pr-ceil]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
        syncAutonomyEvidenceBox();
      });
    });
  }
  syncAutonomyEvidenceBox();
  const ref = document.getElementById("pr-tiers-ref");
  if (ref) { ref.innerHTML = (aut.tiers || []).map(function (tr) { return "<div class='mem-card'><span class='pr-tier is-" + escapeHtml(tr.id) + "'>" + escapeHtml(tr.label) + "</span><p class='mem-card-copy'>" + escapeHtml(tr.rule) + "</p></div>"; }).join(""); }
  const pl = document.getElementById("pr-patch-list");
  if (pl) {
    const patches = aut.patches || [];
    pl.innerHTML = patches.length ? patches.slice(0, 20).map(function (p) {
      return "<div class='flex items-start justify-between gap-2 text-xs py-1.5 border-b border-[rgba(238,242,248,0.06)]'><div class='flex flex-col gap-0.5'><span class='font-mono text-[#4BB8E8]'>" + escapeHtml(p.scope + ": " + p.prev_ceiling + " → " + p.new_ceiling) + "</span>" + (p.evidence ? ("<span class='text-[#EEF2F8]'>" + escapeHtml(t("pr_ev_pfx") + ": " + p.evidence) + "</span>") : "") + (p.note ? ("<span class='text-[#738196]'>" + escapeHtml(p.note) + "</span>") : "") + "</div><span class='text-2xs font-mono text-[#738196] shrink-0'>" + escapeHtml((p.created_at || "").slice(0, 10)) + "</span></div>";
    }).join("") : ("<div class='text-xs text-[#738196]'>" + escapeHtml(t("pr_patches_empty")) + "</div>");
  }
}
function renderSelectedProgRun(runs) {
  const chosen = runs.find(function (r) { return r.id === progSelectedRunId; }) || runs[0] || null;
  const outEl = document.getElementById("pr-run-out"), rb = document.getElementById("pr-run-badge"), cmdEl = document.getElementById("pr-run-cmd"), fixBtn = document.getElementById("pr-fix-copilot-btn");
  if (cmdEl) { cmdEl.textContent = chosen ? chosen.command_display : ""; }
  if (outEl) { outEl.innerHTML = chosen ? formatColoredLines(chosen.output_tail || "(no output)", false) : escapeHtml(t("pr_run_empty")); }
  if (rb) { rb.textContent = chosen ? ((chosen.exit_code === 0 ? "PASS" : ("EXIT " + chosen.exit_code)) + " · " + chosen.duration_ms + "ms") : "—"; rb.className = chosen ? ("req-score " + (chosen.exit_code === 0 ? "is-good" : "is-bad")) : "mod-pill"; }
  if (fixBtn) { fixBtn.hidden = !chosen; fixBtn.textContent = (chosen && chosen.exit_code !== 0) ? "Ask Copilot to Fix →" : "Send to Copilot →"; }
  document.querySelectorAll("[data-pr-hist-id]").forEach(function (el) { el.classList.toggle("is-selected", Boolean(chosen && el.getAttribute("data-pr-hist-id") === chosen.id)); });
}
function renderProgDecisionsList(decs) {
  const dl = document.getElementById("pr-dec-list");
  if (!dl) { return; }
  const q = progDecQuery.trim().toLowerCase();
  const filtered = decs.filter(function (d) {
    if (progDecFilter !== "all" && d.status !== progDecFilter) { return false; }
    if (!q) { return true; }
    return (d.id + " " + d.subject + " " + d.what_decided + " " + (d.rests_on || "")).toLowerCase().includes(q);
  });
  dl.innerHTML = filtered.length ? filtered.map(function (d) {
    return "<article class='mem-card' data-dec-id='" + escapeHtml(d.id) + "'><div class='mem-card-top'><div class='flex items-center gap-1.5 flex-wrap'>"
      + "<span class='text-xs font-mono font-semibold text-[#4BB8E8]'>" + escapeHtml(d.id) + "</span>"
      + "<span class='req-score " + (d.status === "active" ? "is-good" : "is-warn") + "'>" + escapeHtml(d.status === "superseded" ? ("superseded → " + d.superseded_by) : "active") + "</span>"
      + "<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(d.date) + "</span></div><div class='flex items-center gap-1.5'>"
      + (d.file_name ? ("<button type='button' data-open-dec='DECISIONS/" + escapeHtml(d.file_name) + "' class='wb-btn wb-btn-sm'>Open .md</button>") : "")
      + (d.status === "active" ? ("<button type='button' data-sup-dec='" + escapeHtml(d.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("pr_btn_sup")) + "</button>") : "") + "</div></div>"
      + "<div class='mem-card-title'>" + escapeHtml(d.subject) + "</div><p class='mem-card-copy'>" + escapeHtml(d.what_decided) + "</p>"
      + "<div class='pr-adr-meta'><div class='pr-adr-field'><strong>Rests On</strong><span>" + escapeHtml(d.rests_on || "—") + "</span></div>"
      + "<div class='pr-adr-field'><strong>Reverses If</strong><span>" + escapeHtml(d.reverses_if || "—") + "</span></div>"
      + (d.review_date ? ("<div class='pr-adr-field'><strong>Review</strong><span>" + escapeHtml(d.review_date) + "</span></div>") : "") + "</div></article>";
  }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-6'>" + escapeHtml(decs.length ? "No matching decisions." : t("pr_dec_empty")) + "</div>");
  dl.querySelectorAll("[data-sup-dec]").forEach(function (b) { b.addEventListener("click", function () { const inp = document.getElementById("pr-d-sup"); if (inp) { inp.value = b.getAttribute("data-sup-dec") || ""; inp.focus(); } }); });
  dl.querySelectorAll("[data-open-dec]").forEach(function (b) {
    b.addEventListener("click", function () {
      const p = b.getAttribute("data-open-dec") || "", modal = document.getElementById("prog-modal");
      if (modal && modal.open) { modal.close(); }
      if (typeof openGitPathInTab === "function") { openGitPathInTab(p); }
    });
  });
}
function renderProgrammingHub(ov) {
  if (!ov) { return; }
  progOverview = ov;
  const setT = function (id, txt) { const el = document.getElementById(id); if (el) { el.textContent = txt; } };
  const git = ov.git || {}, runs = ov.runs || [], decs = ov.decisions || [], specs = ov.specs || [], presets = ov.presets || [];
  const latestByPreset = {};
  runs.forEach(function (r) { if (!latestByPreset[r.preset_id]) { latestByPreset[r.preset_id] = r; } });
  const cg = document.getElementById("pr-cnt-git"), cd = document.getElementById("pr-cnt-dec"), cs = document.getElementById("pr-cnt-specs"), cr = document.getElementById("pr-cnt-runs");
  if (cg) { cg.textContent = String(git.change_count || 0); cg.hidden = !(git.change_count > 0); }
  if (cd) { cd.textContent = String(decs.length); cd.hidden = !decs.length; }
  if (cs) { cs.textContent = String(specs.length); cs.hidden = !specs.length; }
  if (cr) { cr.textContent = String(presets.length); cr.hidden = !presets.length; }
  // Hero KPI strip
  setT("pr-kpi-branch", git.is_repo ? (git.branch || "HEAD") : "No Git Repo");
  setT("pr-kpi-branch-sub", git.is_repo ? (git.clean ? "Working tree clean · ready to branch or ship" : (git.change_count + " uncommitted file(s) ready for review")) : (ov.cwd || "Link a repo folder"));
  const gDot = document.getElementById("pr-kpi-git-dot");
  if (gDot) { gDot.textContent = git.is_repo ? (git.clean ? "Clean" : (git.change_count + " modified")) : "Offline"; gDot.className = "ch-badge " + (git.is_repo && git.clean ? "ch-badge-ok" : (git.is_repo ? "ch-badge-pend" : "")); }
  const passN = Object.values(latestByPreset).filter(function (r) { return r.exit_code === 0; }).length;
  const failN = Object.values(latestByPreset).filter(function (r) { return r.exit_code !== 0; }).length;
  setT("pr-kpi-checks", runs.length ? (failN ? (failN + " Failing · " + passN + " Passing") : (passN + " / " + presets.length + " Passing")) : (presets.length + " Presets Ready"));
  setT("pr-kpi-checks-sub", runs[0] ? ("Last run: " + runs[0].command_display + " (" + runs[0].duration_ms + "ms)") : "Click Run All Checks or any preset card below.");
  const cBadge = document.getElementById("pr-kpi-check-badge");
  if (cBadge) { cBadge.textContent = failN ? "Attention" : (passN ? "Passing" : "Idle"); cBadge.className = "ch-badge " + (failN ? "soc-score-lo" : (passN ? "ch-badge-ok" : "")); }
  const actAdrs = decs.filter(function (d) { return d.status === "active"; }).length;
  setT("pr-kpi-adrs", actAdrs + " Active" + (decs.length > actAdrs ? (" · " + (decs.length - actAdrs) + " Superseded") : ""));
  setT("pr-cwd-pill", ov.cwd || "");
  // Preset cards
  const prRow = document.getElementById("pr-presets-row");
  if (prRow) {
    prRow.innerHTML = presets.map(function (p) {
      const last = latestByPreset[p.id], busy = progRunningPreset === p.id;
      const cls = busy ? " is-running" : (last ? (last.exit_code === 0 ? " is-pass" : " is-fail") : "");
      const stTxt = busy ? "Running…" : (last ? ((last.exit_code === 0 ? "PASS" : ("EXIT " + last.exit_code)) + " · " + last.duration_ms + "ms") : "Not run yet");
      const stCls = last ? (last.exit_code === 0 ? "ch-badge ch-badge-ok" : "ch-badge soc-score-lo") : "ch-badge";
      return "<div class='pr-preset-card" + cls + "'><div class='pr-preset-head'><span class='pr-preset-name'>" + (PR_KIND_SVG[p.kind] || PR_KIND_SVG.build) + "<span class='truncate'>" + escapeHtml(p.name) + "</span></span><span class='pr-tier is-" + escapeHtml(p.tier) + "'>" + escapeHtml(p.kind) + "</span></div>"
        + "<code class='pr-preset-cmd' title='" + escapeHtml(p.display) + "'>$ " + escapeHtml(p.display) + "</code>"
        + "<div class='pr-preset-foot'><span class='" + stCls + "'>" + escapeHtml(stTxt) + "</span>"
        + "<button type='button' class='pr-run-btn' data-pr-run='" + escapeHtml(p.id) + "'" + (progRunningPreset ? " disabled" : "") + ">" + (busy ? "Running…" : "▶ Run") + "</button></div></div>";
    }).join("");
    prRow.querySelectorAll("[data-pr-run]").forEach(function (b) { b.addEventListener("click", function () { executeProgPreset(b.getAttribute("data-pr-run") || "", false); }); });
  }
  const rl = document.getElementById("pr-runs-list");
  if (rl) {
    rl.innerHTML = runs.length ? runs.slice(0, 14).map(function (r) {
      return "<button type='button' data-pr-hist-id='" + escapeHtml(r.id) + "' class='pr-run-item'><span class='font-mono truncate'>" + escapeHtml(r.command_display) + "</span>"
        + "<span class='req-score shrink-0 " + (r.exit_code === 0 ? "is-good" : "is-bad") + "'>" + (r.exit_code === 0 ? "PASS" : ("E" + r.exit_code)) + " · " + r.duration_ms + "ms</span></button>";
    }).join("") : ("<span class='text-xs text-[#738196]'>" + escapeHtml(t("pr_run_empty")) + "</span>");
    rl.querySelectorAll("[data-pr-hist-id]").forEach(function (b) { b.addEventListener("click", function () { progSelectedRunId = b.getAttribute("data-pr-hist-id") || ""; renderSelectedProgRun(runs); }); });
  }
  if (!progSelectedRunId || !runs.some(function (r) { return r.id === progSelectedRunId; })) { progSelectedRunId = runs[0] ? runs[0].id : ""; }
  renderSelectedProgRun(runs);
  // Repository Bridge
  setT("pr-git-branch", git.is_repo ? ("git:" + git.branch + (git.clean ? " ✓" : (" (" + git.change_count + ")"))) : t("pr_no_git"));
  setT("pr-git-cwd", ov.cwd || "");
  const gf = document.getElementById("pr-git-files");
  if (gf) {
    gf.innerHTML = (git.changes || []).length ? git.changes.map(function (c) {
      return "<button type='button' class='pr-file-btn' data-pr-git-file='" + escapeHtml(c.path) + "'><span class='pr-tier is-tier_2'>" + escapeHtml(c.status) + "</span><span class='truncate'>" + escapeHtml(c.path) + "</span><span class='ml-auto text-2xs text-[#4BB8E8]'>Diff →</span></button>";
    }).join("") : ("<span class='text-xs text-[#738196]'>" + escapeHtml(git.is_repo ? t("pr_git_clean") : t("pr_no_git")) + "</span>");
    gf.querySelectorAll("[data-pr-git-file]").forEach(function (b) {
      b.addEventListener("click", function () {
        const modal = document.getElementById("prog-modal"); if (modal && modal.open) { modal.close(); }
        if (typeof openGitDiffTab === "function") { openGitDiffTab({ path: b.getAttribute("data-pr-git-file") || "", staged: false, commit: "" }); }
      });
    });
  }
  const gc = document.getElementById("pr-git-commits");
  if (gc) { gc.innerHTML = (git.commits || []).length ? git.commits.map(function (c) { return "<div class='flex items-center gap-2'><span class='font-mono text-[#4BB8E8]'>" + escapeHtml(c.hash) + "</span><span class='truncate text-[#EEF2F8]'>" + escapeHtml(c.subject) + "</span><span class='ml-auto text-2xs font-mono text-[#738196] shrink-0'>" + escapeHtml(c.date) + "</span></div>"; }).join("") : "<span class='text-[#738196]'>—</span>"; }
  const dPre = document.getElementById("pr-diff-pre");
  if (dPre) { dPre.innerHTML = git.diff ? formatColoredLines(git.diff, true) : escapeHtml(t("pr_diff_empty")); }
  renderProgDecisionsList(decs);
  const sl = document.getElementById("pr-specs-list");
  if (sl) {
    sl.innerHTML = specs.length ? specs.map(function (s) {
      return "<article class='mem-card' data-pr-spec='" + escapeHtml(s.id) + "'><div class='mem-card-top'><div class='flex items-center gap-1.5 flex-wrap'><span class='text-xs font-mono font-semibold text-[#4BB8E8]'>" + escapeHtml(s.id) + "</span><span class='req-prio is-" + escapeHtml(s.priority) + "'>" + escapeHtml(s.priority) + "</span></div>"
        + "<button type='button' data-gen-spec='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("pr_gen_brief")) + "</button></div>"
        + "<div class='mem-card-title'>" + escapeHtml(s.title) + "</div><p class='mem-card-copy'>" + escapeHtml(s.statement) + "</p></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-6'>" + escapeHtml(t("pr_specs_empty")) + "</div>");
    sl.querySelectorAll("[data-gen-spec]").forEach(function (b) { b.addEventListener("click", function () { loadSpecHandoff(b.getAttribute("data-gen-spec") || ""); }); });
  }
  if (ov.autonomy) { renderAutonomyPanel(ov.autonomy); }
}
async function loadProgrammingOverview() { try { const r = await fetch("/api/programming"), d = await safeJson(r); if (r.ok && d) { renderProgrammingHub(d); } } catch (_e) {} }
async function loadAutonomyState() { try { const r = await fetch("/api/autonomy"), d = await safeJson(r); if (r.ok && d) { renderAutonomyPanel(d); } } catch (_e) {} }
async function executeProgPreset(presetId, approved) {
  hideProgApproval(); progRunningPreset = presetId;
  if (progOverview) { renderProgrammingHub(progOverview); }
  setProgStatus(t("pr_running"));
  const aid = typeof activeAgentId !== "undefined" ? activeAgentId : "";
  try {
    const r = await fetch("/api/programming/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ preset_id: presetId, approved: Boolean(approved), agent_id: aid }) });
    const d = await safeJson(r);
    if (d && d.needs_approval) { showProgApproval(t("pr_app_needed"), (d.gate && d.gate.reason) || "", function () { executeProgPreset(presetId, true); }); setProgStatus(t("pr_app_needed")); return false; }
    if (!r.ok) { setProgStatus((d && d.detail) || "Run failed."); return false; }
    if (d && d.run && d.run.id) { progSelectedRunId = d.run.id; }
    if (d && d.overview) { renderProgrammingHub(d.overview); }
    setProgStatus(t("pr_run_done"));
    return Boolean(d && d.run && d.run.exit_code === 0);
  } finally { progRunningPreset = ""; if (progOverview) { renderProgrammingHub(progOverview); } }
}
async function runAllProgPresets() {
  const presets = (progOverview && progOverview.presets) || [];
  if (!presets.length || progRunningPreset) { return; }
  for (let i = 0; i < presets.length; i++) { await executeProgPreset(presets[i].id, false); }
}
async function submitProgCommit(approved) {
  const msg = ((document.getElementById("pr-commit-msg") || {}).value || "").trim();
  if (msg.length < 3) { return; }
  hideProgApproval();
  const r = await fetch("/api/programming/commit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: msg, approved: Boolean(approved), agent_id: typeof activeAgentId !== "undefined" ? activeAgentId : "" }) }), d = await safeJson(r);
  if (d && d.needs_approval) { showProgApproval(t("pr_app_t3"), (d.gate && d.gate.reason) || "", function () { submitProgCommit(true); }); setProgStatus(t("pr_app_t3")); return; }
  if (!r.ok) { setProgStatus((d && d.detail) || "Commit failed."); return; }
  const inp = document.getElementById("pr-commit-msg"); if (inp) { inp.value = ""; }
  if (d && d.overview) { renderProgrammingHub(d.overview); }
  if (d && d.git && typeof renderGitSidebar === "function") { renderGitSidebar(d.git); }
  setProgStatus(t("pr_commit_ok"));
}
async function loadSpecHandoff(reqId) {
  const r = await fetch("/api/programming/spec-handoff/" + encodeURIComponent(reqId)), d = await safeJson(r);
  if (r.ok && d) {
    const ch = document.getElementById("pr-sp-checklist"), st = document.getElementById("pr-sp-stub");
    if (ch) { ch.textContent = d.checklist_md || ""; } if (st) { st.textContent = d.test_stub_py || ""; }
    setProgStatus(t("pr_spec_ok"));
  }
}
async function openProgrammingHub(tab, scope) {
  const isAutOnly = tab === "autonomy" || tab === "hooks";
  if (!isAutOnly && typeof isModuleEnabled === "function" && !isModuleEnabled("programming")) { if (typeof openModulesHub === "function") { openModulesHub(); } return; }
  const modal = document.getElementById("prog-modal"); if (!modal) { return; }
  hideProgApproval(); setProgTab(tab || progActiveTab || "runner");
  if (isAutOnly && typeof isModuleEnabled === "function" && !isModuleEnabled("programming")) { await loadAutonomyState(); } else { await loadProgrammingOverview(); }
  if (tab === "hooks" && typeof loadHarnessStatus === "function") { await loadHarnessStatus(); }
  if (scope) { const sc = document.getElementById("pr-aut-scope"); if (sc && Array.from(sc.options).some(function (o) { return o.value === scope; })) { sc.value = scope; if (autonomyState) { renderAutonomyPanel(autonomyState); } } }
  if (!modal.open) { modal.showModal(); }
}
function bindProgUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  loadAutonomyState();
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-programming", mod: "programming", label: t("pr_title"), sub: "Tests, Linters, ADRs & Spec-to-Code", kbd: "", run: function () { openProgrammingHub("runner"); } }; });
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-autonomy", label: t("pr_t_aut"), sub: "REALM v2.0 Tier 1–3 Boundaries & Patches", kbd: "", run: function () { openProgrammingHub("autonomy"); } }; });
  const modal = document.getElementById("prog-modal"), onC = function (id, fn) { const b = document.getElementById(id); if (b) { b.addEventListener("click", fn); } };
  const closeMod = function () { if (modal && modal.open) { modal.close(); } };
  onC("rail-prog-btn", function () { openProgrammingHub("runner"); });
  onC("pr-head-autonomy", function () { setProgTab("autonomy"); });
  onC("sh-pop-autonomy-btn", function () { if (typeof closeShellPopovers === "function") { closeShellPopovers(); } openProgrammingHub("autonomy"); });
  onC("close-prog-modal", closeMod); onC("pr-done-btn", closeMod);
  document.querySelectorAll("#prog-tablist [role='tab']").forEach(function (b) { b.addEventListener("click", function () { setProgTab(b.getAttribute("data-pr-tab") || "runner"); }); });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#prog-tablist [role='tab']", function (b) { setProgTab(b.getAttribute("data-pr-tab") || "runner"); }); }
  const openSc = function () { closeMod(); if (typeof setActiveRailSection === "function") { setActiveRailSection("git", true); } };
  onC("pr-open-git-sidebar-btn", openSc); onC("pr-git-open-sc-btn", openSc); onC("pr-run-all-btn", runAllProgPresets);
  onC("pr-jump-adr-btn", function () { setProgTab("decisions"); const s = document.getElementById("pr-d-subj"); if (s) { s.focus(); } });
  onC("pr-jump-aut-btn", function () { setProgTab("autonomy"); });
  onC("pr-open-term-btn", function () { closeMod(); if (typeof toggleBottomPanel === "function") { toggleBottomPanel("terminal"); } });
  onC("pr-open-req-studio-btn", function () { closeMod(); if (typeof openRequirementsHub === "function") { openRequirementsHub(); } });
  onC("pr-runner-refresh", loadProgrammingOverview); onC("pr-git-refresh", loadProgrammingOverview);
  onC("pr-app-cancel", hideProgApproval); onC("pr-app-confirm", function () { const fn = progPendingApproval; hideProgApproval(); if (fn) { fn(); } });
  onC("pr-copy-out-btn", async function () { if (typeof copyTextSafe === "function" && await copyTextSafe((document.getElementById("pr-run-out") || {}).textContent || "")) { setProgStatus(t("pr_copied")); } });
  onC("pr-fix-copilot-btn", function () {
    const runs = (progOverview && progOverview.runs) || [], r = runs.find(function (x) { return x.id === progSelectedRunId; }) || runs[0];
    if (r) { sendProgContextToCopilot("Check: " + r.command_display, "$ " + r.command_display + " (exit " + r.exit_code + ")\n\n" + (r.output_tail || ""), r.exit_code !== 0 ? "Analyze and fix this failing check:" : "Review this check output:"); }
  });
  onC("pr-send-spec-copilot", function () {
    const brief = ((document.getElementById("pr-sp-checklist") || {}).textContent || "").trim(), stub = ((document.getElementById("pr-sp-stub") || {}).textContent || "").trim();
    if (brief) { sendProgContextToCopilot("Spec-to-Code Brief", brief + (stub ? ("\n\n```python\n" + stub + "\n```") : ""), "Implement this Warrior Execution Brief cleanly:"); }
  });
  document.querySelectorAll("[data-pr-dec-f]").forEach(function (b) {
    b.addEventListener("click", function () { progDecFilter = b.getAttribute("data-pr-dec-f") || "all"; document.querySelectorAll("[data-pr-dec-f]").forEach(function (x) { x.classList.toggle("is-on", x === b); }); if (progOverview) { renderProgDecisionsList(progOverview.decisions || []); } });
  });
  const dSearch = document.getElementById("pr-dec-search");
  if (dSearch) { dSearch.addEventListener("input", function () { progDecQuery = dSearch.value || ""; if (progOverview) { renderProgDecisionsList(progOverview.decisions || []); } }); }
  const cForm = document.getElementById("pr-commit-form"); if (cForm) { cForm.addEventListener("submit", function (e) { e.preventDefault(); submitProgCommit(false); }); }
  const valS = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
  const dForm = document.getElementById("pr-dec-form");
  if (dForm) {
    dForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valS("pr-d-subj") || !valS("pr-d-what") || !valS("pr-d-rests") || !valS("pr-d-rev")) { return; }
      const r = await fetch("/api/programming/decisions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ subject: valS("pr-d-subj"), what_decided: valS("pr-d-what"), rests_on: valS("pr-d-rests"), reverses_if: valS("pr-d-rev"), review_date: valS("pr-d-when"), supersedes_id: valS("pr-d-sup") }) }), d = await safeJson(r);
      if (!r.ok) { setProgStatus((d && d.detail) || "Failed."); return; }
      ["pr-d-subj", "pr-d-what", "pr-d-rests", "pr-d-rev", "pr-d-when", "pr-d-sup"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } });
      if (d && d.overview) { renderProgrammingHub(d.overview); }
      setProgStatus(t("pr_dec_saved"));
    });
  }
  const scSel = document.getElementById("pr-aut-scope"); if (scSel) { scSel.addEventListener("change", function () { if (autonomyState) { renderAutonomyPanel(autonomyState); } }); }
  const aForm = document.getElementById("pr-aut-form");
  if (aForm) {
    aForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const r = await fetch("/api/autonomy/patch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scope: valS("pr-aut-scope") || "workspace", new_ceiling: valS("pr-aut-ceil") || "tier_1_2", evidence: valS("pr-aut-ev"), note: valS("pr-aut-note") }) }), d = await safeJson(r);
      if (!r.ok) { setProgStatus((d && d.detail) || "Patch rejected."); return; }
      ["pr-aut-ev", "pr-aut-note"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } });
      if (d && d.autonomy) { if (progOverview) { progOverview.autonomy = d.autonomy; } renderAutonomyPanel(d.autonomy); if (typeof renderAgentRoster === "function") { renderAgentRoster(); } }
      setProgStatus(t("pr_patch_ok"));
    });
  }
  [["pr-copy-brief", "pr-sp-checklist"], ["pr-copy-stub", "pr-sp-stub"]].forEach(function (pair) {
    onC(pair[0], async function () { if (typeof copyTextSafe === "function" && await copyTextSafe((document.getElementById(pair[1]) || {}).textContent || "")) { setProgStatus(t("pr_copied")); } });
  });
}
"""
