"""Client controller for Programming Studio (Warrior + Mage) & REALM v2.0 Autonomy Engine."""

PROG_SCRIPT: str = r"""
let progActiveTab = "git";
let progOverview = null;
let autonomyState = null;
let progPendingApproval = null;
const PR_CEIL_RANK = { review_all: 0, tier_1_only: 1, tier_1_2: 2, tier_1_3_patched: 3 };

function setProgStatus(msg) { const el = document.getElementById("pr-status"); if (el && msg) { el.textContent = msg; } }

function ceilingDisplayName(cid) {
  const list = (autonomyState && autonomyState.ceilings) || [];
  const hit = list.find(function (c) { return c.id === cid; });
  return hit ? hit.name : (cid || "Standard REALM v2.0");
}

function syncAutonomyBadges(aut) {
  if (!aut) { return; }
  autonomyState = aut;
  const lbl = ceilingDisplayName(aut.workspace_ceiling);
  const head = document.getElementById("pr-head-autonomy");
  if (head) { head.textContent = lbl; head.className = "pr-tier " + (aut.workspace_ceiling === "tier_1_3_patched" ? "is-tier_3" : (aut.workspace_ceiling === "review_all" ? "is-tier_1" : "is-tier_2")); }
  const pop = document.getElementById("sh-pop-autonomy");
  if (pop) { pop.textContent = lbl; }
}

function setProgTab(tab) {
  const safe = ["git", "runner", "decisions", "specs", "autonomy", "hooks"].includes(tab) ? tab : "git";
  progActiveTab = safe;
  document.querySelectorAll("#prog-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-pr-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    const panel = document.getElementById("pr-panel-" + (btn.getAttribute("data-pr-tab") || ""));
    if (panel) { panel.hidden = !on; }
  });
  if (safe === "hooks" && typeof loadHarnessStatus === "function") { loadHarnessStatus(); }
  const body = document.querySelector("#prog-modal .mem-body"); if (body) { body.scrollTop = 0; }
}

function showProgApproval(title, reason, retryFn) {
  progPendingApproval = retryFn;
  const box = document.getElementById("pr-approval-box");
  if (box) { box.hidden = false; }
  const tt = document.getElementById("pr-app-title"), rs = document.getElementById("pr-app-reason");
  if (tt) { tt.textContent = title; } if (rs) { rs.textContent = reason; }
}

function hideProgApproval() {
  progPendingApproval = null;
  const box = document.getElementById("pr-approval-box");
  if (box) { box.hidden = true; }
}

function currentScopeCeiling() {
  if (!autonomyState) { return "tier_1_2"; }
  const sc = (document.getElementById("pr-aut-scope") || {}).value || "workspace";
  if (sc.startsWith("agent:")) {
    const aid = sc.slice(6);
    return (autonomyState.agent_ceilings && autonomyState.agent_ceilings[aid]) || autonomyState.workspace_ceiling || "tier_1_2";
  }
  return autonomyState.workspace_ceiling || "tier_1_2";
}

function syncAutonomyEvidenceBox() {
  const cur = currentScopeCeiling();
  const next = (document.getElementById("pr-aut-ceil") || {}).value || cur;
  const evWrap = document.getElementById("pr-ev-wrap");
  if (evWrap) { evWrap.hidden = !((PR_CEIL_RANK[next] || 0) > (PR_CEIL_RANK[cur] || 0)); }
}

function renderAutonomyPanel(aut) {
  if (!aut) { return; }
  syncAutonomyBadges(aut);
  const scopeEl = document.getElementById("pr-aut-scope");
  if (scopeEl) {
    const prevVal = scopeEl.value || "workspace";
    const agents = (typeof agentTeam !== "undefined" && Array.isArray(agentTeam)) ? agentTeam : [];
    scopeEl.innerHTML = "<option value='workspace'>" + escapeHtml(t("pr_scope_ws")) + "</option>"
      + agents.map(function (a) { return "<option value='agent:" + escapeHtml(a.id) + "'>" + escapeHtml(a.name) + "</option>"; }).join("");
    scopeEl.value = Array.from(scopeEl.options).some(function (o) { return o.value === prevVal; }) ? prevVal : "workspace";
  }
  const activeCeil = currentScopeCeiling();
  const hiddenC = document.getElementById("pr-aut-ceil"); if (hiddenC) { hiddenC.value = activeCeil; }
  const grid = document.getElementById("pr-ceil-grid");
  if (grid) {
    grid.innerHTML = (aut.ceilings || []).map(function (c) {
      return "<button type='button' class='pr-ceil-card' data-pr-ceil='" + escapeHtml(c.id) + "' aria-pressed='" + String(c.id === activeCeil) + "'>"
        + "<span class='pr-ceil-name'>" + escapeHtml(c.name) + "</span><span class='pr-ceil-sub'>" + escapeHtml(c.summary) + "</span></button>";
    }).join("");
    grid.querySelectorAll("[data-pr-ceil]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const picked = btn.getAttribute("data-pr-ceil") || "tier_1_2";
        if (hiddenC) { hiddenC.value = picked; }
        grid.querySelectorAll("[data-pr-ceil]").forEach(function (b) { b.setAttribute("aria-pressed", String(b === btn)); });
        syncAutonomyEvidenceBox();
      });
    });
  }
  syncAutonomyEvidenceBox();
  const ref = document.getElementById("pr-tiers-ref");
  if (ref) {
    ref.innerHTML = (aut.tiers || []).map(function (tr) {
      return "<div class='mem-card'><span class='pr-tier is-" + escapeHtml(tr.id) + "'>" + escapeHtml(tr.label) + "</span><p class='mem-card-copy'>" + escapeHtml(tr.rule) + "</p></div>";
    }).join("");
  }
  const pl = document.getElementById("pr-patch-list");
  if (pl) {
    const patches = aut.patches || [];
    pl.innerHTML = patches.length ? patches.slice(0, 20).map(function (p) {
      return "<div class='flex items-start justify-between gap-2 text-xs py-1.5 border-b border-[rgba(238,242,248,0.06)]'>"
        + "<div class='flex flex-col gap-0.5'><span class='font-mono text-[#4BB8E8]'>" + escapeHtml(p.scope + ": " + p.prev_ceiling + " → " + p.new_ceiling) + "</span>"
        + (p.evidence ? ("<span class='text-[#EEF2F8]'>" + escapeHtml(t("pr_ev_pfx") + ": " + p.evidence) + "</span>") : "")
        + (p.note ? ("<span class='text-[#738196]'>" + escapeHtml(p.note) + "</span>") : "") + "</div>"
        + "<span class='text-2xs font-mono text-[#738196] shrink-0'>" + escapeHtml((p.created_at || "").slice(0, 10)) + "</span></div>";
    }).join("") : ("<div class='text-xs text-[#738196]'>" + escapeHtml(t("pr_patches_empty")) + "</div>");
  }
}

function renderProgrammingHub(ov) {
  if (!ov) { return; }
  progOverview = ov;
  const setT = function (id, txt) { const el = document.getElementById(id); if (el) { el.textContent = txt; } };
  const git = ov.git || {}, runs = ov.runs || [], decs = ov.decisions || [], specs = ov.specs || [];
  const cg = document.getElementById("pr-cnt-git"), cd = document.getElementById("pr-cnt-dec"), cs = document.getElementById("pr-cnt-specs");
  if (cg) { cg.textContent = String(git.change_count || 0); cg.hidden = !(git.change_count > 0); }
  if (cd) { cd.textContent = String(decs.length); cd.hidden = !decs.length; }
  if (cs) { cs.textContent = String(specs.length); cs.hidden = !specs.length; }

  setT("pr-git-branch", git.is_repo ? ("git:" + git.branch + (git.clean ? " ✓" : (" (" + git.change_count + ")"))) : t("pr_no_git"));
  setT("pr-git-cwd", ov.cwd || "");
  const gf = document.getElementById("pr-git-files");
  if (gf) {
    gf.innerHTML = (git.changes || []).length ? git.changes.map(function (c) {
      return "<div class='flex items-center gap-2'><span class='pr-tier is-tier_2'>" + escapeHtml(c.status) + "</span><span class='truncate'>" + escapeHtml(c.path) + "</span></div>";
    }).join("") : ("<span class='text-[#738196] font-sans'>" + escapeHtml(git.is_repo ? t("pr_git_clean") : t("pr_no_git")) + "</span>");
  }
  const gc = document.getElementById("pr-git-commits");
  if (gc) {
    gc.innerHTML = (git.commits || []).length ? git.commits.map(function (c) {
      return "<div class='flex items-center gap-2'><span class='font-mono text-[#4BB8E8]'>" + escapeHtml(c.hash) + "</span><span class='truncate text-[#EEF2F8]'>" + escapeHtml(c.subject) + "</span><span class='ml-auto text-2xs font-mono text-[#738196]'>" + escapeHtml(c.date) + "</span></div>";
    }).join("") : ("<span class='text-[#738196]'>—</span>");
  }
  setT("pr-diff-pre", git.diff || t("pr_diff_empty"));

  const prRow = document.getElementById("pr-presets-row");
  if (prRow) {
    prRow.innerHTML = (ov.presets || []).map(function (p) {
      return "<button type='button' class='pr-preset-btn' data-pr-run='" + escapeHtml(p.id) + "'><span class='pr-tier is-" + escapeHtml(p.tier) + "'>" + escapeHtml(p.tier.replace("_", " ")) + "</span><span>" + escapeHtml(p.name) + "</span></button>";
    }).join("");
    prRow.querySelectorAll("[data-pr-run]").forEach(function (b) { b.addEventListener("click", function () { executeProgPreset(b.getAttribute("data-pr-run") || "", false); }); });
  }
  const latestRun = runs[0] || null;
  setT("pr-run-out", latestRun ? (latestRun.output_tail || "(no output)") : t("pr_run_empty"));
  const rb = document.getElementById("pr-run-badge");
  if (rb) { rb.textContent = latestRun ? ((latestRun.exit_code === 0 ? "PASS" : ("EXIT " + latestRun.exit_code)) + " · " + latestRun.duration_ms + "ms") : "—"; rb.className = latestRun ? ("req-score " + (latestRun.exit_code === 0 ? "is-good" : "is-bad")) : "mod-pill"; }
  const rl = document.getElementById("pr-runs-list");
  if (rl) {
    rl.innerHTML = runs.length ? runs.slice(0, 12).map(function (r) {
      return "<div class='flex items-center justify-between gap-2 text-xs py-1 border-b border-[rgba(238,242,248,0.06)]'><span class='font-mono truncate'>" + escapeHtml(r.command_display) + "</span>"
        + "<span class='req-score " + (r.exit_code === 0 ? "is-good" : "is-bad") + "'>" + (r.exit_code === 0 ? "0" : r.exit_code) + " · " + r.duration_ms + "ms</span></div>";
    }).join("") : ("<span class='text-xs text-[#738196]'>" + escapeHtml(t("pr_run_empty")) + "</span>");
  }

  const dl = document.getElementById("pr-dec-list");
  if (dl) {
    dl.innerHTML = decs.length ? decs.map(function (d) {
      return "<article class='mem-card' data-dec-id='" + escapeHtml(d.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-1.5 flex-wrap'><span class='text-xs font-mono font-semibold text-[#4BB8E8]'>" + escapeHtml(d.id) + "</span>"
        + "<span class='req-score " + (d.status === "active" ? "is-good" : "is-warn") + "'>" + escapeHtml(d.status === "superseded" ? ("superseded → " + d.superseded_by) : "active") + "</span>"
        + "<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(d.date) + "</span></div>"
        + (d.status === "active" ? ("<button type='button' data-sup-dec='" + escapeHtml(d.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("pr_btn_sup")) + "</button>") : "") + "</div>"
        + "<div class='mem-card-title'>" + escapeHtml(d.subject) + "</div>"
        + "<p class='mem-card-copy'>" + escapeHtml(d.what_decided) + "</p>"
        + "<span class='text-2xs font-mono text-[#738196]'>DECISIONS/" + escapeHtml(d.file_name) + "</span></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-6'>" + escapeHtml(t("pr_dec_empty")) + "</div>");
    dl.querySelectorAll("[data-sup-dec]").forEach(function (b) {
      b.addEventListener("click", function () { const inp = document.getElementById("pr-d-sup"); if (inp) { inp.value = b.getAttribute("data-sup-dec") || ""; inp.focus(); } });
    });
  }

  const sl = document.getElementById("pr-specs-list");
  if (sl) {
    sl.innerHTML = specs.length ? specs.map(function (s) {
      return "<article class='mem-card' data-pr-spec='" + escapeHtml(s.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-1.5 flex-wrap'><span class='text-xs font-mono font-semibold text-[#4BB8E8]'>" + escapeHtml(s.id) + "</span><span class='req-prio is-" + escapeHtml(s.priority) + "'>" + escapeHtml(s.priority) + "</span></div>"
        + "<button type='button' data-gen-spec='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("pr_gen_brief")) + "</button></div>"
        + "<div class='mem-card-title'>" + escapeHtml(s.title) + "</div><p class='mem-card-copy'>" + escapeHtml(s.statement) + "</p></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-6'>" + escapeHtml(t("pr_specs_empty")) + "</div>");
    sl.querySelectorAll("[data-gen-spec]").forEach(function (b) { b.addEventListener("click", function () { loadSpecHandoff(b.getAttribute("data-gen-spec") || ""); }); });
  }
  if (ov.autonomy) { renderAutonomyPanel(ov.autonomy); }
}

async function loadProgrammingOverview() {
  try {
    const r = await fetch("/api/programming"), d = await safeJson(r);
    if (r.ok && d) { renderProgrammingHub(d); }
  } catch (_e) {}
}

async function loadAutonomyState() {
  try {
    const r = await fetch("/api/autonomy"), d = await safeJson(r);
    if (r.ok && d) { renderAutonomyPanel(d); }
  } catch (_e) {}
}

async function executeProgPreset(presetId, approved) {
  hideProgApproval();
  setProgStatus(t("pr_running"));
  const aid = typeof activeAgentId !== "undefined" ? activeAgentId : "";
  const r = await fetch("/api/programming/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ preset_id: presetId, approved: Boolean(approved), agent_id: aid }) });
  const d = await safeJson(r);
  if (d && d.needs_approval) {
    showProgApproval(t("pr_app_needed"), (d.gate && d.gate.reason) || "", function () { executeProgPreset(presetId, true); });
    setProgStatus(t("pr_app_needed"));
    return;
  }
  if (!r.ok) { setProgStatus((d && d.detail) || "Run failed."); return; }
  if (d && d.overview) { renderProgrammingHub(d.overview); }
  setProgStatus(t("pr_run_done"));
}

async function submitProgCommit(approved) {
  const msg = ((document.getElementById("pr-commit-msg") || {}).value || "").trim();
  if (msg.length < 3) { return; }
  hideProgApproval();
  const aid = typeof activeAgentId !== "undefined" ? activeAgentId : "";
  const r = await fetch("/api/programming/commit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: msg, approved: Boolean(approved), agent_id: aid }) });
  const d = await safeJson(r);
  if (d && d.needs_approval) {
    showProgApproval(t("pr_app_t3"), (d.gate && d.gate.reason) || "", function () { submitProgCommit(true); });
    setProgStatus(t("pr_app_t3"));
    return;
  }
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
    if (ch) { ch.textContent = d.checklist_md || ""; }
    if (st) { st.textContent = d.test_stub_py || ""; }
    setProgStatus(t("pr_spec_ok"));
  }
}

async function openProgrammingHub(tab, scope) {
  const isAutOnly = tab === "autonomy" || tab === "hooks";
  if (!isAutOnly && typeof isModuleEnabled === "function" && !isModuleEnabled("programming")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("prog-modal");
  if (!modal) { return; }
  hideProgApproval();
  setProgTab(tab || progActiveTab || "git");
  if (isAutOnly && typeof isModuleEnabled === "function" && !isModuleEnabled("programming")) {
    await loadAutonomyState();
    if (tab === "hooks" && typeof loadHarnessStatus === "function") { await loadHarnessStatus(); }
  } else {
    await loadProgrammingOverview();
    if (tab === "hooks" && typeof loadHarnessStatus === "function") { await loadHarnessStatus(); }
  }
  if (scope) {
    const sc = document.getElementById("pr-aut-scope");
    if (sc && Array.from(sc.options).some(function (o) { return o.value === scope; })) { sc.value = scope; if (autonomyState) { renderAutonomyPanel(autonomyState); } }
  }
  if (!modal.open) { modal.showModal(); }
}

function bindProgUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  loadAutonomyState();
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-programming", mod: "programming", label: t("pr_title"), sub: "Warrior + Mage · Git, Tests & DECISIONS/", kbd: "", run: function () { openProgrammingHub("git"); } }; });
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-autonomy", label: t("pr_t_aut"), sub: "REALM v2.0 Tier 1–3 Boundaries & Patches", kbd: "", run: function () { openProgrammingHub("autonomy"); } }; });
  const modal = document.getElementById("prog-modal");
  const railBtn = document.getElementById("rail-prog-btn"); if (railBtn) { railBtn.addEventListener("click", function () { openProgrammingHub("git"); }); }
  const headAut = document.getElementById("pr-head-autonomy"); if (headAut) { headAut.addEventListener("click", function () { setProgTab("autonomy"); }); }
  const popAut = document.getElementById("sh-pop-autonomy-btn"); if (popAut) { popAut.addEventListener("click", function () { if (typeof closeShellPopovers === "function") { closeShellPopovers(); } openProgrammingHub("autonomy"); }); }
  ["close-prog-modal", "pr-done-btn"].forEach(function (id) { const b = document.getElementById(id); if (b && modal) { b.addEventListener("click", function () { modal.close(); }); } });
  if (modal && !("closedBy" in HTMLDialogElement.prototype)) {
    modal.addEventListener("click", function (ev) {
      if (ev.target !== modal) { return; }
      const r = modal.getBoundingClientRect();
      if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) { modal.close(); }
    });
  }
  document.querySelectorAll("#prog-tablist [role='tab']").forEach(function (b) { b.addEventListener("click", function () { setProgTab(b.getAttribute("data-pr-tab") || "git"); }); });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#prog-tablist [role='tab']", function (b) { setProgTab(b.getAttribute("data-pr-tab") || "git"); }); }
  const refBtn = document.getElementById("pr-git-refresh"); if (refBtn) { refBtn.addEventListener("click", loadProgrammingOverview); }
  const appCan = document.getElementById("pr-app-cancel"); if (appCan) { appCan.addEventListener("click", hideProgApproval); }
  const appOk = document.getElementById("pr-app-confirm"); if (appOk) { appOk.addEventListener("click", function () { const fn = progPendingApproval; hideProgApproval(); if (fn) { fn(); } }); }
  const cForm = document.getElementById("pr-commit-form"); if (cForm) { cForm.addEventListener("submit", function (e) { e.preventDefault(); submitProgCommit(false); }); }
  const valS = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
  const dForm = document.getElementById("pr-dec-form");
  if (dForm) {
    dForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valS("pr-d-subj") || !valS("pr-d-what") || !valS("pr-d-rests") || !valS("pr-d-rev")) { return; }
      const r = await fetch("/api/programming/decisions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ subject: valS("pr-d-subj"), what_decided: valS("pr-d-what"), rests_on: valS("pr-d-rests"), reverses_if: valS("pr-d-rev"), review_date: valS("pr-d-when"), supersedes_id: valS("pr-d-sup") }) });
      const d = await safeJson(r);
      if (!r.ok) { setProgStatus((d && d.detail) || "Failed."); return; }
      ["pr-d-subj", "pr-d-what", "pr-d-rests", "pr-d-rev", "pr-d-when", "pr-d-sup"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } });
      if (d && d.overview) { renderProgrammingHub(d.overview); }
      setProgStatus(t("pr_dec_saved"));
    });
  }
  const scSel = document.getElementById("pr-aut-scope");
  if (scSel) { scSel.addEventListener("change", function () { if (autonomyState) { renderAutonomyPanel(autonomyState); } }); }
  const aForm = document.getElementById("pr-aut-form");
  if (aForm) {
    aForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const r = await fetch("/api/autonomy/patch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scope: valS("pr-aut-scope") || "workspace", new_ceiling: valS("pr-aut-ceil") || "tier_1_2", evidence: valS("pr-aut-ev"), note: valS("pr-aut-note") }) });
      const d = await safeJson(r);
      if (!r.ok) { setProgStatus((d && d.detail) || "Patch rejected."); return; }
      ["pr-aut-ev", "pr-aut-note"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } });
      if (d && d.autonomy) { if (progOverview) { progOverview.autonomy = d.autonomy; } renderAutonomyPanel(d.autonomy); if (typeof renderAgentRoster === "function") { renderAgentRoster(); } }
      setProgStatus(t("pr_patch_ok"));
    });
  }
  [["pr-copy-brief", "pr-sp-checklist"], ["pr-copy-stub", "pr-sp-stub"]].forEach(function (pair) {
    const b = document.getElementById(pair[0]);
    if (b) { b.addEventListener("click", async function () { if (typeof copyTextSafe === "function" && await copyTextSafe((document.getElementById(pair[1]) || {}).textContent || "")) { setProgStatus(t("pr_copied")); } }); }
  });
}
"""
