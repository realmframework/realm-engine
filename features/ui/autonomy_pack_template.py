"""HTML panels for Scheduled Agent Routines and Person Card inside Living Memory & Briefings."""

ROUTINES_PANEL_HTML: str = (
    '<section id="mem-panel-routines" role="tabpanel" aria-labelledby="mem-tab-routines" hidden class="mem-panel">'
    '<div id="rt-policy-banner" hidden role="status" data-i18n="rt_policy_off" class="rounded-lg bg-[#4BB8E8]/10 border border-[#4BB8E8]/35 px-3 py-2 text-xs text-[#EEF2F8]">Scheduled routines are disabled by your organization policy (policy.json).</div>'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="rt_sub" class="text-xs text-[#A0B0C8]">Schedule any agent on a real calendar (e.g. Every Monday at 07:00) — runs local-first with polite 24h catch-up and delivers to Briefings or Codex.</span>'
    '<button id="rt-new-btn" type="button" data-i18n="rt_new_btn" class="px-3 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition shrink-0">+ New Routine</button>'
    "</div>"
    '<div class="flex flex-col gap-1.5">'
    '<span data-i18n="rt_tpl_head" class="mod-sec-title">Starter Routines</span>'
    '<div id="rt-templates-list" class="flex flex-wrap gap-2"></div></div>'
    '<div id="rt-form-box" hidden class="mem-card">'
    '<form id="rt-form" class="flex flex-col gap-3">'
    '<div class="rt-grid-3">'
    '<label class="flex flex-col gap-1"><span data-i18n="rt_name_lbl" class="text-xs text-[#A0B0C8]">Routine Name</span><input id="rt-name-in" type="text" required maxlength="120" data-i18n-placeholder="rt_name_ph" placeholder="e.g. Monday Weekly Plan" class="wb-input"/></label>'
    '<label class="flex flex-col gap-1"><span data-i18n="rt_agent_lbl" class="text-xs text-[#A0B0C8]">Agent</span><select id="rt-agent-sel" class="wb-select"></select></label>'
    '<label class="flex flex-col gap-1"><span data-i18n="rt_deliv_lbl" class="text-xs text-[#A0B0C8]">Deliver To</span>'
    '<select id="rt-deliv-sel" class="wb-select"><option value="briefing" data-i18n="rt_deliv_brief">Briefings Inbox</option><option value="codex_note" data-i18n="rt_deliv_note">Codex Note (.md)</option><option value="both" data-i18n="rt_deliv_both">Briefing + Codex Note</option></select></label>'
    "</div>"
    '<label class="flex flex-col gap-1"><span data-i18n="rt_prompt_lbl" class="text-xs text-[#A0B0C8]">What should the agent do?</span>'
    '<textarea id="rt-prompt-in" rows="3" required maxlength="2400" data-i18n-placeholder="rt_prompt_ph" placeholder="e.g. Review open tasks and recent notes, then draft a concise 5-bullet plan for the week." class="mem-ta pc-ta"></textarea></label>'
    '<div class="rt-grid-3">'
    '<label class="flex flex-col gap-1"><span data-i18n="rt_sched_lbl" class="text-xs text-[#A0B0C8]">Calendar Schedule</span>'
    '<select id="rt-sched-kind" class="wb-select"><option value="weekly" data-i18n="rt_sk_weekly">Weekly (Pick Days)</option><option value="daily" data-i18n="rt_sk_daily">Daily</option><option value="weekdays" data-i18n="rt_sk_weekdays">Weekdays (Mon–Fri)</option><option value="monthly" data-i18n="rt_sk_monthly">Monthly (Day of Month)</option><option value="interval" data-i18n="rt_sk_interval">Every N Minutes</option></select></label>'
    '<label id="rt-time-wrap" class="flex flex-col gap-1"><span data-i18n="rt_time_lbl" class="text-xs text-[#A0B0C8]">Time (24h)</span><input id="rt-sched-time" type="time" value="07:00" class="wb-input"/></label>'
    '<label id="rt-month-wrap" hidden class="flex flex-col gap-1"><span data-i18n="rt_month_day_lbl" class="text-xs text-[#A0B0C8]">Day (1–28)</span><input id="rt-month-day" type="number" min="1" max="28" value="1" class="wb-input"/></label>'
    '<label id="rt-int-wrap" hidden class="flex flex-col gap-1"><span data-i18n="wf_sched_lbl" class="text-xs text-[#A0B0C8]">Interval (min)</span><input id="rt-sched-mins" type="number" min="5" max="10080" step="5" value="60" class="wb-input"/></label>'
    "</div>"
    '<div id="rt-days-wrap" class="flex flex-col gap-1"><span data-i18n="rt_days_lbl" class="text-xs text-[#A0B0C8]">Days</span><div id="rt-day-chips" class="pc-chip-row"></div></div>'
    '<div class="mem-hb-grid">'
    '<label class="mem-switch-row"><span data-i18n="rt_ctx_rag">Include Workspace Codex search</span><input id="rt-ctx-rag" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="rt_ctx_work">Include Work Board tasks</span><input id="rt-ctx-work" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="rt_catchup">Catch up if laptop was asleep (24h)</span><input id="rt-catchup" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="rt_allow_cloud">Allow cloud AI (off = free local AI only)</span><input id="rt-allow-cloud" type="checkbox" switch role="switch"/></label>'
    "</div>"
    '<div class="flex items-center justify-end gap-2">'
    '<button id="rt-cancel-btn" type="button" data-i18n="rt_cancel_btn" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button type="submit" data-i18n="rt_save_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Routine</button>'
    "</div></form></div>"
    '<div id="rt-plan-box" hidden class="mem-card is-unread"></div>'
    '<div id="rt-list" class="flex flex-col gap-2.5"></div>'
    '<div class="flex flex-col gap-2">'
    '<span data-i18n="rt_runs_head" class="mod-sec-title">Recent Routine Runs</span>'
    '<div id="rt-runs-list" class="flex flex-col gap-2"></div></div></section>'
)

PERSON_CARD_PANEL_HTML: str = (
    '<section id="mem-panel-person" role="tabpanel" aria-labelledby="mem-tab-person" hidden class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="pc_sub" class="text-xs text-[#A0B0C8]">Define yourself once in clean facets and control exactly which agents or REALM Classes can see each part. Local-Only facets are never sent to cloud APIs.</span>'
    '<div class="flex items-center gap-2 shrink-0">'
    '<button id="pc-add-facet-btn" type="button" data-i18n="pc_add_facet" class="wb-btn wb-btn-sm">+ Add Custom Facet</button>'
    '<button id="pc-save-btn" type="button" data-i18n="pc_save_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Person Card</button>'
    "</div></div>"
    '<div class="mem-card"><div class="rt-grid-3">'
    '<label class="flex flex-col gap-1"><span data-i18n="pc_name_lbl" class="text-xs text-[#A0B0C8]">Display Name</span><input id="pc-display-name" type="text" maxlength="80" data-i18n-placeholder="pc_name_ph" placeholder="e.g. Alex" class="wb-input"/></label>'
    '<label class="flex flex-col gap-1"><span data-i18n="pc_lang_lbl" class="text-xs text-[#A0B0C8]">Preferred Languages</span><input id="pc-languages" type="text" maxlength="80" data-i18n-placeholder="pc_lang_ph" placeholder="e.g. English, Deutsch" class="wb-input"/></label>'
    '<label class="flex flex-col gap-1"><span data-i18n="pc_tz_lbl" class="text-xs text-[#A0B0C8]">Timezone</span><input id="pc-timezone" type="text" maxlength="64" data-i18n-placeholder="pc_tz_ph" placeholder="e.g. Europe/Berlin" class="wb-input"/></label>'
    "</div></div>"
    '<div id="pc-facets-list" class="flex flex-col gap-2.5"></div>'
    '<div class="mem-hb-box">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="pc_preview_title" class="mod-sec-title">Transparency Preview — What This Agent Sees</span>'
    '<div class="flex items-center gap-2">'
    '<select id="pc-preview-agent" aria-label="Preview agent" class="mod-agent-sel"></select>'
    '<select id="pc-preview-mode" aria-label="Preview trust mode" class="mod-agent-sel"><option value="local" data-i18n="pc_preview_local">Local AI Mode</option><option value="cloud" data-i18n="pc_preview_cloud">Cloud AI Mode</option></select>'
    "</div></div>"
    '<div id="pc-preview-box"></div></div></section>'
)
