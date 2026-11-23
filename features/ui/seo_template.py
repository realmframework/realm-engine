"""Native <dialog> markup for SEO, AEO & GEO Studio (Bard + Hunter)."""

from features.ui.seo_panels_template import (
    SEO_AI_PANEL_HTML,
    SEO_BRIEFS_PANEL_HTML,
    SEO_SCHEMA_PANEL_HTML,
)

SEO_MODAL_HTML: str = (
    '<dialog id="seo-modal" closedby="any" aria-labelledby="seo-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="seo-modal-title" data-i18n="seo_title" class="text-lg font-semibold text-[#EEF2F8]">SEO, AEO &amp; GEO Studio</h2>'
    '<span class="mod-pill" data-i18n="seo_role_pill">Bard + Hunter · Search &amp; AI Visibility</span>'
    '<span id="seo-area-pill" class="mod-badge mod-badge-cls">knowledge_base</span>'
    "</div>"
    '<button id="close-seo-modal" type="button" autofocus aria-label="Close SEO Studio" data-i18n-aria-label="seo_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="seo-tablist" role="tablist" aria-label="SEO, AEO and GEO sections" class="mem-tabs">'
    '<button id="seo-tab-audit" type="button" role="tab" data-seo-tab="audit" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="seo_t_audit">SEO / AEO / GEO Auditor</span><span id="seo-cnt-audits" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="seo-tab-briefs" type="button" role="tab" data-seo-tab="briefs" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="seo_t_briefs">Content Briefs</span><span id="seo-cnt-briefs" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="seo-tab-schema" type="button" role="tab" data-seo-tab="schema" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="seo_t_schema">Schema JSON-LD</span></button>'
    '<button id="seo-tab-ai" type="button" role="tab" data-seo-tab="ai" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="seo_t_ai">llms.txt &amp; AI Crawlers</span></button>'
    "</div>"
    '<div class="mem-body">'
    '<section id="seo-panel-audit" role="tabpanel" aria-labelledby="seo-tab-audit" class="mem-panel">'
    '<form id="seo-audit-form" class="mem-card">'
    '<div class="mem-card-top">'
    '<div class="flex items-center gap-2.5 flex-wrap">'
    '<span class="mem-card-title" data-i18n="seo_aud_head">Audit Draft or Live Page</span>'
    '<label class="mem-switch-row"><span data-i18n="seo_live_lbl">Fetch Live URL</span><input id="seo-live-chk" type="checkbox" switch role="switch"/></label>'
    '<span id="seo-live-hint" hidden class="req-sev is-medium" data-i18n="seo_lock_hint">Local-Only Lock ON — Offline Draft Audit Ready</span>'
    "</div>"
    '<div class="flex items-center gap-1.5">'
    '<button id="seo-sample-btn" type="button" data-i18n="seo_sample_btn" class="wb-btn wb-btn-sm">Load Sample</button>'
    '<button id="seo-run-btn" type="submit" data-i18n="seo_run_btn" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Run Audit</button>'
    "</div></div>"
    '<div class="fg-grid-2">'
    '<input id="seo-a-url" type="url" maxlength="500" aria-label="Page URL optional in offline mode" data-i18n-placeholder="seo_a_url_ph" placeholder="Page URL (https://… optional for drafts, required for Live Fetch)" class="fg-inp"/>'
    '<input id="seo-a-kw" type="text" maxlength="120" aria-label="Target focus keyword" data-i18n-placeholder="seo_a_kw_ph" placeholder="Target keyword (e.g. local-first ai knowledge engine)" class="fg-inp"/>'
    "</div>"
    '<textarea id="seo-a-input" rows="4" maxlength="150000" aria-label="Paste HTML or Markdown content to audit" data-i18n-placeholder="seo_a_inp_ph" placeholder="Paste Markdown or HTML here for instant 100% offline SEO, AEO &amp; GEO scoring (or switch Fetch Live URL on above)…" class="fg-inp"></textarea>'
    "</form>"
    '<div class="seo-score-grid">'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="seo_sc_over">Overall Visibility</span><span id="seo-val-over" class="req-score is-good">—</span></div><div class="hl-bar"><div id="seo-bar-over" class="hl-bar-fill" style="width:0%"></div></div></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title">SEO <span class="text-2xs text-[#738196]" data-i18n="seo_sub_seo">Search</span></span><span id="seo-val-seo" class="req-score is-good">—</span></div><div class="hl-bar"><div id="seo-bar-seo" class="hl-bar-fill" style="width:0%"></div></div></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title">AEO <span class="text-2xs text-[#738196]" data-i18n="seo_sub_aeo">Answer Engines</span></span><span id="seo-val-aeo" class="req-score is-good">—</span></div><div class="hl-bar"><div id="seo-bar-aeo" class="hl-bar-fill seo-bar-aeo" style="width:0%"></div></div></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title">GEO <span class="text-2xs text-[#738196]" data-i18n="seo_sub_geo">Generative AI</span></span><span id="seo-val-geo" class="req-score is-good">—</span></div><div class="hl-bar"><div id="seo-bar-geo" class="hl-bar-fill seo-bar-geo" style="width:0%"></div></div></div>'
    "</div>"
    '<div id="seo-metrics-row" class="seo-chips"></div>'
    '<div id="seo-bots-row" hidden class="seo-chips"></div>'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span id="seo-fnd-head" class="mem-card-title" data-i18n="seo_fnd_head">Prioritized SEO, AEO &amp; GEO Findings</span>'
    '<select id="seo-flt-pillar" aria-label="Filter findings by pillar" class="mod-agent-sel" style="width:auto;min-width:9.5rem">'
    '<option value="all" data-i18n="seo_flt_all">All Pillars</option>'
    '<option value="seo">SEO Only</option>'
    '<option value="aeo">AEO Only</option>'
    '<option value="geo">GEO Only</option>'
    "</select></div>"
    '<div id="seo-findings-list" class="flex flex-col gap-2"></div>'
    "</div>"
    '<div id="seo-history-row" class="seo-chips"></div>'
    "</section>"
    + SEO_BRIEFS_PANEL_HTML
    + SEO_SCHEMA_PANEL_HTML
    + SEO_AI_PANEL_HTML
    + '</div><footer class="mem-foot">'
    '<span id="seo-status" role="status" aria-live="polite" data-i18n="seo_foot_note" class="mod-foot-note">Offline HTML/Markdown SEO, AEO &amp; GEO audits with SSRF-guarded live URL inspection, JSON-LD &amp; llms.txt.</span>'
    '<button id="seo-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
