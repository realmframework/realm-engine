"""Client controller for local-only Health & Vitality Hub (Daily, Water, Posture, Sport, Medical & Settings)."""

HEALTH_SCRIPT: str = r"""
let healthActiveTab = "today";
let healthOverview = null;

function setHealthStatus(msg) { const el = document.getElementById("hl-status"); if (el && msg) { el.textContent = msg; } }

function setHealthTab(tab) {
  const safe = ["today", "sport", "medical", "calendar", "settings"].includes(tab) ? tab : "today";
  healthActiveTab = safe;
  document.querySelectorAll("#health-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-hl-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    const panel = document.getElementById("hl-panel-" + (btn.getAttribute("data-hl-tab") || ""));
    if (panel) { panel.hidden = !on; }
  });
  const body = document.querySelector("#health-modal .mem-body"); if (body) { body.scrollTop = 0; }
}

function renderWeightSparkline(series) {
  const svg = document.getElementById("hl-weight-spark");
  if (!svg) { return; }
  if (!Array.isArray(series) || series.length < 2) {
    svg.innerHTML = '<text x="110" y="26" text-anchor="middle" fill="var(--text-muted)" font-size="10">' + escapeHtml(t("hl_spark_empty")) + '</text>';
    return;
  }
  const vals = series.map(function (p) { return Number(p.weight); });
  const minV = Math.min.apply(null, vals), maxV = Math.max.apply(null, vals);
  const span = Math.max(0.4, maxV - minV);
  const pts = series.map(function (p, i) {
    const x = Math.round(10 + (200 * i / (series.length - 1)));
    const y = Math.round(36 - (28 * (Number(p.weight) - minV) / span));
    return x + "," + y;
  });
  const last = pts[pts.length - 1].split(",");
  svg.innerHTML = '<polyline points="' + pts.join(" ") + '"/><circle cx="' + last[0] + '" cy="' + last[1] + '" r="3.2"/>';
}

function hydrateHealthDailyForm(ov, entry) {
  const d = entry || (ov && ov.today_entry) || {};
  const setV = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v === null || v === undefined ? "" : String(v); } };
  setV("hl-d-date", d.date || (ov && ov.today) || "");
  setV("hl-d-weight", d.weight); setV("hl-d-water", d.water_ml || 0);
  setV("hl-d-stand", d.standing_min || 0); setV("hl-d-sit", d.sitting_min || 0);
  setV("hl-d-sleep", d.sleep_hours); setV("hl-d-squal", d.sleep_quality || 0);
  setV("hl-d-energy", d.energy || 0); setV("hl-d-steps", d.steps || 0);
  setV("hl-d-flow", d.cycle_flow || ""); setV("hl-d-cyc-notes", d.cycle_notes || "");
  setV("hl-d-notes", d.notes || "");
}

function renderHealthHub(ov) {
  if (!ov) { return; }
  healthOverview = ov;
  const st = ov.settings || {}, an = ov.analytics || {}, unit = st.weight_unit || "kg";
  const setT = function (id, txt) { const el = document.getElementById(id); if (el) { el.textContent = txt; } };
  setT("hl-water-val", (an.water_today_ml || 0) + " / " + (st.water_goal_ml || 2500) + " ml");
  const wb = document.getElementById("hl-water-bar"); if (wb) { wb.style.width = Math.min(100, an.water_pct || 0) + "%"; }
  setT("hl-posture-val", (an.standing_today_min || 0) + "m stand · " + (an.sitting_today_min || 0) + "m sit");
  const pb = document.getElementById("hl-posture-bar"); if (pb) { pb.style.width = Math.min(100, an.standing_pct || 0) + "%"; }
  const sa = document.getElementById("hl-sit-alert"); if (sa) { sa.hidden = !an.sitting_alert; }
  setT("hl-weight-val", an.weight_7d_avg ? (an.weight_7d_avg + " " + unit + (an.weight_latest ? " (" + an.weight_latest + ")" : "")) : "—");
  setT("hl-sleep-mini", t("hl_sleep_7d") + ": " + (an.sleep_7d_avg ? (an.sleep_7d_avg + "h") : "—") + " · " + t("hl_hydr_7d") + ": " + (an.hydration_hits_7d || 0) + "/7d");
  renderWeightSparkline(an.weight_series || []);
  const cycBox = document.getElementById("hl-cycle-box");
  if (cycBox) {
    cycBox.hidden = !st.enable_cycle_tracking;
    const cs = an.cycle_summary;
    setT("hl-cyc-badge", cs && cs.current_cycle_day ? ("Day " + cs.current_cycle_day + (cs.next_estimated_start ? " · Est. " + cs.next_estimated_start : "")) : t("hl_cyc_ready"));
  }
  const activeDate = (document.getElementById("hl-d-date") || {}).value;
  const matchEntry = activeDate ? ((ov.daily_logs || []).find(function (l) { return l.date === activeDate; }) || { date: activeDate }) : ov.today_entry;
  hydrateHealthDailyForm(ov, matchEntry);

  const sCnt = document.getElementById("hl-sport-cnt"), aCnt = document.getElementById("hl-apt-cnt");
  if (sCnt) { sCnt.textContent = String(an.workouts_7d_count || 0); sCnt.hidden = !(an.workouts_7d_count > 0); }
  if (aCnt) { aCnt.textContent = String(an.upcoming_appointments || 0); aCnt.hidden = !(an.upcoming_appointments > 0); }
  setT("hl-sport-kpi", (an.workouts_7d_count || 0) + " " + t("hl_sessions_7d") + " · " + (an.workouts_7d_min || 0) + " min");
  setT("hl-streak-kpi", t("hl_streak_lbl") + ": " + (an.workout_streak_days || 0) + "d");

  const wList = document.getElementById("hl-wrk-list");
  if (wList) {
    const wrks = ov.workouts || [];
    wList.innerHTML = wrks.length ? wrks.slice(0, 30).map(function (w) {
      return "<article class='mem-card' data-wrk-id='" + escapeHtml(w.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><span class='mod-badge mod-badge-cls'>" + escapeHtml(w.intensity) + "</span><span class='mem-card-title'>" + escapeHtml(w.activity) + " · " + w.duration_min + " min</span></div>"
        + "<div class='flex items-center gap-2'><span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(w.date) + "</span>"
        + "<button type='button' data-del-wrk='" + escapeHtml(w.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_delete")) + "</button></div></div>"
        + (w.notes ? ("<p class='mem-card-copy'>" + escapeHtml(w.notes) + "</p>") : "") + "</article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("hl_wrk_empty")) + "</div>");
    wList.querySelectorAll("[data-del-wrk]").forEach(function (b) { b.addEventListener("click", function () { healthMutate("/api/health/workouts/" + encodeURIComponent(b.getAttribute("data-del-wrk") || ""), "DELETE", null, t("hl_deleted")); }); });
  }
  const sList = document.getElementById("hl-sym-list");
  if (sList) {
    const syms = ov.symptoms || [];
    sList.innerHTML = syms.length ? syms.slice(0, 30).map(function (s) {
      return "<article class='mem-card' data-sym-id='" + escapeHtml(s.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><span class='hl-sev" + (s.severity >= 4 ? " is-high" : "") + "'>" + s.severity + "/5</span><span class='mem-card-title'>" + escapeHtml(s.symptom) + "</span></div>"
        + "<div class='flex items-center gap-1.5'><span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(s.date + (s.time ? " " + s.time : "")) + "</span>"
        + "<button type='button' data-del-sym='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>✕</button></div></div>"
        + "<p class='mem-card-copy'>" + escapeHtml([s.body_area, s.triggers, s.description].filter(Boolean).join(" · ")) + "</p></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("hl_sym_empty")) + "</div>");
    sList.querySelectorAll("[data-del-sym]").forEach(function (b) { b.addEventListener("click", function () { healthMutate("/api/health/symptoms/" + encodeURIComponent(b.getAttribute("data-del-sym") || ""), "DELETE", null, t("hl_deleted")); }); });
  }
  const aList = document.getElementById("hl-apt-list");
  if (aList) {
    const appts = ov.appointments || [];
    aList.innerHTML = appts.length ? appts.slice(0, 30).map(function (a) {
      return "<article class='mem-card" + (a.status === "upcoming" ? " is-unread" : "") + "' data-apt-id='" + escapeHtml(a.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><span class='mod-pill'>" + escapeHtml(a.status) + "</span><span class='mem-card-title'>" + escapeHtml(a.title) + "</span></div>"
        + "<div class='flex items-center gap-1.5'><span class='text-2xs font-mono text-[#4BB8E8]'>" + escapeHtml(a.date + (a.start_time ? " " + a.start_time : "")) + "</span>"
        + (a.status === "upcoming" ? ("<button type='button' data-done-apt='" + escapeHtml(a.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("hl_mark_done")) + "</button>") : "")
        + "<button type='button' data-del-apt='" + escapeHtml(a.id) + "' class='wb-btn wb-btn-sm'>✕</button></div></div>"
        + "<p class='mem-card-copy'>" + escapeHtml([a.doctor, a.specialty, a.location, a.prep_notes].filter(Boolean).join(" · ")) + "</p></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("hl_apt_empty")) + "</div>");
    aList.querySelectorAll("[data-done-apt]").forEach(function (b) { b.addEventListener("click", function () { healthMutate("/api/health/appointments/" + encodeURIComponent(b.getAttribute("data-done-apt") || ""), "PATCH", { status: "completed" }, t("hl_apt_updated")); }); });
    aList.querySelectorAll("[data-del-apt]").forEach(function (b) { b.addEventListener("click", function () { healthMutate("/api/health/appointments/" + encodeURIComponent(b.getAttribute("data-del-apt") || ""), "DELETE", null, t("hl_deleted")); }); });
  }
  const setVal = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v === null || v === undefined ? "" : String(v); } };
  const setChk = function (id, v) { const el = document.getElementById(id); if (el) { el.checked = Boolean(v); } };
  setVal("hl-set-unit", st.weight_unit || "kg"); setVal("hl-set-tw", st.target_weight);
  setVal("hl-set-water", st.water_goal_ml || 2500); setVal("hl-set-sleep", st.sleep_goal_hours || 8);
  setVal("hl-set-stand", st.standing_goal_min || 120); setVal("hl-set-sit", st.max_sitting_alert_min || 480);
  setChk("hl-set-cyc-chk", st.enable_cycle_tracking); setVal("hl-set-cyc-len", st.cycle_avg_length || 28);
  setChk("hl-cal-sync-chk", st.sync_to_work_calendar); setChk("hl-cal-mask-chk", st.mask_shared_titles !== false);
  setT("hl-summary-pre", ov.weekly_summary_md || "");
  ["hl-w-date", "hl-sym-date", "hl-apt-date"].forEach(function (id) { const el = document.getElementById(id); if (el && !el.value) { el.value = ov.today || ""; } });
  if (typeof renderHealthCalendar === "function") { renderHealthCalendar(ov); }
}

async function loadHealthOverview(month) {
  try {
    const q = month ? ("?month=" + encodeURIComponent(month)) : "";
    const r = await fetch("/api/health" + q), d = await safeJson(r);
    if (r.ok && d) { renderHealthHub(d); }
  } catch (_e) {}
}

async function healthMutate(url, method, body, okMsg) {
  try {
    const r = await fetch(url, { method: method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const d = await safeJson(r);
    if (!r.ok) { throw new Error((d && d.detail) || "Request failed."); }
    renderHealthHub(d);
    if (okMsg) { setHealthStatus(okMsg); }
    return d;
  } catch (err) { setHealthStatus(err.message || "Request failed."); return null; }
}

async function openHealthHub(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("health_vitality")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("health-modal");
  if (!modal) { return; }
  setHealthTab(tab || healthActiveTab || "today");
  await loadHealthOverview("");
  if (!modal.open) { modal.showModal(); }
}

function bindHealthUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-health", mod: "health_vitality", label: t("hl_title"), sub: "Cleric · Local", kbd: "", run: function () { openHealthHub("today"); } }; });
  const railBtn = document.getElementById("rail-health-btn"), modal = document.getElementById("health-modal");
  if (railBtn) { railBtn.addEventListener("click", function () { openHealthHub("today"); }); }
  const closeBtn = document.getElementById("close-health-modal"), doneBtn = document.getElementById("hl-done-btn");
  if (closeBtn && modal) { closeBtn.addEventListener("click", function () { modal.close(); }); }
  if (doneBtn && modal) { doneBtn.addEventListener("click", function () { modal.close(); }); }
  document.querySelectorAll("#health-tablist [role='tab']").forEach(function (btn) { btn.addEventListener("click", function () { setHealthTab(btn.getAttribute("data-hl-tab") || "today"); }); });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#health-tablist [role='tab']", function (btn) { setHealthTab(btn.getAttribute("data-hl-tab") || "today"); }); }
  document.querySelectorAll("[data-hl-delta-water]").forEach(function (btn) { btn.addEventListener("click", function () { healthMutate("/api/health/quick", "POST", { water_delta_ml: Number(btn.getAttribute("data-hl-delta-water")) }, t("hl_quick_ok")); }); });
  document.querySelectorAll("[data-hl-delta-stand]").forEach(function (btn) { btn.addEventListener("click", function () { healthMutate("/api/health/quick", "POST", { standing_delta_min: Number(btn.getAttribute("data-hl-delta-stand")) }, t("hl_quick_ok")); }); });
  document.querySelectorAll("[data-hl-delta-sit]").forEach(function (btn) { btn.addEventListener("click", function () { healthMutate("/api/health/quick", "POST", { sitting_delta_min: Number(btn.getAttribute("data-hl-delta-sit")) }, t("hl_quick_ok")); }); });
  const dDate = document.getElementById("hl-d-date");
  if (dDate) { dDate.addEventListener("change", function () { if (healthOverview) { const hit = (healthOverview.daily_logs || []).find(function (l) { return l.date === dDate.value; }); hydrateHealthDailyForm(healthOverview, hit || { date: dDate.value }); } }); }
  const numOrNull = function (id) { const v = ((document.getElementById(id) || {}).value || "").trim(); return v === "" ? null : Number(v); };
  const valStr = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
  const dForm = document.getElementById("hl-daily-form");
  if (dForm) {
    dForm.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!valStr("hl-d-date")) { return; }
      healthMutate("/api/health/daily", "PUT", {
        date: valStr("hl-d-date"), weight: numOrNull("hl-d-weight"), water_ml: Number(valStr("hl-d-water") || 0),
        standing_min: Number(valStr("hl-d-stand") || 0), sitting_min: Number(valStr("hl-d-sit") || 0),
        sleep_hours: numOrNull("hl-d-sleep"), sleep_quality: Number(valStr("hl-d-squal") || 0),
        energy: Number(valStr("hl-d-energy") || 0), steps: Number(valStr("hl-d-steps") || 0),
        cycle_flow: valStr("hl-d-flow"), cycle_notes: valStr("hl-d-cyc-notes"), notes: valStr("hl-d-notes"),
      }, t("hl_day_saved"));
    });
  }
  const wForm = document.getElementById("hl-wrk-form");
  if (wForm) {
    wForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valStr("hl-w-act") || !valStr("hl-w-date")) { return; }
      const ok = await healthMutate("/api/health/workouts", "POST", { date: valStr("hl-w-date"), activity: valStr("hl-w-act"), duration_min: Number(valStr("hl-w-dur") || 30), intensity: valStr("hl-w-int") || "moderate", notes: valStr("hl-w-notes") }, t("hl_wrk_saved"));
      if (ok) { const a = document.getElementById("hl-w-act"), n = document.getElementById("hl-w-notes"); if (a) { a.value = ""; } if (n) { n.value = ""; } }
    });
  }
  const sForm = document.getElementById("hl-sym-form");
  if (sForm) {
    sForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valStr("hl-sym-name") || !valStr("hl-sym-date")) { return; }
      const ok = await healthMutate("/api/health/symptoms", "POST", { date: valStr("hl-sym-date"), time: valStr("hl-sym-time"), symptom: valStr("hl-sym-name"), severity: Number(valStr("hl-sym-sev") || 2), body_area: valStr("hl-sym-area"), triggers: valStr("hl-sym-trig"), description: valStr("hl-sym-desc") }, t("hl_sym_saved"));
      if (ok) { ["hl-sym-name", "hl-sym-area", "hl-sym-trig", "hl-sym-desc"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } }); }
    });
  }
  const aForm = document.getElementById("hl-apt-form");
  if (aForm) {
    aForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valStr("hl-apt-title") || !valStr("hl-apt-date")) { return; }
      const ok = await healthMutate("/api/health/appointments", "POST", { title: valStr("hl-apt-title"), doctor: valStr("hl-apt-doc"), specialty: valStr("hl-apt-spec"), location: valStr("hl-apt-loc"), date: valStr("hl-apt-date"), start_time: valStr("hl-apt-start"), end_time: valStr("hl-apt-end"), prep_notes: valStr("hl-apt-prep") }, t("hl_apt_saved"));
      if (ok) { ["hl-apt-title", "hl-apt-doc", "hl-apt-spec", "hl-apt-loc", "hl-apt-prep"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } }); }
    });
  }
  const setForm = document.getElementById("hl-settings-form");
  if (setForm) {
    setForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const tw = numOrNull("hl-set-tw");
      healthMutate("/api/health/settings", "PATCH", {
        weight_unit: valStr("hl-set-unit") || "kg", target_weight: tw, clear_target_weight: tw === null,
        water_goal_ml: Number(valStr("hl-set-water") || 2500), sleep_goal_hours: Number(valStr("hl-set-sleep") || 8),
        standing_goal_min: Number(valStr("hl-set-stand") || 120), max_sitting_alert_min: Number(valStr("hl-set-sit") || 480),
        enable_cycle_tracking: Boolean((document.getElementById("hl-set-cyc-chk") || {}).checked),
        cycle_avg_length: Number(valStr("hl-set-cyc-len") || 28),
      }, t("hl_set_saved"));
    });
  }
  const impBtn = document.getElementById("hl-import-btn"), impInp = document.getElementById("hl-import-file");
  if (impBtn && impInp) {
    impBtn.addEventListener("click", async function () {
      const f = impInp.files && impInp.files[0];
      if (!f) { setHealthStatus(t("hl_imp_pick")); return; }
      const fd = new FormData(); fd.append("file", f);
      try {
        const r = await fetch("/api/health/import", { method: "POST", body: fd });
        const d = await safeJson(r);
        if (!r.ok) { throw new Error((d && d.detail) || "Import failed."); }
        impInp.value = "";
        if (d && d.overview) { renderHealthHub(d.overview); }
        setHealthStatus(t("hl_imp_ok", { days: d.imported_days || 0, workouts: d.imported_workouts || 0 }));
      } catch (err) { setHealthStatus(err.message || "Import failed."); }
    });
  }
}
"""
