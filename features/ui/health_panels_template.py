"""Secondary tab panels for Health & Vitality Hub: Medical, Calendar & Cleric Summary/Settings."""

HEALTH_MEDICAL_PANEL_HTML: str = (
    '<section id="hl-panel-medical" role="tabpanel" aria-labelledby="hl-tab-medical" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<div class="flex flex-col gap-2.5">'
    '<form id="hl-sym-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_sym_head">Log Symptom or Note</span>'
    '<button type="submit" data-i18n="hl_sym_add" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Log Symptom</button></div>'
    '<div class="fg-grid-2">'
    '<input id="hl-sym-name" type="text" maxlength="100" aria-label="Symptom name" data-i18n-placeholder="hl_sym_ph" placeholder="Symptom (e.g. Tension headache, knee ache)" class="fg-inp"/>'
    '<input id="hl-sym-area" type="text" maxlength="60" aria-label="Body area or tag" data-i18n-placeholder="hl_sym_area_ph" placeholder="Area / Tag (e.g. neck, digestion)" class="fg-inp"/>'
    "</div>"
    '<div class="hl-form-grid">'
    '<input id="hl-sym-date" type="date" aria-label="Symptom date" class="fg-inp"/>'
    '<input id="hl-sym-time" type="time" aria-label="Symptom time" class="fg-inp"/>'
    '<select id="hl-sym-sev" aria-label="Symptom severity 1 to 5" class="mod-agent-sel"><option value="1">1 · Mild</option><option value="2" selected>2 · Noticeable</option><option value="3">3 · Moderate</option><option value="4">4 · Strong</option><option value="5">5 · Severe</option></select>'
    "</div>"
    '<input id="hl-sym-trig" type="text" maxlength="200" aria-label="Possible triggers" data-i18n-placeholder="hl_sym_trig_ph" placeholder="Possible triggers (e.g. low sleep, long sitting, screen glare)" class="fg-inp"/>'
    '<input id="hl-sym-desc" type="text" maxlength="800" aria-label="Symptom description" data-i18n-placeholder="hl_sym_desc_ph" placeholder="Description &amp; context for your doctor…" class="fg-inp"/>'
    "</form>"
    '<div id="hl-sym-list" class="flex flex-col gap-2"></div>'
    "</div>"
    '<div class="flex flex-col gap-2.5">'
    '<form id="hl-apt-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_apt_head">Doctor Appointments</span>'
    '<button type="submit" data-i18n="hl_apt_add" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Add Appointment</button></div>'
    '<div class="fg-grid-2">'
    '<input id="hl-apt-title" type="text" maxlength="120" aria-label="Appointment title" data-i18n-placeholder="hl_apt_title_ph" placeholder="Title (e.g. Annual Blood Panel, Dentist)" class="fg-inp"/>'
    '<input id="hl-apt-doc" type="text" maxlength="100" aria-label="Doctor name" data-i18n-placeholder="hl_apt_doc_ph" placeholder="Doctor / Clinic" class="fg-inp"/>'
    "</div>"
    '<div class="fg-grid-2">'
    '<input id="hl-apt-spec" type="text" maxlength="80" aria-label="Medical specialty" data-i18n-placeholder="hl_apt_spec_ph" placeholder="Specialty (e.g. GP, Physio)" class="fg-inp"/>'
    '<input id="hl-apt-loc" type="text" maxlength="160" aria-label="Appointment location" data-i18n-placeholder="hl_apt_loc_ph" placeholder="Address / Room" class="fg-inp"/>'
    "</div>"
    '<div class="hl-form-grid">'
    '<input id="hl-apt-date" type="date" aria-label="Appointment date" class="fg-inp"/>'
    '<input id="hl-apt-start" type="time" aria-label="Appointment start time" class="fg-inp"/>'
    '<input id="hl-apt-end" type="time" aria-label="Appointment end time" class="fg-inp"/>'
    "</div>"
    '<input id="hl-apt-prep" type="text" maxlength="1000" aria-label="Preparation questions for doctor" data-i18n-placeholder="hl_apt_prep_ph" placeholder="Prep notes &amp; questions to ask your doctor…" class="fg-inp"/>'
    "</form>"
    '<div id="hl-apt-list" class="flex flex-col gap-2"></div>'
    "</div></div></section>"
)

HEALTH_CALENDAR_PANEL_HTML: str = (
    '<section id="hl-panel-calendar" role="tabpanel" aria-labelledby="hl-tab-calendar" hidden class="mem-panel">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><div class="flex items-center gap-2 flex-wrap">'
    '<button id="hl-cal-prev" type="button" aria-label="Previous month" class="wb-btn wb-btn-sm">‹</button>'
    '<span id="hl-cal-month-lbl" class="mem-card-title font-mono">2026-11</span>'
    '<button id="hl-cal-next" type="button" aria-label="Next month" class="wb-btn wb-btn-sm">›</button>'
    "</div>"
    '<div class="flex items-center gap-2 flex-wrap">'
    '<a id="hl-cal-ics-link" href="/api/health/calendar.ics" download="realm-health-appointments.ics" data-i18n="hl_cal_ics" class="wb-btn wb-btn-sm">Download .ics</a>'
    '<label class="mem-switch-row"><span data-i18n="hl_cal_sync">Share to Work Calendar</span><input id="hl-cal-sync-chk" type="checkbox" switch role="switch"/></label>'
    '<label class="mem-switch-row"><span data-i18n="hl_cal_mask">Mask Shared Titles</span><input id="hl-cal-mask-chk" type="checkbox" switch role="switch" checked/></label>'
    "</div></div>"
    '<div class="flex items-center gap-3 flex-wrap text-2xs text-[#738196]">'
    '<span class="inline-flex items-center gap-1"><i class="hl-dot hl-dot-appt"></i><span data-i18n="hl_leg_appt">Appointment</span></span>'
    '<span class="inline-flex items-center gap-1"><i class="hl-dot hl-dot-wrk"></i><span data-i18n="hl_leg_wrk">Workout</span></span>'
    '<span class="inline-flex items-center gap-1"><i class="hl-dot hl-dot-sym"></i><span data-i18n="hl_leg_sym">Symptom</span></span>'
    '<span id="hl-leg-cyc-wrap" hidden class="inline-flex items-center gap-1"><i class="hl-dot hl-dot-cyc"></i><span data-i18n="hl_leg_cyc">Cycle</span></span>'
    "</div>"
    '<div class="hl-cal-head"><span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span><span>Sat</span><span>Sun</span></div>'
    '<div id="hl-cal-grid" class="hl-cal-grid"></div>'
    "</div>"
    '<div id="hl-cal-day-detail" class="mem-card"><span class="text-xs text-[#738196]" data-i18n="hl_cal_pick">Click any date to view appointments, workouts, and symptom notes.</span></div>'
    "</section>"
)

HEALTH_SETTINGS_PANEL_HTML: str = (
    '<section id="hl-panel-settings" role="tabpanel" aria-labelledby="hl-tab-settings" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<form id="hl-settings-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_set_head">Goals &amp; Private Trackers</span>'
    '<button type="submit" data-i18n="save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save</button></div>'
    '<div class="hl-form-grid">'
    '<label class="hl-field"><span data-i18n="hl_set_unit">Weight Unit</span><select id="hl-set-unit" aria-label="Weight unit" class="mod-agent-sel"><option value="kg">kg</option><option value="lb">lb</option></select></label>'
    '<label class="hl-field"><span data-i18n="hl_set_tw">Target Weight</span><input id="hl-set-tw" type="number" step="0.1" min="20" max="500" aria-label="Target weight" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_set_water">Water Goal (ml)</span><input id="hl-set-water" type="number" step="100" min="500" max="8000" aria-label="Daily water goal ml" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_set_sleep">Sleep Goal (h)</span><input id="hl-set-sleep" type="number" step="0.5" min="4" max="12" aria-label="Daily sleep goal hours" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_set_stand">Standing Goal (min)</span><input id="hl-set-stand" type="number" step="15" min="0" max="720" aria-label="Daily standing goal minutes" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_set_sit">Sitting Alert (min)</span><input id="hl-set-sit" type="number" step="30" min="60" max="960" aria-label="Max sitting alert threshold minutes" class="fg-inp"/></label>'
    "</div>"
    '<label class="mem-switch-row mt-1"><span data-i18n="hl_set_cyc_en">Enable Cycle / Menstruation Tracking (Opt-In, Local-Only)</span><input id="hl-set-cyc-chk" type="checkbox" switch role="switch"/></label>'
    '<label class="hl-field" style="max-width:12rem"><span data-i18n="hl_set_cyc_len">Avg Cycle Length (days)</span><input id="hl-set-cyc-len" type="number" min="20" max="45" aria-label="Average cycle length days" class="fg-inp"/></label>'
    "</form>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_sum_head">Cleric Weekly Health Report</span>'
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="hl-copy-md-btn" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button>'
    '<a href="/api/health/export.csv" download="realm-health-daily.csv" data-i18n="hl_csv_btn" class="wb-btn wb-btn-sm">Export CSV</a>'
    "</div></div>"
    '<pre id="hl-summary-pre" class="mem-daily-pre" style="max-height:16rem"></pre>'
    '<div class="flex flex-col gap-1.5 pt-2 border-t border-white/10">'
    '<span class="text-xs font-medium text-[#A0B0C8]" data-i18n="hl_imp_head">Local Import (Apple Health export.xml / .zip or CSV)</span>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<input id="hl-import-file" type="file" accept=".csv,.tsv,.xml,.zip" aria-label="Select Apple Health XML, ZIP, or CSV file" class="fg-inp flex-1 min-w-[11rem]"/>'
    '<button id="hl-import-btn" type="button" data-i18n="hl_imp_btn" class="wb-btn wb-btn-sm">Import Locally</button>'
    "</div></div>"
    "</div></div></section>"
)
