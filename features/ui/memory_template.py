"""Native <dialog> markup for Living Memory (USER.md / MEMORY.md), Person Card, Routines & Briefings."""

from features.ui.autonomy_pack_template import (
    PERSON_CARD_PANEL_HTML,
    ROUTINES_PANEL_HTML,
)

MEMORY_MODAL_HTML: str = (
    '<dialog id="memory-modal" closedby="any" aria-labelledby="memory-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="memory-modal-title" data-i18n="mem_title" class="text-lg font-semibold text-[#EEF2F8]">Living Memory &amp; Briefings</h2>'
    '<span id="mem-area-pill" class="mod-pill">knowledge_base</span>'
    "</div>"
    '<div class="flex items-center gap-2 shrink-0">'
    '<button id="mem-run-hb-btn" type="button" data-i18n="mem_run_hb" class="wb-btn wb-btn-sm">Run Heartbeat</button>'
    '<button id="close-memory-modal" type="button" autofocus aria-label="Close Living Memory" data-i18n-aria-label="mem_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</div></header>"
    '<div id="memory-tablist" role="tablist" aria-label="Memory sections" class="mem-tabs">'
    '<button id="mem-tab-briefings" type="button" role="tab" data-mem-tab="briefings" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="mem_t_briefings">Briefings</span><span id="mem-briefings-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="mem-tab-routines" type="button" role="tab" data-mem-tab="routines" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="mem_t_routines">Routines</span></button>'
    '<button id="mem-tab-person" type="button" role="tab" data-mem-tab="person" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="mem_t_person">Person Card</span></button>'
    '<button id="mem-tab-proposals" type="button" role="tab" data-mem-tab="proposals" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="mem_t_proposals">Curation Queue</span><span id="mem-proposals-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="mem-tab-docs" type="button" role="tab" data-mem-tab="docs" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="mem_t_docs">USER.md &amp; MEMORY.md</span></button>'
    '<button id="mem-tab-daily" type="button" role="tab" data-mem-tab="daily" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="mem_t_daily">Daily Log</span></button>'
    "</div>"
    '<div class="mem-body">'
    '<section id="mem-panel-briefings" role="tabpanel" aria-labelledby="mem-tab-briefings" class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="mem_brf_sub" class="text-xs text-[#A0B0C8]">Quiet zero-token local checks — stays silent unless something genuinely matters.</span>'
    '<button id="mem-read-all-btn" type="button" data-i18n="mem_read_all" class="text-xs text-[#4BB8E8] hover:underline">Mark all read</button>'
    "</div>"
    '<div id="mem-briefings-list" class="flex flex-col gap-2.5"></div>'
    '<div class="mem-hb-box">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="mem_hb_head" class="mod-sec-title">Local Heartbeat Controls</span>'
    '<span id="mem-hb-last" class="text-2xs font-mono text-[#738196]"></span>'
    "</div>"
    '<div class="mem-hb-grid">'
    '<label class="mem-switch-row"><span data-i18n="mem_hb_en">Enable Heartbeat</span><input id="mem-hb-enabled" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="mem_hb_work">Work Board deadlines</span><input id="mem-hb-work" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="mem_hb_curate">Memory curation scan</span><input id="mem-hb-curate" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="mem_hb_daily">Quiet daily check-in</span><input id="mem-hb-daily" type="checkbox" switch role="switch" checked/></label>'
    '<label class="mem-switch-row"><span data-i18n="mem_hb_int">Check interval</span>'
    '<select id="mem-hb-interval" class="mod-agent-sel"><option value="15">15 min</option><option value="30">30 min</option><option value="60" selected>60 min</option><option value="180">3 hours</option></select></label>'
    "</div></div></section>"
    + ROUTINES_PANEL_HTML
    + PERSON_CARD_PANEL_HTML
    + '<section id="mem-panel-proposals" role="tabpanel" aria-labelledby="mem-tab-proposals" hidden class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="mem_prop_sub" class="text-xs text-[#A0B0C8]">Approve insights to append cleanly to USER.md or MEMORY.md — zero silent mutations.</span>'
    '<button id="mem-curate-btn" type="button" data-i18n="mem_curate_now" class="wb-btn wb-btn-sm">✦ Scan Daily Notes</button>'
    "</div>"
    '<form id="mem-prop-form" class="flex items-center gap-2 flex-wrap">'
    '<select id="mem-prop-target" aria-label="Memory target" class="mod-agent-sel"><option value="user">USER.md</option><option value="workspace" selected>MEMORY.md</option></select>'
    '<input id="mem-prop-input" type="text" maxlength="480" aria-label="Memory proposal" placeholder="Propose a fact, preference, or decision to remember…" data-i18n-placeholder="mem_prop_ph" class="flex-1 min-w-[14rem] rounded-lg bg-[#04060F] border border-white/15 px-3 py-1.5 text-xs text-[#EEF2F8] outline-none focus:border-[#4BB8E8]"/>'
    '<button type="submit" data-i18n="mem_prop_add" class="wb-btn wb-btn-sm">+ Queue</button>'
    "</form>"
    '<div id="mem-proposals-list" class="flex flex-col gap-2.5"></div>'
    "</section>"
    '<section id="mem-panel-docs" role="tabpanel" aria-labelledby="mem-tab-docs" hidden class="mem-panel">'
    '<label for="mem-inject-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-white/10 px-4 py-3 cursor-pointer select-none">'
    '<span><span data-i18n="mem_inject_lbl" class="block text-sm font-medium text-[#EEF2F8]">Inject Living Memory into AI Prompts</span>'
    '<span data-i18n="mem_inject_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Gives Chat &amp; Copilot your curated USER.md and active workspace MEMORY.md as framed, read-only context.</span></span>'
    '<input id="mem-inject-toggle" type="checkbox" switch role="switch" checked class="shrink-0"/></label>'
    '<div class="mem-doc-grid">'
    '<div class="mem-card">'
    '<div class="mem-card-top flex-nowrap items-start"><div class="min-w-0 flex-1"><div class="mem-card-title">USER.md</div><span data-i18n="mem_user_sub" class="block text-xs text-[#738196]">Global profile, preferences &amp; communication rules</span></div>'
    '<button id="mem-save-user-btn" type="button" data-i18n="save" class="wb-btn wb-btn-sm shrink-0">Save</button></div>'
    '<textarea id="mem-user-ta" aria-label="USER.md editor" class="mem-ta" spellcheck="false" placeholder="# User Profile &amp; Preferences&#10;- Prefer concise, evidence-first answers.&#10;- Focus areas: ..."></textarea>'
    "</div>"
    '<div class="mem-card">'
    '<div class="mem-card-top flex-nowrap items-start"><div class="min-w-0 flex-1"><div class="mem-card-title">MEMORY.md <span id="mem-ws-lbl" class="text-xs font-mono text-[#4BB8E8]"></span></div><span data-i18n="mem_ws_sub" class="block text-xs text-[#738196]">Long-term curated decisions &amp; facts for this workspace</span></div>'
    '<button id="mem-save-ws-btn" type="button" data-i18n="save" class="wb-btn wb-btn-sm shrink-0">Save</button></div>'
    '<textarea id="mem-ws-ta" aria-label="Workspace MEMORY.md editor" class="mem-ta" spellcheck="false" placeholder="# Workspace Memory&#10;- Key architectural decisions &amp; project context..."></textarea>'
    "</div></div></section>"
    '<section id="mem-panel-daily" role="tabpanel" aria-labelledby="mem-tab-daily" hidden class="mem-panel">'
    '<form id="mem-daily-form" class="flex items-center gap-2 flex-wrap">'
    '<input id="mem-daily-input" type="text" maxlength="1800" aria-label="Daily log entry" placeholder="Log a note (prefix with Remember:, Decision:, Goal:, or Preference: for curation)…" data-i18n-placeholder="mem_daily_ph" class="flex-1 min-w-[16rem] rounded-lg bg-[#04060F] border border-white/15 px-3 py-2 text-xs text-[#EEF2F8] outline-none focus:border-[#4BB8E8]"/>'
    '<button type="submit" data-i18n="mem_daily_add" class="px-3.5 py-2 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Append</button>'
    "</form>"
    '<div class="flex items-center justify-between gap-2"><span id="mem-daily-heading" class="mod-sec-title">Today</span><span data-i18n="mem_daily_tip" class="text-xs text-[#738196]">Stored as plain Markdown in memory/daily/YYYY-MM-DD.md</span></div>'
    '<pre id="mem-daily-view" class="mem-daily-pre"></pre>'
    "</section>"
    "</div>"
    '<footer class="mem-foot">'
    '<span id="mem-status" role="status" aria-live="polite" data-i18n="mem_foot_note" class="mod-foot-note">100% local plain-text Markdown — inspect, edit, or delete anytime.</span>'
    '<button id="mem-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
