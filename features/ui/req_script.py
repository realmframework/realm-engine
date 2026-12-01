"""Client controller for Requirements Engineering Studio (Mage + Hunter)."""

REQ_SCRIPT: str = r"""
let reqActiveTab = "catalog";
let reqOverview = null;

function setReqStatus(msg) { const el = document.getElementById("rq-status"); if (el && msg) { el.textContent = msg; } }

function reqScoreClass(sc) { return sc >= 85 ? "is-good" : (sc >= 65 ? "is-warn" : "is-bad"); }

function setReqTab(tab) {
  const safe = ["catalog", "linter", "trace", "export"].includes(tab) ? tab : "catalog";
  reqActiveTab = safe;
  document.querySelectorAll("#req-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-rq-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    const panel = document.getElementById("rq-panel-" + (btn.getAttribute("data-rq-tab") || ""));
    if (panel) { panel.hidden = !on; }
  });
  const body = document.querySelector("#req-modal .mem-body"); if (body) { body.scrollTop = 0; }
}

function addReqAcRow(ac) {
  const wrap = document.getElementById("rq-ac-rows");
  if (!wrap) { return; }
  const d = ac || {};
  const row = document.createElement("div");
  row.className = "req-ac-row";
  row.innerHTML = "<div class='flex items-center gap-1.5'>"
    + "<input type='text' data-ac='scenario' maxlength='160' aria-label='Gherkin scenario name' placeholder='" + escapeHtml(t("rq_ac_scen_ph")) + "' class='fg-inp flex-1' value='" + escapeHtml(d.scenario || "") + "'/>"
    + "<button type='button' data-rm-ac aria-label='Remove criterion' class='wb-btn wb-btn-sm shrink-0'>✕</button></div>"
    + "<input type='text' data-ac='given' maxlength='400' aria-label='Gherkin Given precondition' placeholder='" + escapeHtml(t("rq_ac_given_ph")) + "' class='fg-inp' value='" + escapeHtml(d.given || "") + "'/>"
    + "<input type='text' data-ac='when' maxlength='400' aria-label='Gherkin When trigger' placeholder='" + escapeHtml(t("rq_ac_when_ph")) + "' class='fg-inp' value='" + escapeHtml(d.when || "") + "'/>"
    + "<input type='text' data-ac='then' maxlength='400' aria-label='Gherkin Then expected outcome' placeholder='" + escapeHtml(t("rq_ac_then_ph")) + "' class='fg-inp' value='" + escapeHtml(d.then || "") + "'/>";
  const rm = row.querySelector("[data-rm-ac]");
  if (rm) { rm.addEventListener("click", function () { row.remove(); }); }
  wrap.appendChild(row);
}

function collectReqAcRows() {
  const out = [];
  document.querySelectorAll("#rq-ac-rows .req-ac-row").forEach(function (row) {
    const g = function (k) { const el = row.querySelector("[data-ac='" + k + "']"); return (el ? el.value : "").trim(); };
    const scenario = g("scenario"), given = g("given"), when = g("when"), then = g("then");
    if (scenario && given && when && then) { out.push({ scenario: scenario, given: given, when: when, then: then }); }
  });
  return out;
}

function resetReqForm() {
  const setV = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v; } };
  setV("rq-f-id", ""); setV("rq-f-title", ""); setV("rq-f-kind", "functional"); setV("rq-f-prio", "should");
  setV("rq-f-status", "draft"); setV("rq-f-stmt", ""); setV("rq-f-rat", ""); setV("rq-f-stake", "");
  setV("rq-f-parent", ""); setV("rq-f-test", ""); setV("rq-f-docs", "");
  const h = document.getElementById("rq-form-heading"); if (h) { h.textContent = t("rq_new_req"); }
  const rows = document.getElementById("rq-ac-rows"); if (rows) { rows.innerHTML = ""; }
}

function fillReqForm(item) {
  if (!item) { resetReqForm(); return; }
  const setV = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v || ""; } };
  setV("rq-f-id", item.id); setV("rq-f-title", item.title); setV("rq-f-kind", item.kind || "functional");
  setV("rq-f-prio", item.priority || "should"); setV("rq-f-status", item.status || "draft");
  setV("rq-f-stmt", item.statement); setV("rq-f-rat", item.rationale); setV("rq-f-stake", item.stakeholder);
  setV("rq-f-parent", item.parent_id); setV("rq-f-test", item.test_ref);
  setV("rq-f-docs", Array.isArray(item.linked_docs) ? item.linked_docs.join(", ") : "");
  const h = document.getElementById("rq-form-heading"); if (h) { h.textContent = t("rq_edit_req") + " " + item.id; }
  const rows = document.getElementById("rq-ac-rows");
  if (rows) { rows.innerHTML = ""; (item.acceptance || []).forEach(function (ac) { addReqAcRow(ac); }); }
}

function renderReqHub(ov) {
  if (!ov) { return; }
  reqOverview = ov;
  const items = ov.items || [], lint = ov.lint || {}, per = lint.per_item || {}, stats = ov.stats || {}, mos = stats.moscow || {};
  const setT = function (id, txt) { const el = document.getElementById(id); if (el) { el.textContent = txt; } };
  const editId = ((document.getElementById("rq-f-id") || {}).value || "").trim();
  if (editId) { setT("rq-form-heading", t("rq_edit_req") + " " + editId); }
  setT("rq-area-pill", ov.area || "knowledge_base");
  const cAll = document.getElementById("rq-cnt-all"), cIss = document.getElementById("rq-cnt-issues");
  if (cAll) { cAll.textContent = String(items.length); cAll.hidden = !items.length; }
  if (cIss) { cIss.textContent = String(lint.total_issues || 0); cIss.hidden = !(lint.total_issues > 0); }
  setT("rq-kpi-must", "MUST " + (mos.must || 0)); setT("rq-kpi-should", "SHOULD " + (mos.should || 0));
  setT("rq-kpi-could", "COULD " + (mos.could || 0)); setT("rq-kpi-wont", "WON'T " + (mos.wont || 0));
  const avg = Number(lint.avg_score !== undefined ? lint.avg_score : 100);
  const kpiSc = document.getElementById("rq-kpi-score"), lAvg = document.getElementById("rq-lint-avg");
  [kpiSc, lAvg].forEach(function (el) { if (el) { el.textContent = t("rq_avg_lbl") + " " + avg + "/100"; el.className = "req-score " + reqScoreClass(avg); } });
  setT("rq-lint-high", (lint.high_issues || 0) + " " + t("rq_high_lbl"));
  setT("rq-lint-total", (lint.total_issues || 0) + " " + t("rq_findings_lbl"));

  // Filtered Catalog
  const fq = ((document.getElementById("rq-flt-q") || {}).value || "").trim().toLowerCase();
  const fk = (document.getElementById("rq-flt-kind") || {}).value || "all";
  const fp = (document.getElementById("rq-flt-prio") || {}).value || "all";
  const fs = (document.getElementById("rq-flt-status") || {}).value || "all";
  const filtered = items.filter(function (it) {
    if (fk !== "all" && it.kind !== fk) { return false; }
    if (fp !== "all" && it.priority !== fp) { return false; }
    if (fs !== "all" && it.status !== fs) { return false; }
    if (fq && !(it.id + " " + it.title + " " + it.statement).toLowerCase().includes(fq)) { return false; }
    return true;
  });
  const list = document.getElementById("rq-list");
  if (list) {
    const statuses = ["draft", "review", "approved", "implemented", "verified", "deprecated"];
    list.innerHTML = filtered.length ? filtered.map(function (it) {
      const sc = per[it.id] ? Number(per[it.id].score) : 100;
      const acN = (it.acceptance || []).length, tkN = (it.linked_tasks || []).length;
      const opts = statuses.map(function (s) { return "<option value='" + s + "'" + (it.status === s ? " selected" : "") + ">" + s + "</option>"; }).join("");
      return "<article class='mem-card' data-req-id='" + escapeHtml(it.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-1.5 flex-wrap'><span class='text-xs font-mono font-semibold text-[#4BB8E8]'>" + escapeHtml(it.id) + "</span>"
        + "<span class='req-prio is-" + escapeHtml(it.priority) + "'>" + escapeHtml(it.priority) + "</span>"
        + "<span class='req-score " + reqScoreClass(sc) + "'>" + sc + "/100</span>"
        + "<span class='mod-pill'>" + escapeHtml(it.kind) + "</span></div>"
        + "<select data-rq-st='" + escapeHtml(it.id) + "' aria-label='Status for " + escapeHtml(it.id) + "' class='mod-agent-sel' style='width:auto;padding:0.15rem 1.8rem 0.15rem 0.45rem;font-size:0.72rem'>" + opts + "</select></div>"
        + "<div class='mem-card-title'>" + escapeHtml(it.title) + "</div>"
        + "<p class='mem-card-copy'>" + escapeHtml(it.statement) + "</p>"
        + "<div class='mem-card-top'><span class='text-2xs text-[#738196]'>" + acN + " Gherkin · " + tkN + " " + escapeHtml(t("rq_tasks_short")) + (it.test_ref ? (" · " + escapeHtml(it.test_ref)) : "") + "</span>"
        + "<div class='flex items-center gap-1.5'>"
        + "<button type='button' data-rq-edit='" + escapeHtml(it.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rq_btn_edit")) + "</button>"
        + "<button type='button' data-rq-push='" + escapeHtml(it.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rq_btn_push")) + "</button>"
        + "<button type='button' data-rq-del='" + escapeHtml(it.id) + "' aria-label='Delete " + escapeHtml(it.id) + "' class='wb-btn wb-btn-sm'>✕</button></div></div></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-6'>" + escapeHtml(t("rq_empty")) + "</div>");
    list.querySelectorAll("[data-rq-edit]").forEach(function (b) { b.addEventListener("click", function () { const hit = items.find(function (x) { return x.id === b.getAttribute("data-rq-edit"); }); if (hit) { fillReqForm(hit); } }); });
    list.querySelectorAll("[data-rq-st]").forEach(function (sel) { sel.addEventListener("change", function () { reqMutate("/api/requirements/items/" + encodeURIComponent(sel.getAttribute("data-rq-st") || "") + "/status", "PATCH", { status: sel.value }, t("rq_st_saved")); }); });
    list.querySelectorAll("[data-rq-push]").forEach(function (b) { b.addEventListener("click", function () { pushReqToWorkBoard(b.getAttribute("data-rq-push") || ""); }); });
    list.querySelectorAll("[data-rq-del]").forEach(function (b) { b.addEventListener("click", function () { reqMutate("/api/requirements/items/" + encodeURIComponent(b.getAttribute("data-rq-del") || ""), "DELETE", null, t("rq_deleted")); }); });
  }

  // Hunter Linter
  const sevFlt = (document.getElementById("rq-lint-sev") || {}).value || "all";
  const fnds = (lint.findings || []).filter(function (f) { return sevFlt === "all" || f.severity === sevFlt; });
  const lList = document.getElementById("rq-lint-list");
  if (lList) {
    lList.innerHTML = fnds.length ? fnds.map(function (f) {
      return "<article class='mem-card'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><span class='req-sev is-" + escapeHtml(f.severity) + "'>" + escapeHtml(f.severity) + "</span>"
        + "<span class='text-xs font-mono text-[#4BB8E8]'>" + escapeHtml(f.req_id) + "</span><span class='mem-card-title'>" + escapeHtml(f.title) + "</span></div>"
        + "<button type='button' data-rq-fix='" + escapeHtml(f.req_id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rq_btn_fix")) + "</button></div>"
        + "<p class='mem-card-copy'>" + escapeHtml(f.message) + "</p></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#38D399] text-center py-5'>" + escapeHtml(t("rq_lint_clean")) + "</div>");
    lList.querySelectorAll("[data-rq-fix]").forEach(function (b) {
      b.addEventListener("click", function () {
        const hit = items.find(function (x) { return x.id === b.getAttribute("data-rq-fix"); });
        if (hit) { fillReqForm(hit); setReqTab("catalog"); const st = document.getElementById("rq-f-stmt"); if (st) { st.focus(); } }
      });
    });
  }

  // Traceability Matrix
  const setBar = function (vId, bId, pct) { setT(vId, pct + "%"); const b = document.getElementById(bId); if (b) { b.style.width = Math.min(100, pct) + "%"; } };
  setBar("rq-cov-ac-val", "rq-cov-ac-bar", stats.with_acceptance_pct || 0);
  setBar("rq-cov-tasks-val", "rq-cov-tasks-bar", stats.with_tasks_pct || 0);
  setBar("rq-cov-tests-val", "rq-cov-tests-bar", stats.with_tests_pct || 0);
  const tbody = document.getElementById("rq-trace-tbody");
  if (tbody) {
    tbody.innerHTML = items.length ? items.map(function (it) {
      const sc = per[it.id] ? Number(per[it.id].score) : 100;
      const tasksTxt = (it.linked_tasks || []).length ? (it.linked_tasks || []).join(", ") : "—";
      return "<tr><th scope='row'>" + escapeHtml(it.id) + "</th>"
        + "<td data-col='" + escapeHtml(t("rq_col_title")) + "'>" + escapeHtml(it.title) + "</td>"
        + "<td data-col='" + escapeHtml(t("rq_col_moscow")) + "'><span class='req-prio is-" + escapeHtml(it.priority) + "'>" + escapeHtml(it.priority) + "</span></td>"
        + "<td data-col='" + escapeHtml(t("rq_col_status")) + "'>" + escapeHtml(it.status) + "</td>"
        + "<td data-col='" + escapeHtml(t("rq_col_score")) + "'><span class='req-score " + reqScoreClass(sc) + "'>" + sc + "</span></td>"
        + "<td data-col='" + escapeHtml(t("rq_col_ac")) + "'>" + (it.acceptance || []).length + "</td>"
        + "<td data-col='" + escapeHtml(t("rq_col_tasks")) + "' class='font-mono text-xs'>" + escapeHtml(tasksTxt) + "</td>"
        + "<td data-col='" + escapeHtml(t("rq_col_test")) + "' class='font-mono text-xs'>" + escapeHtml(it.test_ref || "—") + "</td>"
        + "<td data-col='" + escapeHtml(t("rq_col_act")) + "'><button type='button' data-rtm-push='" + escapeHtml(it.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rq_btn_push")) + "</button></td></tr>";
    }).join("") : ("<tr><td colspan='9' class='text-center text-[#738196] py-5'>" + escapeHtml(t("rq_empty")) + "</td></tr>");
    tbody.querySelectorAll("[data-rtm-push]").forEach(function (b) { b.addEventListener("click", function () { pushReqToWorkBoard(b.getAttribute("data-rtm-push") || ""); }); });
  }

  // Vision, Baselines & SRS
  const vis = document.getElementById("rq-vision-inp"); if (vis && document.activeElement !== vis) { vis.value = ov.project_vision || ""; }
  const drift = document.getElementById("rq-drift-box");
  if (drift) {
    const ld = ov.latest_diff;
    drift.innerHTML = ld
      ? ("<span class='mod-pill'>" + escapeHtml(t("rq_drift_vs") + " " + ld.label) + ":</span>"
        + "<span class='req-score is-good'>+" + ld.added.length + " " + escapeHtml(t("rq_added")) + "</span>"
        + "<span class='req-score is-warn'>~" + ld.modified.length + " " + escapeHtml(t("rq_modified")) + "</span>"
        + "<span class='req-score is-bad'>−" + ld.removed.length + " " + escapeHtml(t("rq_removed")) + "</span>")
      : ("<span class='text-xs text-[#738196]'>" + escapeHtml(t("rq_bl_empty")) + "</span>");
  }
  const blList = document.getElementById("rq-bl-list");
  if (blList) {
    const bls = ov.baselines || [];
    blList.innerHTML = bls.map(function (b) {
      return "<article class='mem-card'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><span class='mod-badge mod-badge-cls'>" + escapeHtml(b.label) + "</span><span class='text-xs text-[#A0B0C8]'>" + (b.snapshot || []).length + " REQs</span></div>"
        + "<div class='flex items-center gap-1.5'><span class='text-2xs font-mono text-[#738196]'>" + escapeHtml((b.created_at || "").slice(0, 10)) + "</span>"
        + "<button type='button' data-del-bl='" + escapeHtml(b.id) + "' class='wb-btn wb-btn-sm'>✕</button></div></div>"
        + (b.notes ? ("<p class='mem-card-copy'>" + escapeHtml(b.notes) + "</p>") : "") + "</article>";
    }).join("");
    blList.querySelectorAll("[data-del-bl]").forEach(function (b) { b.addEventListener("click", function () { reqMutate("/api/requirements/baselines/" + encodeURIComponent(b.getAttribute("data-del-bl") || ""), "DELETE", null, t("rq_bl_deleted")); }); });
  }
  setT("rq-srs-pre", ov.srs_md || "");
}

async function loadRequirementsOverview() {
  try {
    const r = await fetch("/api/requirements"), d = await safeJson(r);
    if (r.ok && d) { renderReqHub(d); }
  } catch (_e) {}
}

async function reqMutate(url, method, body, okMsg) {
  try {
    const r = await fetch(url, { method: method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const d = await safeJson(r);
    if (!r.ok) { throw new Error((d && d.detail) || "Request failed."); }
    renderReqHub(d.overview || d);
    if (okMsg) { setReqStatus(okMsg); }
    return d;
  } catch (err) { setReqStatus(err.message || "Request failed."); return null; }
}

async function pushReqToWorkBoard(reqId) {
  const res = await reqMutate("/api/requirements/items/" + encodeURIComponent(reqId) + "/push-task", "POST", null, t("rq_pushed_ok"));
  if (res && typeof loadWorkBoard === "function") { try { loadWorkBoard(); } catch (_e) {} }
}

async function openRequirementsHub(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("requirements_eng")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("req-modal");
  if (!modal) { return; }
  setReqTab(tab || reqActiveTab || "catalog");
  await loadRequirementsOverview();
  if (!modal.open) { modal.showModal(); }
}

function bindReqUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-requirements", mod: "requirements_eng", label: t("rq_title"), sub: "Mage + Hunter · IEEE 29148", kbd: "", run: function () { openRequirementsHub("catalog"); } }; });
  const railBtn = document.getElementById("rail-req-btn"), modal = document.getElementById("req-modal");
  if (railBtn) { railBtn.addEventListener("click", function () { openRequirementsHub("catalog"); }); }
  const closeBtn = document.getElementById("close-req-modal"), doneBtn = document.getElementById("rq-done-btn");
  if (closeBtn && modal) { closeBtn.addEventListener("click", function () { modal.close(); }); }
  if (doneBtn && modal) { doneBtn.addEventListener("click", function () { modal.close(); }); }
  if (modal && !("closedBy" in HTMLDialogElement.prototype)) {
    modal.addEventListener("click", function (ev) {
      if (ev.target !== modal) { return; }
      const r = modal.getBoundingClientRect();
      if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) { modal.close(); }
    });
  }
  document.querySelectorAll("#req-tablist [role='tab']").forEach(function (btn) { btn.addEventListener("click", function () { setReqTab(btn.getAttribute("data-rq-tab") || "catalog"); }); });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#req-tablist [role='tab']", function (btn) { setReqTab(btn.getAttribute("data-rq-tab") || "catalog"); }); }
  ["rq-flt-q", "rq-flt-kind", "rq-flt-prio", "rq-flt-status", "rq-lint-sev"].forEach(function (id) {
    const el = document.getElementById(id);
    if (el) { el.addEventListener(id === "rq-flt-q" ? "input" : "change", function () { if (reqOverview) { renderReqHub(reqOverview); } }); }
  });
  const addAc = document.getElementById("rq-add-ac-btn"); if (addAc) { addAc.addEventListener("click", function () { addReqAcRow({}); }); }
  const newBtn = document.getElementById("rq-new-btn"); if (newBtn) { newBtn.addEventListener("click", resetReqForm); }
  const valS = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
  const itemForm = document.getElementById("rq-item-form");
  if (itemForm) {
    itemForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valS("rq-f-title") || !valS("rq-f-stmt")) { return; }
      const docs = valS("rq-f-docs").split(",").map(function (s) { return s.trim(); }).filter(Boolean);
      const res = await reqMutate("/api/requirements/items", "POST", {
        id: valS("rq-f-id"), title: valS("rq-f-title"), kind: valS("rq-f-kind") || "functional",
        priority: valS("rq-f-prio") || "should", status: valS("rq-f-status") || "draft",
        statement: valS("rq-f-stmt"), rationale: valS("rq-f-rat"), stakeholder: valS("rq-f-stake"),
        parent_id: valS("rq-f-parent"), test_ref: valS("rq-f-test"), linked_docs: docs, acceptance: collectReqAcRows(),
      }, t("rq_saved"));
      if (res) { resetReqForm(); }
    });
  }
  const visForm = document.getElementById("rq-vision-form");
  if (visForm) {
    visForm.addEventListener("submit", function (e) {
      e.preventDefault();
      reqMutate("/api/requirements/vision", "PUT", { project_vision: valS("rq-vision-inp") }, t("rq_vision_saved"));
    });
  }
  const blForm = document.getElementById("rq-bl-form");
  if (blForm) {
    blForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valS("rq-bl-label")) { return; }
      const ok = await reqMutate("/api/requirements/baselines", "POST", { label: valS("rq-bl-label"), notes: valS("rq-bl-notes") }, t("rq_bl_saved"));
      if (ok) { ["rq-bl-label", "rq-bl-notes"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } }); }
    });
  }
  const copyBtn = document.getElementById("rq-copy-srs");
  if (copyBtn) {
    copyBtn.addEventListener("click", async function () {
      const txt = (document.getElementById("rq-srs-pre") || {}).textContent || "";
      try { await navigator.clipboard.writeText(txt); setReqStatus(t("rq_copied_srs")); } catch (_e) {}
    });
  }
}
"""
