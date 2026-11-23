"""Native <dialog> markup for Opt-In Messaging Channels Bridge (Shortcuts/Webhook & Telegram)."""

CHANNELS_MODAL_HTML: str = (
    '<dialog id="channels-modal" closedby="any" aria-labelledby="ch-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="ch-modal-title" data-i18n="ch_title" class="text-lg font-semibold text-[#EEF2F8]">Messaging Channels Bridge</h2>'
    '<span class="mod-pill" data-i18n="ch_role_pill">Cleric · Mobile Capture · Reach</span>'
    '<span id="ch-pend-pill" hidden class="ch-badge ch-badge-pend">0</span>'
    "</div>"
    '<button id="close-channels-modal" type="button" autofocus aria-label="Close Messaging Channels Bridge" data-i18n-aria-label="ch_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="channels-tablist" role="tablist" focusgroup="tablist nomemory" aria-label="Messaging Channels sections" data-i18n-aria-label="ch_tabs_aria" class="mem-tabs">'
    '<button id="ch-tab-inbox" type="button" role="tab" data-ch-tab="inbox" aria-selected="true" focusgroupstart tabindex="0" class="mem-tab"><span data-i18n="ch_t_inbox">Inbox &amp; Quick Capture</span><span id="ch-pend-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="ch-tab-webhook" type="button" role="tab" data-ch-tab="webhook" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="ch_t_webhook">Shortcuts &amp; Webhook</span></button>'
    '<button id="ch-tab-telegram" type="button" role="tab" data-ch-tab="telegram" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="ch_t_telegram">Telegram Bot (Opt-In)</span></button>'
    "</div>"
    '<div class="mem-body">'
    # --- TAB 1: INBOX & QUICK CAPTURE ---
    '<section id="ch-panel-inbox" role="tabpanel" aria-labelledby="ch-tab-inbox" class="mem-panel">'
    '<form id="ch-sim-form" class="mem-card">'
    '<div class="mem-card-top">'
    '<span class="mem-card-title" data-i18n="ch_sim_head">Quick Capture &amp; Offline Parser Test</span>'
    '<label class="mem-switch-row shrink-0"><span data-i18n="ch_auto_lbl">Auto-apply Tier 1 captures</span><input id="ch-auto-chk" type="checkbox" switch role="switch" aria-label="Auto-apply Tier 1 captures" data-i18n-aria-label="ch_auto_lbl"/></label>'
    "</div>"
    '<p class="mem-card-copy" data-i18n="ch_sim_copy">Incoming texts are parsed 100% offline into Health &amp; Vitality metrics, Work OS tasks, or Codex mobile-inbox.md notes. Treated as Reach material — never executed as commands.</p>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<input id="ch-sim-text" type="text" maxlength="1000" aria-label="Mobile capture message" data-i18n-aria-label="ch_sim_aria" data-i18n-placeholder="ch_sim_ph" placeholder="e.g. 78.2kg, 500ml water, 6k run 35min or task: Send proposal due 2026-12-01" class="fg-inp flex-1 min-w-[14rem]"/>'
    '<button id="ch-sim-btn" type="submit" data-i18n="ch_sim_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition shrink-0">Capture</button>'
    "</div>"
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button type="button" data-ch-sample="78.2kg, 500ml water, 6k run 35min" data-i18n="ch_smp_health" class="fg-chip">Sample: Health</button>'
    '<button type="button" data-ch-sample="task: Review release checklist due 2026-12-01 #high" data-i18n="ch_smp_task" class="fg-chip">Sample: Task</button>'
    '<button type="button" data-ch-sample="note: Idea for onboarding walkthrough" data-i18n="ch_smp_note" class="fg-chip">Sample: Codex Note</button>'
    "</div></form>"
    '<div class="flex items-center justify-between gap-2">'
    '<span class="mod-sec-title" data-i18n="ch_queue_head">Capture Inbox &amp; Review Queue</span>'
    '<button id="ch-refresh-btn" type="button" data-i18n="ch_refresh" class="wb-btn wb-btn-sm">Refresh</button>'
    "</div>"
    '<div id="ch-inbox-list" class="flex flex-col gap-2"></div>'
    "</section>"
    # --- TAB 2: SHORTCUTS & WEBHOOK ---
    '<section id="ch-panel-webhook" role="tabpanel" aria-labelledby="ch-tab-webhook" hidden class="mem-panel">'
    '<form id="ch-wh-cfg-form" class="mem-card">'
    '<div class="mem-card-top">'
    '<span class="mem-card-title" data-i18n="ch_wh_cfg_head">Local Authenticated Webhook (Apple Shortcuts / Signal Bridge)</span>'
    '<button id="ch-wh-save-btn" type="submit" data-i18n="save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save</button>'
    "</div>"
    '<div class="fg-grid-2" style="gap:1.25rem;align-items:center">'
    '<label class="mem-switch-row"><span data-i18n="ch_wh_enable">Accept authenticated webhook captures</span><input id="ch-wh-chk" type="checkbox" switch role="switch" aria-label="Accept authenticated webhook captures" data-i18n-aria-label="ch_wh_enable"/></label>'
    '<div class="flex items-center gap-2"><label for="ch-sub-inp" class="text-xs text-[#A0B0C8] shrink-0" data-i18n="ch_sub_lbl">Codex inbox folder</label>'
    '<input id="ch-sub-inp" type="text" maxlength="48" aria-label="Codex inbox subfolder" data-i18n-aria-label="ch_sub_lbl" value="inbox" class="fg-inp font-mono"/></div>'
    "</div></form>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="ch_wh_tok_head">Endpoint &amp; Bearer Token (0600 Owner-Only)</span>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<button id="ch-wh-rot-btn" type="button" data-i18n="ch_wh_rot" class="wb-btn wb-btn-sm">Rotate &amp; Reveal Token</button>'
    '<button id="ch-wh-copy-btn" type="button" data-i18n="ch_wh_copy" class="wb-btn wb-btn-sm">Copy cURL</button>'
    "</div></div>"
    '<div class="fg-grid-2" style="gap:1.25rem;align-items:center">'
    '<div><span class="text-2xs text-[#738196] block mb-1" data-i18n="ch_wh_url_lbl">Endpoint URL</span><code id="ch-wh-url" class="text-xs font-mono text-[#4BB8E8] break-all">http://127.0.0.1:8000/api/channels/webhook</code></div>'
    '<div><span class="text-2xs text-[#738196] block mb-1" data-i18n="ch_wh_hint_lbl">Active Token (masked)</span><code id="ch-wh-hint" class="text-xs font-mono text-[#EEF2F8]">—</code></div>'
    "</div>"
    '<div id="ch-wh-new-tok" hidden class="fg-approval">'
    '<span class="text-xs font-semibold text-[#EEF2F8]" data-i18n="ch_wh_new_head">New Bearer Token (shown once — paste into Apple Shortcuts):</span>'
    '<code id="ch-wh-new-val" class="text-xs font-mono text-[#4BB8E8] break-all select-all"></code>'
    "</div>"
    '<pre id="ch-wh-snippet" class="mem-daily-pre"></pre>'
    "</div></section>"
    # --- TAB 3: TELEGRAM BOT (OPT-IN) ---
    '<section id="ch-panel-telegram" role="tabpanel" aria-labelledby="ch-tab-telegram" hidden class="mem-panel">'
    '<div id="ch-tg-lock" hidden class="pr-approval-bar">'
    '<span class="text-xs font-medium text-[#EEF2F8]" data-i18n="ch_tg_lock_msg">Local-Only Lock is ON — Telegram polling and outbound replies are blocked. Use Apple Shortcuts / Webhook locally, or disable Local-Only Lock in Settings.</span>'
    "</div>"
    '<form id="ch-tg-tok-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="ch_tg_tok_head">Telegram Bot Token (Stored Owner-Only 0600)</span>'
    '<span id="ch-tg-tok-hint" class="ch-badge">Not set</span></div>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<input id="ch-tg-tok-inp" type="password" autocomplete="off" maxlength="200" aria-label="Telegram Bot Token" data-i18n-aria-label="ch_tg_tok_head" data-i18n-placeholder="ch_tg_tok_ph" placeholder="123456:ABC-DEF… (from @BotFather)" class="fg-inp font-mono flex-1 min-w-[14rem]"/>'
    '<button id="ch-tg-tok-btn" type="submit" data-i18n="ch_tg_save_tok" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Token</button>'
    "</div></form>"
    '<form id="ch-tg-cfg-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="ch_tg_allow_head">Fail-Closed Allowed Chat IDs &amp; Long-Poll</span>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<button id="ch-cfg-save-btn" type="submit" data-i18n="ch_tg_save_ids" class="wb-btn wb-btn-sm">Save Allowlist</button>'
    '<button id="ch-tg-poll-btn" type="button" data-i18n="ch_tg_poll" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Poll Telegram Now</button>'
    "</div></div>"
    '<p class="mem-card-copy" data-i18n="ch_tg_allow_copy">Polling refuses to run until at least one personal Telegram Chat ID is allowlisted. Messages from unknown chats are silently dropped.</p>'
    '<input id="ch-tg-ids" type="text" maxlength="400" aria-label="Allowed Telegram Chat IDs" data-i18n-aria-label="ch_tg_allow_head" data-i18n-placeholder="ch_tg_ids_ph" placeholder="Comma-separated numeric Chat IDs (e.g. 123456789)" class="fg-inp font-mono"/>'
    "</form>"
    '<form id="ch-tg-reply-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="ch_tg_rep_head">Send Outbound Reply (REALM Tier 3 Gated)</span>'
    '<button id="ch-tg-rep-btn" type="submit" data-i18n="ch_tg_rep_btn" class="wb-btn wb-btn-sm">Send Reply (Tier 3)</button></div>'
    '<div class="fg-grid-2" style="gap:1.25rem;align-items:center">'
    '<input id="ch-tg-rep-chat" type="text" maxlength="64" aria-label="Target Telegram Chat ID" data-i18n-aria-label="ch_tg_rep_chat_ph" data-i18n-placeholder="ch_tg_rep_chat_ph" placeholder="Allowlisted Chat ID" class="fg-inp font-mono"/>'
    '<input id="ch-tg-rep-text" type="text" maxlength="1000" aria-label="Reply text to send" data-i18n-aria-label="ch_tg_rep_text_ph" data-i18n-placeholder="ch_tg_rep_text_ph" placeholder="Short reply message…" class="fg-inp"/>'
    "</div>"
    '<div id="ch-tg-approval" hidden class="pr-approval-bar">'
    '<span id="ch-tg-appr-copy" class="text-xs font-medium text-[#EEF2F8]"></span>'
    '<div class="flex items-center gap-2 shrink-0">'
    '<button id="ch-tg-appr-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="ch-tg-appr-ok" type="button" data-i18n="pr_app_confirm" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Approve Once as Player</button>'
    "</div></div></form>"
    "</section>"
    "</div>"
    '<footer class="mem-foot">'
    '<span id="ch-status" role="status" aria-live="polite" data-i18n="ch_foot_note" class="mod-foot-note">100% offline parser · Owner-only 0600 secrets · Reach safety &amp; Local-Only Lock enforced.</span>'
    '<button id="ch-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
