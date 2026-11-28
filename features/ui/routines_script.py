"""Client controller for Calendar Scheduled Agent Routines, Pre-Flight Plans & Workflows Calendar Picker."""

ROUTINES_SCRIPT: str = r"""
let routinesState = { routines: [], runs: [], templates: [], policy_disabled: false };
let routineEditId = "";
let routineDraftDays = [1];

async function loadRoutinesOverview() {
  try {
    const res = await areaFetch("/api/routines");
    const d = await safeJson(res);
    if (!res.ok || !d) { return; }
    routinesState = { routines: d.routines || [], runs: d.runs || [], templates: d.templates || [], policy_disabled: Boolean(d.policy_disabled) };
    renderRoutinesUI();
  } catch (_e) {}
}

function syncRoutineFormSchedule() {
  const kind = (document.getElementById("rt-sched-kind") || {}).value || "weekly";
  const timeWrap = document.getElementById("rt-time-wrap"), daysWrap = document.getElementById("rt-days-wrap");
  const monthWrap = document.getElementById("rt-month-wrap"), intWrap = document.getElementById("rt-int-wrap");
  if (timeWrap) { timeWrap.hidden = kind === "interval"; }
  if (daysWrap) { daysWrap.hidden = kind !== "weekly"; }
  if (monthWrap) { monthWrap.hidden = kind !== "monthly"; }
  if (intWrap) { intWrap.hidden = kind !== "interval"; }
}

const RT_DAY_KEYS = ["", "rt_day_1", "rt_day_2", "rt_day_3", "rt_day_4", "rt_day_5", "rt_day_6", "rt_day_7"];
function renderRoutineDayChips() {
  const wrap = document.getElementById("rt-day-chips");
  if (!wrap) { return; }
  wrap.innerHTML = [1, 2, 3, 4, 5, 6, 7].map(function (d) {
    const on = routineDraftDays.includes(d);
    return "<button type='button' data-rt-day='" + d + "' class='pc-chip" + (on ? " is-on" : "") + "'>" + escapeHtml(t(RT_DAY_KEYS[d])) + "</button>";
  }).join("");
  wrap.querySelectorAll("[data-rt-day]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const d = Number(btn.getAttribute("data-rt-day"));
      const set = new Set(routineDraftDays);
      if (set.has(d) && set.size > 1) { set.delete(d); } else { set.add(d); }
      routineDraftDays = Array.from(set).sort();
      renderRoutineDayChips();
    });
  });
}

function openRoutineForm(item) {
  const box = document.getElementById("rt-form-box");
  if (!box) { return; }
  box.hidden = false;
  routineEditId = item ? item.id : "";
  const agSel = document.getElementById("rt-agent-sel");
  const agents = (typeof agentTeam !== "undefined" && Array.isArray(agentTeam) && agentTeam.length) ? agentTeam : [{ id: "saga", name: "Saga" }];
  if (agSel) {
    agSel.innerHTML = agents.map(function (a) { return "<option value='" + escapeHtml(a.id) + "'>" + escapeHtml(a.name) + "</option>"; }).join("");
    agSel.value = (item && item.agent_id) || "saga";
  }
  const setV = function (id, val) { const el = document.getElementById(id); if (el) { el.value = val; } };
  const setC = function (id, val) { const el = document.getElementById(id); if (el) { el.checked = Boolean(val); } };
  setV("rt-name-in", item ? item.name : "");
  setV("rt-prompt-in", item ? item.prompt : "");
  setV("rt-sched-kind", item ? item.schedule_kind : "weekly");
  setV("rt-sched-time", item ? item.schedule_time : "07:00");
  setV("rt-month-day", String(item && item.schedule_kind === "monthly" && item.schedule_days && item.schedule_days[0] ? item.schedule_days[0] : 1));
  setV("rt-sched-mins", String(item ? (item.schedule_minutes || 60) : 60));
  setV("rt-deliv-sel", item ? item.delivery_mode : "briefing");
  setC("rt-ctx-rag", item ? item.include_workspace_rag : true);
  setC("rt-ctx-work", item ? item.include_work_summary : true);
  setC("rt-catchup", item ? item.catch_up_missed : true);
  setC("rt-allow-cloud", item ? item.allow_cloud : false);
  routineDraftDays = item && item.schedule_kind === "weekly" && Array.isArray(item.schedule_days) && item.schedule_days.length ? item.schedule_days.slice() : [1];
  renderRoutineDayChips();
  syncRoutineFormSchedule();
  const nIn = document.getElementById("rt-name-in");
  if (nIn) { nIn.focus(); }
}

function renderRoutinesUI() {
  const polNote = document.getElementById("rt-policy-banner"), newBtn = document.getElementById("rt-new-btn");
  if (polNote) { polNote.hidden = !routinesState.policy_disabled; }
  if (newBtn) { newBtn.disabled = Boolean(routinesState.policy_disabled); }
  const tplBox = document.getElementById("rt-templates-list");
  if (tplBox) {
    tplBox.innerHTML = (routinesState.templates || []).map(function (tpl) {
      return "<button type='button' data-rt-tpl='" + escapeHtml(tpl.id) + "' " + (routinesState.policy_disabled ? "disabled " : "")
        + "class='rt-tpl-pill'><span>+ " + escapeHtml(tpl.name) + "</span><span class='text-2xs text-[#738196]'>" + escapeHtml(tpl.schedule_label || "") + "</span></button>";
    }).join("");
    tplBox.querySelectorAll("[data-rt-tpl]").forEach(function (btn) {
      btn.addEventListener("click", function () { installRoutineTemplate(btn.getAttribute("data-rt-tpl") || ""); });
    });
  }
  const list = document.getElementById("rt-list");
  if (list) {
    if (!routinesState.routines.length) {
      list.innerHTML = "<div class='mem-card text-center text-xs text-[#738196] py-5'>" + escapeHtml(t("rt_empty")) + "</div>";
    } else {
      list.innerHTML = routinesState.routines.map(function (r) {
        const agName = typeof agentNameById === "function" ? agentNameById(r.agent_id) : r.agent_id;
        const nxt = r.next_run_iso ? (t("rt_next_lbl") + " " + r.next_run_iso.slice(0, 16).replace("T", " ")) : "";
        return "<article class='mem-card" + (r.enabled ? " is-unread" : "") + "' data-rt-card='" + escapeHtml(r.id) + "'>"
          + "<div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap min-w-0'>"
          + "<span class='mem-card-title'>" + escapeHtml(r.name) + "</span>"
          + "<span class='ch-badge'>@" + escapeHtml(agName) + "</span>"
          + "<span class='ch-badge ch-badge-ok'>" + escapeHtml(r.schedule_label || "") + "</span></div>"
          + "<input type='checkbox' switch role='switch' data-rt-toggle='" + escapeHtml(r.id) + "'" + (r.enabled ? " checked" : "") + " aria-label='" + escapeHtml(r.name) + "'/></div>"
          + "<p class='mem-card-copy'>" + escapeHtml(r.prompt) + "</p>"
          + "<div class='mem-card-foot'><span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(nxt) + "</span>"
          + "<div class='flex items-center gap-1.5 flex-wrap'>"
          + "<button type='button' data-rt-plan='" + escapeHtml(r.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rt_plan_btn")) + "</button>"
          + "<button type='button' data-rt-run='" + escapeHtml(r.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rt_run_now")) + "</button>"
          + "<button type='button' data-rt-edit='" + escapeHtml(r.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("rt_edit_btn")) + "</button>"
          + "<button type='button' data-rt-del='" + escapeHtml(r.id) + "' class='text-2xs text-[#738196] hover:text-[#FCA5A5] px-1.5'>" + escapeHtml(t("delete_btn")) + "</button>"
          + "</div></div></article>";
      }).join("");
      list.querySelectorAll("[data-rt-toggle]").forEach(function (chk) {
        chk.addEventListener("change", function () { patchRoutine(chk.getAttribute("data-rt-toggle") || "", { enabled: Boolean(chk.checked) }); });
      });
      list.querySelectorAll("[data-rt-plan]").forEach(function (btn) {
        btn.addEventListener("click", function () { previewRoutinePlan(btn.getAttribute("data-rt-plan") || ""); });
      });
      list.querySelectorAll("[data-rt-run]").forEach(function (btn) {
        btn.addEventListener("click", function () { runRoutineNow(btn.getAttribute("data-rt-run") || "", false, btn); });
      });
      list.querySelectorAll("[data-rt-edit]").forEach(function (btn) {
        btn.addEventListener("click", function () {
          const found = routinesState.routines.find(function (x) { return x.id === btn.getAttribute("data-rt-edit"); });
          if (found) { openRoutineForm(found); }
        });
      });
      list.querySelectorAll("[data-rt-del]").forEach(function (btn) {
        btn.addEventListener("click", function () { deleteRoutine(btn.getAttribute("data-rt-del") || ""); });
      });
    }
  }
  const runsEl = document.getElementById("rt-runs-list");
  if (runsEl) {
    const recent = (routinesState.runs || []).slice(0, 8);
    runsEl.innerHTML = recent.map(function (run) {
      const cls = run.status === "completed" ? "ch-badge-ok" : (run.status === "needs_approval" ? "ch-badge-pend" : "");
      return "<div class='mem-card'><div class='mem-card-top'><span class='text-xs font-medium text-[#EEF2F8]'>" + escapeHtml(run.routine_name) + "</span>"
        + "<span class='ch-badge " + cls + "'>" + escapeHtml(run.status) + "</span></div>"
        + "<p class='mem-card-copy'>" + escapeHtml(run.summary || run.error || "") + "</p></div>";
    }).join("");
  }
}

async function saveRoutineForm(e) {
  e.preventDefault();
  const kind = (document.getElementById("rt-sched-kind") || {}).value || "weekly";
  const mDay = Math.max(1, Math.min(28, Number((document.getElementById("rt-month-day") || {}).value || 1)));
  const body = {
    name: ((document.getElementById("rt-name-in") || {}).value || "").trim(),
    agent_id: (document.getElementById("rt-agent-sel") || {}).value || "saga",
    prompt: ((document.getElementById("rt-prompt-in") || {}).value || "").trim(),
    schedule_kind: kind,
    schedule_time: (document.getElementById("rt-sched-time") || {}).value || "07:00",
    schedule_days: kind === "monthly" ? [mDay] : (kind === "weekly" ? routineDraftDays : [1]),
    schedule_minutes: Math.max(5, Number((document.getElementById("rt-sched-mins") || {}).value || 60)),
    delivery_mode: (document.getElementById("rt-deliv-sel") || {}).value || "briefing",
    include_workspace_rag: Boolean((document.getElementById("rt-ctx-rag") || {}).checked),
    include_work_summary: Boolean((document.getElementById("rt-ctx-work") || {}).checked),
    catch_up_missed: Boolean((document.getElementById("rt-catchup") || {}).checked),
    allow_cloud: Boolean((document.getElementById("rt-allow-cloud") || {}).checked),
  };
  if (!body.name || !body.prompt) { return; }
  const url = routineEditId ? ("/api/routines/" + encodeURIComponent(routineEditId)) : "/api/routines";
  const res = await areaFetch(url, { method: routineEditId ? "PATCH" : "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await safeJson(res);
  const st = document.getElementById("mem-status");
  if (!res.ok) { if (st) { st.textContent = (d && d.detail) || "Failed to save routine."; } return; }
  routinesState = { routines: d.routines || [], runs: d.runs || [], templates: d.templates || [], policy_disabled: Boolean(d.policy_disabled) };
  const box = document.getElementById("rt-form-box"); if (box) { box.hidden = true; }
  renderRoutinesUI();
  if (st) { st.textContent = t("rt_saved"); }
}

async function patchRoutine(id, patch) {
  const res = await areaFetch("/api/routines/" + encodeURIComponent(id), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(patch) });
  const d = await safeJson(res);
  if (res.ok && d) { routinesState = { routines: d.routines || [], runs: d.runs || [], templates: d.templates || [], policy_disabled: Boolean(d.policy_disabled) }; renderRoutinesUI(); }
}

async function deleteRoutine(id) {
  const res = await areaFetch("/api/routines/" + encodeURIComponent(id), { method: "DELETE" });
  const d = await safeJson(res);
  const st = document.getElementById("mem-status");
  if (res.ok && d) { routinesState = { routines: d.routines || [], runs: d.runs || [], templates: d.templates || [], policy_disabled: Boolean(d.policy_disabled) }; renderRoutinesUI(); if (st) { st.textContent = t("rt_deleted"); } }
}

async function installRoutineTemplate(tid) {
  const res = await areaFetch("/api/routines/from-template/" + encodeURIComponent(tid), { method: "POST" });
  const d = await safeJson(res);
  const st = document.getElementById("mem-status");
  if (res.ok && d) { routinesState = { routines: d.routines || [], runs: d.runs || [], templates: d.templates || [], policy_disabled: Boolean(d.policy_disabled) }; renderRoutinesUI(); if (st) { st.textContent = t("rt_installed"); } }
}

async function previewRoutinePlan(id) {
  const box = document.getElementById("rt-plan-box");
  if (!box) { return; }
  const res = await areaFetch("/api/routines/" + encodeURIComponent(id) + "/plan", { method: "POST" });
  const d = await safeJson(res);
  if (!res.ok || !d || !d.plan) { return; }
  const p = d.plan;
  const facets = (p.visible_facets || []).length ? p.visible_facets.join(", ") : t("rt_plan_none");
  const stepsHtml = (p.steps || []).map(function (s, i) {
    const badge = s.needs_approval ? ("<span class='ch-badge ch-badge-pend'>" + escapeHtml(t("aut_needs_appr")) + "</span>") : ("<span class='ch-badge'>" + escapeHtml(s.tier) + "</span>");
    return "<div class='flex items-center justify-between gap-2 text-xs'><span>" + (i + 1) + ". <strong>" + escapeHtml(s.label) + "</strong> — <span class='text-[#A0B0C8]'>" + escapeHtml(s.detail) + "</span></span>" + badge + "</div>";
  }).join("");
  const apprBtn = p.needs_approval ? ("<button type='button' id='rt-plan-appr-btn' class='px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs'>" + escapeHtml(t("rt_approve_run")) + "</button>") : "";
  box.hidden = false;
  box.innerHTML = "<div class='mem-card-top'><span class='mem-card-title'>" + escapeHtml(t("rt_plan_head")) + " · " + escapeHtml(p.target_name) + "</span>"
    + "<button type='button' id='rt-plan-close' class='text-xs text-[#738196] hover:text-[#EEF2F8]'>✕</button></div>"
    + "<div class='text-2xs text-[#A0B0C8]'>" + escapeHtml(t("rt_plan_facets")) + " <strong>" + escapeHtml(facets) + "</strong></div>"
    + "<div class='flex flex-col gap-1.5 mt-1'>" + stepsHtml + "</div>"
    + (apprBtn ? ("<div class='flex justify-end pt-2'>" + apprBtn + "</div>") : "");
  const cBtn = document.getElementById("rt-plan-close"); if (cBtn) { cBtn.addEventListener("click", function () { box.hidden = true; }); }
  const aBtn = document.getElementById("rt-plan-appr-btn"); if (aBtn) { aBtn.addEventListener("click", function () { box.hidden = true; runRoutineNow(id, true, aBtn); }); }
}

async function runRoutineNow(id, approved, btnEl) {
  const st = document.getElementById("mem-status");
  if (btnEl) { btnEl.disabled = true; btnEl.textContent = t("rt_running"); }
  try {
    const res = await areaFetch("/api/routines/" + encodeURIComponent(id) + "/run", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approved: Boolean(approved), trigger_source: approved ? "approved" : "manual" }),
    });
    const d = await safeJson(res);
    if (!res.ok && res.status !== 202) { throw new Error((d && d.detail) || "Routine run failed."); }
    if (d && Array.isArray(d.routines)) { routinesState = { routines: d.routines, runs: d.runs || [], templates: d.templates || [], policy_disabled: Boolean(d.policy_disabled) }; }
    renderRoutinesUI();
    if (typeof loadMemoryOverview === "function") { await loadMemoryOverview(); }
    if (d && d.needs_approval) {
      await previewRoutinePlan(id);
      if (st) { st.textContent = t("rt_paused_appr"); }
    } else if (st) {
      st.textContent = approved ? t("brf_approved_ok") : t("rt_done_ok");
    }
  } catch (err) {
    if (st) { st.textContent = err.message || "Routine failed."; }
  } finally {
    if (btnEl) { btnEl.disabled = false; btnEl.textContent = t("rt_run_now"); }
  }
}

function syncWorkflowCalendarUI(wf) {
  const skSel = document.getElementById("wf-sched-kind"), stIn = document.getElementById("wf-sched-time"), monthDay = document.getElementById("wf-sched-month-day");
  const sk = (wf && wf.schedule_kind) || "interval";
  const days = (wf && wf.schedule_days && wf.schedule_days.length) ? wf.schedule_days : [1];
  if (skSel) { skSel.value = sk; }
  if (stIn && !stIn.matches(":focus")) { stIn.value = (wf && wf.schedule_time) || "07:00"; }
  if (monthDay && !monthDay.matches(":focus")) { monthDay.value = String(days[0]); }
  document.querySelectorAll("#wf-sched-day-box input").forEach(function (input) { input.checked = days.includes(Number(input.value)); });
  const mb = document.getElementById("wf-sched-mins-box"), tb2 = document.getElementById("wf-sched-time-box"), db2 = document.getElementById("wf-sched-day-box");
  if (mb) { mb.hidden = sk !== "interval"; } if (tb2) { tb2.hidden = sk === "interval"; } if (db2) { db2.hidden = sk !== "weekly"; }
  const month = document.getElementById("wf-sched-month-box");
  if (month) { month.hidden = sk !== "monthly"; }
}

function readWorkflowScheduleDays(wf, validate) {
  if (wf.schedule_kind === "weekly") {
    const days = Array.from(document.querySelectorAll("#wf-sched-day-box input:checked"), input => Number(input.value));
    return days.length ? days : wf.schedule_days;
  }
  if (wf.schedule_kind !== "monthly") return wf.schedule_days;
  const day = document.getElementById("wf-sched-month-day");
  if (!day) return wf.schedule_days;
  if (validate && !day.reportValidity()) return null;
  if (!day.checkValidity()) return wf.schedule_days;
  return Array.from(new Set([day.valueAsNumber, ...(wf.schedule_days || []).slice(1)]));
}

function bindRoutinesUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const newBtn = document.getElementById("rt-new-btn"), cancelBtn = document.getElementById("rt-cancel-btn");
  const kindSel = document.getElementById("rt-sched-kind"), form = document.getElementById("rt-form");
  if (newBtn) { newBtn.addEventListener("click", function () { openRoutineForm(null); }); }
  if (cancelBtn) { cancelBtn.addEventListener("click", function () { const b = document.getElementById("rt-form-box"); if (b) { b.hidden = true; } }); }
  if (kindSel) { kindSel.addEventListener("change", syncRoutineFormSchedule); }
  if (form) { form.addEventListener("submit", saveRoutineForm); }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () {
    return { group: "cmd_grp_actions", id: "act-routines", label: t("mem_t_routines"), sub: t("rt_cmd_sub"), kbd: "", run: function () { if (typeof openMemoryHub === "function") { openMemoryHub("routines"); } } };
  });
}
"""
