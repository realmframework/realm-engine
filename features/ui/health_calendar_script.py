"""Health Calendar renderer, day timeline & Cleric summary/settings controller."""

HEALTH_CALENDAR_SCRIPT: str = r"""
let healthCalMonth = "";
let healthCalSelectedDay = "";

function shiftHealthMonth(ym, delta) {
  const parts = String(ym || "").split("-");
  const y = Number(parts[0]) || new Date().getFullYear(), m = (Number(parts[1]) || 1) - 1;
  const d = new Date(Date.UTC(y, m + delta, 1));
  return d.getUTCFullYear() + "-" + String(d.getUTCMonth() + 1).padStart(2, "0");
}

function renderHealthDayDetail(ov, dayIso) {
  const box = document.getElementById("hl-cal-day-detail");
  if (!box || !ov || !dayIso) { return; }
  healthCalSelectedDay = dayIso;
  const appts = (ov.appointments || []).filter(function (a) { return a.date === dayIso && a.status !== "cancelled"; });
  const wrks = (ov.workouts || []).filter(function (w) { return w.date === dayIso; });
  const syms = (ov.symptoms || []).filter(function (s) { return s.date === dayIso; });
  const dlog = (ov.daily_logs || []).find(function (l) { return l.date === dayIso; });
  const lines = [];
  appts.forEach(function (a) {
    lines.push("<div><strong class='text-[#4BB8E8]'>" + escapeHtml(t("hl_leg_appt")) + ":</strong> " + escapeHtml((a.start_time ? a.start_time + " · " : "") + a.title + (a.doctor ? " (" + a.doctor + ")" : "")) + (a.prep_notes ? (" — <span class='text-[#738196]'>" + escapeHtml(a.prep_notes) + "</span>") : "") + "</div>");
  });
  wrks.forEach(function (w) {
    lines.push("<div><strong class='text-[#38D399]'>" + escapeHtml(t("hl_leg_wrk")) + ":</strong> " + escapeHtml(w.activity + " · " + w.duration_min + " min (" + w.intensity + ")") + "</div>");
  });
  syms.forEach(function (s) {
    lines.push("<div><strong style='color:#F59E0B'>" + escapeHtml(t("hl_leg_sym")) + ":</strong> " + escapeHtml(s.symptom + " (" + s.severity + "/5)") + (s.description ? (" — " + escapeHtml(s.description)) : "") + "</div>");
  });
  if (dlog) {
    const bits = [];
    if (dlog.weight) { bits.push(dlog.weight + " " + ((ov.settings && ov.settings.weight_unit) || "kg")); }
    if (dlog.water_ml) { bits.push(dlog.water_ml + " ml"); }
    if (dlog.standing_min || dlog.sitting_min) { bits.push(dlog.standing_min + "m stand / " + dlog.sitting_min + "m sit"); }
    if (dlog.sleep_hours) { bits.push(dlog.sleep_hours + "h sleep"); }
    if (ov.settings && ov.settings.enable_cycle_tracking && dlog.cycle_flow && dlog.cycle_flow !== "none") { bits.push("cycle: " + dlog.cycle_flow); }
    if (bits.length) { lines.push("<div class='text-xs text-[#A0B0C8]'>" + escapeHtml(bits.join(" · ")) + "</div>"); }
  }
  box.innerHTML = "<div class='mem-card-top'><span class='mem-card-title font-mono'>" + escapeHtml(dayIso) + "</span></div>"
    + (lines.length ? ("<div class='flex flex-col gap-1 text-xs'>" + lines.join("") + "</div>") : ("<span class='text-xs text-[#738196]'>" + escapeHtml(t("hl_cal_empty_day")) + "</span>"));
}

function renderHealthCalendar(ov) {
  const grid = document.getElementById("hl-cal-grid"), lbl = document.getElementById("hl-cal-month-lbl");
  if (!grid || !ov) { return; }
  const ym = ov.month || (ov.today || "").slice(0, 7);
  healthCalMonth = ym;
  if (lbl) { lbl.textContent = ym; }
  const cycLeg = document.getElementById("hl-leg-cyc-wrap");
  if (cycLeg) { cycLeg.hidden = !(ov.settings && ov.settings.enable_cycle_tracking); }
  const parts = ym.split("-");
  const y = Number(parts[0]) || 2026, m = (Number(parts[1]) || 1) - 1;
  const firstDow = (new Date(Date.UTC(y, m, 1)).getUTCDay() + 6) % 7;
  const daysInMonth = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
  const markers = ov.calendar_markers || {};
  const cells = [];
  for (let p = 0; p < firstDow; p++) { cells.push("<div class='hl-cal-cell is-pad' aria-hidden='true'></div>"); }
  for (let d = 1; d <= daysInMonth; d++) {
    const iso = ym + "-" + String(d).padStart(2, "0");
    const mk = markers[iso] || {};
    const dots = [];
    if (Array.isArray(mk.appointments) && mk.appointments.length) { dots.push("<i class='hl-dot hl-dot-appt' title='Appointment'></i>"); }
    if (mk.workouts > 0) { dots.push("<i class='hl-dot hl-dot-wrk' title='Workout'></i>"); }
    if (mk.symptoms > 0) { dots.push("<i class='hl-dot hl-dot-sym' title='Symptom'></i>"); }
    if (mk.cycle_flow) { dots.push("<i class='hl-dot hl-dot-cyc' title='Cycle'></i>"); }
    const cls = "hl-cal-cell" + (iso === ov.today ? " is-today" : "") + (iso === healthCalSelectedDay ? " is-selected" : "");
    cells.push("<button type='button' class='" + cls + "' data-hl-cal-day='" + iso + "' aria-label='" + iso + "'><span class='hl-cal-num'>" + d + "</span><span class='hl-cal-dots'>" + dots.join("") + "</span></button>");
  }
  grid.innerHTML = cells.join("");
  grid.querySelectorAll("[data-hl-cal-day]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const iso = btn.getAttribute("data-hl-cal-day") || "";
      renderHealthDayDetail(ov, iso);
      grid.querySelectorAll(".hl-cal-cell.is-selected").forEach(function (x) { x.classList.remove("is-selected"); });
      btn.classList.add("is-selected");
    });
  });
  if (healthCalSelectedDay && healthCalSelectedDay.startsWith(ym)) { renderHealthDayDetail(ov, healthCalSelectedDay); }
  else if ((ov.today || "").startsWith(ym)) { renderHealthDayDetail(ov, ov.today); }
}

function bindHealthCalendarUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const prev = document.getElementById("hl-cal-prev"), next = document.getElementById("hl-cal-next");
  if (prev) { prev.addEventListener("click", function () { if (typeof loadHealthOverview === "function") { loadHealthOverview(shiftHealthMonth(healthCalMonth, -1)); } }); }
  if (next) { next.addEventListener("click", function () { if (typeof loadHealthOverview === "function") { loadHealthOverview(shiftHealthMonth(healthCalMonth, 1)); } }); }
  const syncChk = document.getElementById("hl-cal-sync-chk"), maskChk = document.getElementById("hl-cal-mask-chk");
  if (syncChk) { syncChk.addEventListener("change", function () { if (typeof healthMutate === "function") { healthMutate("/api/health/settings", "PATCH", { sync_to_work_calendar: Boolean(syncChk.checked) }, t("hl_cal_sync_saved")); } }); }
  if (maskChk) { maskChk.addEventListener("change", function () { if (typeof healthMutate === "function") { healthMutate("/api/health/settings", "PATCH", { mask_shared_titles: Boolean(maskChk.checked) }, t("hl_set_saved")); } }); }
  const copyBtn = document.getElementById("hl-copy-md-btn");
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      const pre = document.getElementById("hl-summary-pre");
      if (pre && navigator.clipboard) { navigator.clipboard.writeText(pre.textContent || "").catch(function () {}); if (typeof setHealthStatus === "function") { setHealthStatus(t("hl_copied_md")); } }
    });
  }
}
"""
