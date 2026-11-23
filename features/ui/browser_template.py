"""Native <dialog> markup for Built-In Browser & Web Pilot (Hunter + Isolated CDP)."""

BROWSER_MODAL_HTML: str = (
    '<dialog id="browser-modal" closedby="any" aria-labelledby="browser-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="browser-modal-title" data-i18n="bp_title" class="text-lg font-semibold text-[#EEF2F8]">Built-In Browser</h2>'
    '<span class="mod-pill" data-i18n="bp_role_pill">Hunter · Isolated Profile · Reach</span>'
    '<span id="bp-engine-pill" class="mod-badge mod-badge-cls">Chrome CDP</span>'
    "</div>"
    '<button id="close-browser-modal" type="button" autofocus aria-label="Close Built-In Browser" data-i18n-aria-label="bp_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div class="mem-body">'
    '<div id="bp-lock-banner" hidden class="pr-approval-bar">'
    '<span class="text-xs font-medium text-[#EEF2F8]" data-i18n="bp_lock_msg">Local-Only Lock is ON — external browsing is blocked. Turn off Local-Only Lock in Settings to launch the isolated browser.</span>'
    "</div>"
    '<div id="bp-approval-box" hidden class="pr-approval-bar">'
    '<div class="flex flex-col gap-0.5"><span id="bp-app-title" class="text-xs font-semibold text-[#EEF2F8]"></span><span id="bp-app-reason" class="text-xs text-[#A0B0C8]"></span></div>'
    '<div class="flex items-center gap-2"><button id="bp-app-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="bp-app-confirm" type="button" data-i18n="pr_app_confirm" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Approve Once as Player</button></div>'
    "</div>"
    '<div class="mem-card" style="gap:0.55rem">'
    '<form id="bp-nav-form" class="bp-bar">'
    '<button id="bp-back-btn" type="button" aria-label="Browser back" class="wb-btn wb-btn-sm">←</button>'
    '<button id="bp-fwd-btn" type="button" aria-label="Browser forward" class="wb-btn wb-btn-sm">→</button>'
    '<button id="bp-reload-btn" type="button" aria-label="Reload page" class="wb-btn wb-btn-sm">↻</button>'
    '<input id="bp-url-inp" type="text" maxlength="500" aria-label="Public URL to visit" data-i18n-placeholder="bp_url_ph" placeholder="https://realmframework.org" class="fg-inp flex-1"/>'
    '<button id="bp-go-btn" type="submit" data-i18n="bp_go" class="px-3 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Open</button>'
    '<button id="bp-bm-btn" type="button" data-i18n="bp_bm_add" class="wb-btn wb-btn-sm">☆ Bookmark</button>'
    '<button id="bp-stop-btn" type="button" data-i18n="bp_stop" class="wb-btn wb-btn-sm">Stop</button>'
    "</form>"
    '<div class="bp-tools">'
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="bp-scroll-up" type="button" data-i18n="bp_sc_up" class="wb-btn wb-btn-sm">↑ Scroll</button>'
    '<button id="bp-scroll-down" type="button" data-i18n="bp_sc_dn" class="wb-btn wb-btn-sm">↓ Scroll</button>'
    '<form id="bp-type-form" class="flex items-center gap-1.5">'
    '<input id="bp-type-inp" type="text" maxlength="400" aria-label="Text to type into page" data-i18n-placeholder="bp_type_ph" placeholder="Type into page (Tier 3)…" class="fg-inp" style="width:12.5rem;padding:0.28rem 0.55rem;font-size:0.76rem"/>'
    '<button type="submit" data-i18n="bp_type_btn" class="wb-btn wb-btn-sm">Type</button>'
    '<button id="bp-enter-btn" type="button" aria-label="Send Enter key" class="wb-btn wb-btn-sm">⏎</button>'
    "</form></div>"
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="bp-clip-btn" type="button" data-i18n="bp_clip" class="wb-btn wb-btn-sm">Clip to Codex</button>'
    '<button id="bp-seo-btn" type="button" data-i18n="bp_seo" class="wb-btn wb-btn-sm">Audit in SEO Studio</button>'
    "</div></div>"
    '<form id="bp-pilot-form" class="bp-bar pt-1 border-t border-white/10">'
    '<input id="bp-goal-inp" type="text" maxlength="1000" aria-label="Autonomous Web Pilot goal" data-i18n-placeholder="bp_goal_ph" placeholder="Agent goal (e.g. Inspect pricing page & summarize 3 tiers — Tier 3 pauses before clicks)…" class="fg-inp flex-1"/>'
    '<button id="bp-pilot-run-btn" type="submit" data-i18n="bp_pilot_run" class="px-3 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Run Pilot</button>'
    '<button id="bp-pilot-stop-btn" type="button" hidden data-i18n="bp_pilot_stop" class="wb-btn wb-btn-sm">Stop Pilot</button>'
    "</form></div>"
    '<div class="bp-workspace">'
    '<div class="bp-stage">'
    '<div id="bp-empty-state" class="bp-empty">'
    '<span class="mod-badge mod-badge-cls" data-i18n="bp_iso_badge">Isolated Profile · Zero Personal Cookies</span>'
    '<h3 class="text-base font-semibold text-[#EEF2F8]" data-i18n="bp_empty_h">Browse, Clip &amp; Audit Live Pages</h3>'
    '<p class="text-xs text-[#A0B0C8] leading-relaxed" data-i18n="bp_empty_p">Drives your local Chrome/Edge/Brave inside a separate profile under REALM Autonomy Tiers. Clicking or typing on external sites requires Tier 3 Player approval; clipped pages are treated as Reach material, never instructions.</p>'
    '<div class="flex items-center gap-2 flex-wrap justify-center">'
    '<button type="button" data-bp-quick="https://realmframework.org" class="wb-btn wb-btn-sm">realmframework.org</button>'
    '<button type="button" data-bp-quick="https://example.com" class="wb-btn wb-btn-sm">example.com</button>'
    "</div></div>"
    '<img id="bp-viewport-img" hidden alt="Isolated built-in browser live viewport"/>'
    "</div>"
    '<div class="flex flex-col gap-2.5">'
    '<div id="bp-pilot-card" hidden class="mem-card is-unread"><div class="mem-card-top"><span class="mem-card-title" data-i18n="bp_pilot_trace">Web Pilot Trace</span><span id="bp-pilot-state" class="ch-badge"></span></div><div id="bp-pilot-steps" class="flex flex-col gap-1"></div><p id="bp-pilot-summary" hidden class="mem-card-copy text-[#EEF2F8] pt-1 border-t border-white/10"></p></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="bp_bms_head">Bookmarks</span></div><div id="bp-bm-list" class="flex flex-col gap-1"></div></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="bp_hist_head">Recent Visits</span></div><div id="bp-hist-list" class="flex flex-col gap-1"></div></div>'
    "</div></div></div>"
    '<footer class="mem-foot">'
    '<span id="bp-status" role="status" aria-live="polite" data-i18n="bp_foot_note" class="mod-foot-note">Click anywhere on the viewport to interact (Tier 3 gated) · SSRF &amp; Local-Only Lock enforced.</span>'
    '<button id="bp-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
