"""Native <dialog> markup for local-only Health & Vitality Hub (Cleric)."""

from features.ui.health_panels_template import (
    HEALTH_CALENDAR_PANEL_HTML,
    HEALTH_MEDICAL_PANEL_HTML,
    HEALTH_SETTINGS_PANEL_HTML,
)

HEALTH_MODAL_HTML: str = (
    '<dialog id="health-modal" closedby="any" aria-labelledby="health-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="health-modal-title" data-i18n="hl_title" class="text-lg font-semibold text-[#EEF2F8]">Health &amp; Vitality</h2>'
    '<span class="mod-pill" data-i18n="hl_priv_pill">100% Local · Cleric Protected</span>'
    "</div>"
    '<button id="close-health-modal" type="button" autofocus aria-label="Close Health Hub" data-i18n-aria-label="hl_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="health-tablist" role="tablist" aria-label="Health &amp; Vitality sections" class="mem-tabs">'
    '<button id="hl-tab-today" type="button" role="tab" data-hl-tab="today" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="hl_t_today">Today &amp; Vitality</span></button>'
    '<button id="hl-tab-sport" type="button" role="tab" data-hl-tab="sport" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="hl_t_sport">Sport &amp; Workouts</span><span id="hl-sport-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="hl-tab-medical" type="button" role="tab" data-hl-tab="medical" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="hl_t_medical">Symptoms &amp; Doctor</span><span id="hl-apt-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="hl-tab-calendar" type="button" role="tab" data-hl-tab="calendar" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="hl_t_cal">Health Calendar</span></button>'
    '<button id="hl-tab-settings" type="button" role="tab" data-hl-tab="settings" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="hl_t_set">Summary &amp; Goals</span></button>'
    "</div>"
    '<div class="mem-body">'
    # --- TAB 1: TODAY & VITALITY ---
    '<section id="hl-panel-today" role="tabpanel" aria-labelledby="hl-tab-today" class="mem-panel">'
    '<div class="hl-kpi-grid">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_water_lbl">Hydration (Water)</span><span id="hl-water-val" class="text-xs font-mono text-[#4BB8E8]">0 / 2500 ml</span></div>'
    '<div class="hl-bar"><div id="hl-water-bar" class="hl-bar-fill" style="width:0%"></div></div>'
    '<div class="flex items-center gap-1.5 flex-wrap mt-1">'
    '<button type="button" data-hl-delta-water="250" class="wb-btn wb-btn-sm">+250 ml</button>'
    '<button type="button" data-hl-delta-water="500" class="wb-btn wb-btn-sm">+500 ml</button>'
    '<button type="button" data-hl-delta-water="-250" class="wb-btn wb-btn-sm">−250</button>'
    "</div></div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_posture_lbl">Sitting vs. Standing</span><span id="hl-posture-val" class="text-xs font-mono text-[#38D399]">0m stand · 0m sit</span></div>'
    '<div class="hl-bar"><div id="hl-posture-bar" class="hl-bar-fill is-posture" style="width:0%"></div></div>'
    '<div class="flex items-center gap-1.5 flex-wrap mt-1">'
    '<button type="button" data-hl-delta-stand="30" data-i18n="hl_btn_stand30" class="wb-btn wb-btn-sm">+30m Stand</button>'
    '<button type="button" data-hl-delta-sit="60" data-i18n="hl_btn_sit60" class="wb-btn wb-btn-sm">+60m Sit</button>'
    '<span id="hl-sit-alert" hidden class="hl-alert" data-i18n="hl_sit_warn">Long sitting — take a break</span>'
    "</div></div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_weight_lbl">Weight (7d Avg)</span><span id="hl-weight-val" class="text-xs font-mono text-[#4BB8E8]">—</span></div>'
    '<svg id="hl-weight-spark" class="hl-spark" viewBox="0 0 220 44" aria-label="14-day weight trend sparkline"></svg>'
    '<span id="hl-sleep-mini" class="text-2xs text-[#738196]"></span>'
    "</div></div>"
    '<form id="hl-daily-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_daily_head">Daily Check-In</span>'
    '<button type="submit" data-i18n="hl_save_day" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Check-In</button></div>'
    '<div class="hl-form-grid">'
    '<label class="hl-field"><span data-i18n="hl_f_date">Date</span><input id="hl-d-date" type="date" aria-label="Check-in date" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_f_weight">Weight</span><input id="hl-d-weight" type="number" step="0.1" min="20" max="500" aria-label="Weight value" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_f_water">Water (ml)</span><input id="hl-d-water" type="number" step="50" min="0" max="15000" aria-label="Water ml" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_f_stand">Standing (min)</span><input id="hl-d-stand" type="number" step="5" min="0" max="1440" aria-label="Standing minutes" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_f_sit">Sitting (min)</span><input id="hl-d-sit" type="number" step="15" min="0" max="1440" aria-label="Sitting minutes" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_f_sleep">Sleep (h)</span><input id="hl-d-sleep" type="number" step="0.25" min="0" max="24" aria-label="Sleep hours" class="fg-inp"/></label>'
    '<label class="hl-field"><span data-i18n="hl_f_squal">Sleep Quality</span><select id="hl-d-squal" aria-label="Sleep quality 1 to 5" class="mod-agent-sel"><option value="0">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select></label>'
    '<label class="hl-field"><span data-i18n="hl_f_energy">Energy (1-5)</span><select id="hl-d-energy" aria-label="Daily energy 1 to 5" class="mod-agent-sel"><option value="0">—</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option></select></label>'
    '<label class="hl-field"><span data-i18n="hl_f_steps">Steps</span><input id="hl-d-steps" type="number" step="100" min="0" max="150000" aria-label="Daily steps" class="fg-inp"/></label>'
    "</div>"
    '<div id="hl-cycle-box" hidden class="fg-approval" style="padding:0.65rem 0.85rem">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_cyc_head">Cycle &amp; Menstruation (Private Opt-In)</span><span id="hl-cyc-badge" class="mod-pill"></span></div>'
    '<div class="fg-grid-2">'
    '<select id="hl-d-flow" aria-label="Cycle flow level" class="mod-agent-sel"><option value="">No flow logged</option><option value="none">None</option><option value="spotting">Spotting</option><option value="light">Light</option><option value="medium">Medium</option><option value="heavy">Heavy</option></select>'
    '<input id="hl-d-cyc-notes" type="text" maxlength="300" aria-label="Cycle notes" data-i18n-placeholder="hl_cyc_notes_ph" placeholder="Cycle notes (cramps, mood, energy…)" class="fg-inp"/>'
    "</div></div>"
    '<input id="hl-d-notes" type="text" maxlength="1000" aria-label="Daily health notes" data-i18n-placeholder="hl_d_notes_ph" placeholder="Daily reflection, recovery notes, caffeine, medication reminders…" class="fg-inp"/>'
    "</form></section>"
    # --- TAB 2: SPORT & WORKOUTS ---
    '<section id="hl-panel-sport" role="tabpanel" aria-labelledby="hl-tab-sport" hidden class="mem-panel">'
    '<div class="flex items-center gap-2 flex-wrap"><span id="hl-sport-kpi" class="mod-pill"></span><span id="hl-streak-kpi" class="mod-pill"></span></div>'
    '<form id="hl-wrk-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hl_wrk_head">Log Sport / Workout</span>'
    '<button type="submit" data-i18n="hl_wrk_add" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Log Workout</button></div>'
    '<div class="hl-form-grid">'
    '<input id="hl-w-date" type="date" aria-label="Workout date" class="fg-inp"/>'
    '<input id="hl-w-act" type="text" maxlength="60" list="hl-act-presets" aria-label="Workout activity" data-i18n-placeholder="hl_wrk_act_ph" placeholder="Activity (e.g. Run, Strength, Yoga)" class="fg-inp"/>'
    '<datalist id="hl-act-presets"><option value="Run"></option><option value="Walk"></option><option value="Strength"></option><option value="Cycling"></option><option value="Yoga"></option><option value="Swimming"></option><option value="HIIT"></option><option value="Mobility"></option></datalist>'
    '<input id="hl-w-dur" type="number" min="1" max="720" value="45" aria-label="Workout duration minutes" class="fg-inp"/>'
    '<select id="hl-w-int" aria-label="Workout intensity" class="mod-agent-sel"><option value="low">Low</option><option value="moderate" selected>Moderate</option><option value="high">High</option></select>'
    "</div>"
    '<input id="hl-w-notes" type="text" maxlength="400" aria-label="Workout notes" data-i18n-placeholder="hl_wrk_notes_ph" placeholder="Distance, PRs, how you felt…" class="fg-inp"/>'
    "</form>"
    '<div id="hl-wrk-list" class="flex flex-col gap-2"></div>'
    "</section>"
    + HEALTH_MEDICAL_PANEL_HTML
    + HEALTH_CALENDAR_PANEL_HTML
    + HEALTH_SETTINGS_PANEL_HTML
    + '</div><footer class="mem-foot">'
    '<span id="hl-status" role="status" aria-live="polite" data-i18n="hl_foot_note" class="mod-foot-note">Personal wellness log only (not medical advice) · 100% local private store, never synced or exported in packs.</span>'
    '<button id="hl-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
