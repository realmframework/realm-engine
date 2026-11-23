"""Native <dialog> markup for Opt-In Social, Media & Reels Studio (Bard + Hunter)."""

SOCIAL_MODAL_HTML: str = (
    '<dialog id="social-modal" closedby="any" aria-labelledby="soc-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="soc-modal-title" data-i18n="soc_title" class="text-lg font-semibold text-[#EEF2F8]">Social, Media &amp; Reels Studio</h2>'
    '<span class="mod-pill" data-i18n="soc_role_pill">Bard + Hunter · Local Creator Studio</span>'
    '<span id="soc-ffmpeg-pill" class="ch-badge">ffmpeg</span>'
    "</div>"
    '<button id="close-social-modal" type="button" autofocus aria-label="Close Social Studio" data-i18n-aria-label="soc_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="social-tablist" role="tablist" focusgroup="tablist nomemory" aria-label="Social Studio sections" data-i18n-aria-label="soc_tabs_aria" class="mem-tabs">'
    '<button id="soc-tab-atomize" type="button" role="tab" data-soc-tab="atomize" aria-selected="true" focusgroupstart tabindex="0" class="mem-tab"><span data-i18n="soc_t_atomize">Atomize &amp; Drafts</span><span id="soc-drafts-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="soc-tab-calendar" type="button" role="tab" data-soc-tab="calendar" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="soc_t_calendar">Content Calendar</span></button>'
    '<button id="soc-tab-media" type="button" role="tab" data-soc-tab="media" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="soc_t_media">Carousels &amp; Reels</span></button>'
    '<button id="soc-tab-voice" type="button" role="tab" data-soc-tab="voice" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="soc_t_voice">Brand Voice</span></button>'
    "</div>"
    '<div class="mem-body">'
    # --- TAB 1: ATOMIZE & DRAFTS ---
    '<section id="soc-panel-atomize" role="tabpanel" aria-labelledby="soc-tab-atomize" class="mem-panel">'
    '<form id="soc-atomize-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="soc_atom_head">Content Atomizer &amp; Hunter Hook Linter</span>'
    '<button id="soc-atomize-btn" type="submit" data-i18n="soc_atom_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Atomize Content</button></div>'
    '<p class="mem-card-copy" data-i18n="soc_atom_copy">Turn one rough idea, meeting note, or Codex document into LinkedIn posts, X threads, Reels beat sheets, and Newsletter intros — scored locally by Hunter for hook clarity and zero AI clichés.</p>'
    '<div class="fg-grid-2">'
    '<select id="soc-doc-sel" aria-label="Source Codex document" data-i18n-aria-label="soc_doc_aria" class="fg-inp"><option value="" data-i18n="soc_doc_none">Optional: Atomize a Codex document…</option></select>'
    '<input id="soc-goal-inp" type="text" maxlength="200" aria-label="Post goal or CTA hint" data-i18n-aria-label="soc_goal_aria" data-i18n-placeholder="soc_goal_ph" placeholder="Goal / CTA hint (e.g. invite builders to test)…" class="fg-inp"/>'
    "</div>"
    '<textarea id="soc-src-ta" rows="3" maxlength="8000" aria-label="Idea or draft text to atomize" data-i18n-aria-label="soc_src_aria" data-i18n-placeholder="soc_src_ph" placeholder="Paste a rough idea, lesson learned, or release note (or choose a Codex document above)…" class="mem-ta pc-ta"></textarea>'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<div id="soc-plat-chips" class="pc-chip-row" role="group" aria-label="Target platforms" data-i18n-aria-label="soc_plats_aria">'
    '<button type="button" data-soc-plat="linkedin" aria-pressed="true" class="pc-chip is-on" data-i18n="soc_p_li">LinkedIn</button>'
    '<button type="button" data-soc-plat="x_thread" aria-pressed="true" class="pc-chip is-on" data-i18n="soc_p_x">X / Threads</button>'
    '<button type="button" data-soc-plat="instagram_reel" aria-pressed="true" class="pc-chip is-on" data-i18n="soc_p_reel">IG Reel / Short</button>'
    '<button type="button" data-soc-plat="newsletter" aria-pressed="false" class="pc-chip" data-i18n="soc_p_news">Newsletter</button>'
    "</div></div></form>"
    '<div class="flex items-center justify-between gap-2">'
    '<span class="mod-sec-title" data-i18n="soc_drafts_head">Drafts &amp; Hunter Hook Score</span>'
    '<button id="soc-refresh-btn" type="button" data-i18n="ch_refresh" class="wb-btn wb-btn-sm">Refresh</button>'
    "</div>"
    '<div id="soc-drafts-list" class="flex flex-col gap-2"></div>'
    "</section>"
    # --- TAB 2: CONTENT CALENDAR ---
    '<section id="soc-panel-calendar" role="tabpanel" aria-labelledby="soc-tab-calendar" hidden class="mem-panel">'
    '<form id="soc-new-post-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="soc_cal_new_head">Schedule or Draft a Post</span>'
    '<button id="soc-np-save-btn" type="submit" data-i18n="soc_np_add" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Add Post</button></div>'
    '<div class="rt-grid-3">'
    '<select id="soc-np-plat" aria-label="Platform" class="fg-inp">'
    '<option value="linkedin" data-i18n="soc_p_li">LinkedIn</option><option value="x_thread" data-i18n="soc_p_x">X / Threads</option>'
    '<option value="instagram_reel" data-i18n="soc_p_reel">IG Reel / Short</option><option value="newsletter" data-i18n="soc_p_news">Newsletter</option>'
    "</select>"
    '<input id="soc-np-title" type="text" maxlength="160" aria-label="Post title" data-i18n-placeholder="soc_np_title_ph" placeholder="Post title or hook…" class="fg-inp"/>'
    '<input id="soc-np-date" type="date" aria-label="Scheduled date" class="fg-inp font-mono"/>'
    "</div>"
    '<textarea id="soc-np-content" rows="2" maxlength="12000" aria-label="Post body" data-i18n-placeholder="soc_np_body_ph" placeholder="Write post copy or script beats…" class="mem-ta pc-ta"></textarea>'
    "</form>"
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span class="mod-sec-title" data-i18n="soc_cal_head">Editorial Queue</span>'
    '<div id="soc-cal-filters" class="pc-chip-row">'
    '<button type="button" data-soc-filter="all" class="pc-chip is-on" data-i18n="soc_st_all">All</button>'
    '<button type="button" data-soc-filter="idea" class="pc-chip" data-i18n="soc_st_idea">Idea</button>'
    '<button type="button" data-soc-filter="draft" class="pc-chip" data-i18n="soc_st_draft">Draft</button>'
    '<button type="button" data-soc-filter="scheduled" class="pc-chip" data-i18n="soc_st_sched">Scheduled</button>'
    '<button type="button" data-soc-filter="posted" class="pc-chip" data-i18n="soc_st_pub">Published</button>'
    "</div></div>"
    '<div id="soc-cal-list" class="flex flex-col gap-2"></div>'
    "</section>"
    # --- TAB 3: CAROUSELS & REELS ---
    '<section id="soc-panel-media" role="tabpanel" aria-labelledby="soc-tab-media" hidden class="mem-panel">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="soc_med_pick">Select Draft for Local Media Export</span>'
    '<button id="soc-exp-zip-btn" type="button" data-i18n="soc_exp_zip" class="wb-btn wb-btn-sm">Download Asset Pack (.zip)</button></div>'
    '<select id="soc-media-post" aria-label="Select post to export" data-i18n-aria-label="soc_med_pick" class="fg-inp"></select>'
    '<div id="soc-slide-preview" class="soc-slide-grid"></div>'
    '<div class="flex items-center gap-2 flex-wrap pt-1">'
    '<button id="soc-exp-pdf-btn" type="button" data-i18n="soc_exp_pdf" class="px-3 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Export 4:5 Carousel PDF</button>'
    '<select id="soc-gfx-preset" aria-label="Graphic size preset" class="fg-inp" style="width:auto">'
    '<option value="square_1x1" data-i18n="soc_gfx_sq">PNG Square 1:1</option>'
    '<option value="quote_4x5" data-i18n="soc_gfx_pt">PNG Portrait 4:5</option>'
    '<option value="thumb_16x9" data-i18n="soc_gfx_th">PNG Thumbnail 16:9</option>'
    "</select>"
    '<label class="mem-switch-row"><span data-i18n="soc_gfx_dark">Dark card</span><input id="soc-gfx-dark" type="checkbox" switch role="switch" checked/></label>'
    '<button id="soc-exp-png-btn" type="button" data-i18n="soc_exp_png" class="wb-btn wb-btn-sm">Export Graphic PNG</button>'
    '<button id="soc-exp-srt-btn" type="button" data-i18n="soc_exp_srt" class="wb-btn wb-btn-sm">Export .srt Captions</button>'
    '<button id="soc-exp-reel-btn" type="button" data-i18n="soc_exp_reel" class="wb-btn wb-btn-sm">Render 9:16 Reel (.mp4)</button>'
    "</div>"
    '<div id="soc-reel-approval" hidden class="pr-approval-bar">'
    '<span id="soc-reel-appr-copy" class="text-xs font-medium text-[#EEF2F8]"></span>'
    '<div class="flex items-center gap-2 shrink-0">'
    '<button id="soc-reel-appr-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="soc-reel-appr-ok" type="button" data-i18n="pr_app_confirm" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Approve Once as Player</button>'
    "</div></div></div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="soc_pro_head">Pro Video &amp; Design Editors (Local MCP)</span>'
    '<button id="soc-open-forge-mcp" type="button" data-i18n="soc_pro_btn" class="wb-btn wb-btn-sm">Open Creator MCP Presets</button></div>'
    '<p class="mem-card-copy" data-i18n="soc_pro_copy">Need multi-track timeline edits, talking-head cuts, or React motion reels? Connect OpenCut, Concat, Remotion, or ComfyUI via 1-click local MCP presets inside AI Forge — zero cloud subscriptions.</p>'
    "</div>"
    '<div class="flex items-center justify-between gap-2"><span class="mod-sec-title" data-i18n="soc_jobs_head">Recent Local Exports</span></div>'
    '<div id="soc-jobs-list" class="flex flex-col gap-1.5"></div>'
    "</section>"
    # --- TAB 4: BRAND VOICE ---
    '<section id="soc-panel-voice" role="tabpanel" aria-labelledby="soc-tab-voice" hidden class="mem-panel">'
    '<form id="soc-voice-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="soc_bv_head">Brand Voice &amp; Guardrails</span>'
    '<button id="soc-bv-save-btn" type="submit" data-i18n="save" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save</button></div>'
    '<p class="mem-card-copy" data-i18n="soc_bv_copy">Guides Bard during atomization and Hunter during cliché linting. Automatically pairs with your Person Card Work facet when permitted.</p>'
    '<div class="fg-grid-2">'
    '<label class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="soc_bv_name">Brand / Creator Name</span><input id="soc-bv-name" type="text" maxlength="100" class="fg-inp"/></label>'
    '<label class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="soc_bv_aud">Target Audience</span><input id="soc-bv-aud" type="text" maxlength="200" class="fg-inp"/></label>'
    "</div>"
    '<label class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="soc_bv_tone">Tone &amp; Style</span><input id="soc-bv-tone" type="text" maxlength="200" class="fg-inp"/></label>'
    '<div class="fg-grid-2">'
    '<label class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="soc_bv_pillars">Content Pillars (comma-separated)</span><input id="soc-bv-pillars" type="text" maxlength="400" class="fg-inp"/></label>'
    '<label class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="soc_bv_cliches">Forbidden Clichés (comma-separated)</span><input id="soc-bv-cliches" type="text" maxlength="400" class="fg-inp"/></label>'
    "</div>"
    '<label class="flex flex-col gap-1"><span class="text-xs text-[#A0B0C8]" data-i18n="soc_bv_cta">Default Call to Action</span><input id="soc-bv-cta" type="text" maxlength="200" class="fg-inp"/></label>'
    "</form></section>"
    "</div>"
    '<footer class="mem-foot">'
    '<span id="soc-status" role="status" aria-live="polite" data-i18n="soc_foot_note" class="mod-foot-note">100% local creator studio · Zero SaaS lock-in · Exports stay in your workspace.</span>'
    '<button id="soc-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
