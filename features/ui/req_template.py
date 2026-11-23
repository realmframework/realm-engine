"""Native <dialog> markup for Requirements Engineering Studio (Mage + Hunter)."""

from features.ui.req_panels_template import (
    REQ_EXPORT_PANEL_HTML,
    REQ_LINTER_PANEL_HTML,
    REQ_TRACE_PANEL_HTML,
)

REQ_MODAL_HTML: str = (
    '<dialog id="req-modal" closedby="any" aria-labelledby="req-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="req-modal-title" data-i18n="rq_title" class="text-lg font-semibold text-[#EEF2F8]">Requirements Studio</h2>'
    '<span class="mod-pill" data-i18n="rq_role_pill">Mage + Hunter · IEEE 29148</span>'
    '<span id="rq-area-pill" class="mod-badge mod-badge-cls">knowledge_base</span>'
    "</div>"
    '<button id="close-req-modal" type="button" autofocus aria-label="Close Requirements Studio" data-i18n-aria-label="rq_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="req-tablist" role="tablist" aria-label="Requirements Engineering sections" class="mem-tabs">'
    '<button id="rq-tab-catalog" type="button" role="tab" data-rq-tab="catalog" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="rq_t_catalog">Catalog &amp; Author</span><span id="rq-cnt-all" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="rq-tab-linter" type="button" role="tab" data-rq-tab="linter" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="rq_t_linter">Hunter Linter</span><span id="rq-cnt-issues" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="rq-tab-trace" type="button" role="tab" data-rq-tab="trace" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="rq_t_trace">Traceability Matrix</span></button>'
    '<button id="rq-tab-export" type="button" role="tab" data-rq-tab="export" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="rq_t_export">Vision, Baselines &amp; SRS</span></button>'
    "</div>"
    '<div class="mem-body">'
    '<section id="rq-panel-catalog" role="tabpanel" aria-labelledby="rq-tab-catalog" class="mem-panel">'
    '<div class="req-kpi-row">'
    '<span id="rq-kpi-must" class="req-prio is-must">MUST 0</span>'
    '<span id="rq-kpi-should" class="req-prio is-should">SHOULD 0</span>'
    '<span id="rq-kpi-could" class="req-prio is-could">COULD 0</span>'
    '<span id="rq-kpi-wont" class="req-prio is-wont">WON\'T 0</span>'
    '<span id="rq-kpi-score" class="req-score is-good">Avg 100/100</span>'
    "</div>"
    '<div class="req-filter-bar">'
    '<input id="rq-flt-q" type="search" aria-label="Search requirements" data-i18n-placeholder="rq_search_ph" placeholder="Filter by REQ-ID, title or text…" class="fg-inp"/>'
    '<select id="rq-flt-kind" aria-label="Filter by requirement type" class="mod-agent-sel">'
    '<option value="all" data-i18n="rq_kind_all">All Types</option>'
    '<option value="functional" data-i18n="rq_k_func">Functional</option>'
    '<option value="nfr" data-i18n="rq_k_nfr">NFR (Quality)</option>'
    '<option value="constraint" data-i18n="rq_k_const">Constraint</option>'
    '<option value="epic" data-i18n="rq_k_epic">Epic</option>'
    "</select>"
    '<select id="rq-flt-prio" aria-label="Filter by MoSCoW priority" class="mod-agent-sel">'
    '<option value="all" data-i18n="rq_prio_all">All MoSCoW</option>'
    '<option value="must">Must Have</option>'
    '<option value="should">Should Have</option>'
    '<option value="could">Could Have</option>'
    '<option value="wont">Won\'t Have</option>'
    "</select>"
    '<select id="rq-flt-status" aria-label="Filter by lifecycle status" class="mod-agent-sel">'
    '<option value="all" data-i18n="rq_st_all">All Statuses</option>'
    '<option value="draft">Draft</option>'
    '<option value="review">In Review</option>'
    '<option value="approved">Approved</option>'
    '<option value="implemented">Implemented</option>'
    '<option value="verified">Verified</option>'
    '<option value="deprecated">Deprecated</option>'
    "</select>"
    "</div>"
    '<div class="fg-split">'
    '<div id="rq-list" class="flex flex-col gap-2"></div>'
    '<form id="rq-item-form" class="mem-card">'
    '<input id="rq-f-id" type="hidden" value=""/>'
    '<div class="mem-card-top">'
    '<span id="rq-form-heading" class="mem-card-title" data-i18n="rq_new_req">New Requirement</span>'
    '<div class="flex items-center gap-1.5">'
    '<button id="rq-new-btn" type="button" data-i18n="rq_btn_new" class="wb-btn wb-btn-sm">+ New</button>'
    '<button type="submit" data-i18n="rq_btn_save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save REQ</button>'
    "</div></div>"
    '<input id="rq-f-title" type="text" required maxlength="160" aria-label="Requirement title" data-i18n-placeholder="rq_f_title_ph" placeholder="Title (e.g. Offline PDF citation verification)" class="fg-inp"/>'
    '<div class="hl-form-grid">'
    '<label class="hl-field"><span data-i18n="rq_f_kind">Type</span><select id="rq-f-kind" aria-label="Requirement type" class="mod-agent-sel"><option value="functional">Functional</option><option value="nfr">NFR</option><option value="constraint">Constraint</option><option value="epic">Epic</option></select></label>'
    '<label class="hl-field"><span data-i18n="rq_f_prio">MoSCoW</span><select id="rq-f-prio" aria-label="MoSCoW priority" class="mod-agent-sel"><option value="must">Must</option><option value="should" selected>Should</option><option value="could">Could</option><option value="wont">Won\'t</option></select></label>'
    '<label class="hl-field"><span data-i18n="rq_f_status">Status</span><select id="rq-f-status" aria-label="Requirement status" class="mod-agent-sel"><option value="draft">Draft</option><option value="review">Review</option><option value="approved">Approved</option><option value="implemented">Implemented</option><option value="verified">Verified</option><option value="deprecated">Deprecated</option></select></label>'
    "</div>"
    '<textarea id="rq-f-stmt" rows="3" required maxlength="2000" aria-label="Requirement statement" data-i18n-placeholder="rq_f_stmt_ph" placeholder="EARS / IEEE statement: When a user uploads a PDF, the system shall index it within 3 seconds…" class="fg-inp"></textarea>'
    '<input id="rq-f-rat" type="text" maxlength="800" aria-label="Requirement rationale" data-i18n-placeholder="rq_f_rat_ph" placeholder="Rationale (why this matters for the user / business)…" class="fg-inp"/>'
    '<div class="fg-grid-2">'
    '<input id="rq-f-stake" type="text" maxlength="100" aria-label="Stakeholder" data-i18n-placeholder="rq_f_stake_ph" placeholder="Stakeholder (e.g. Solopreneur, QA)" class="fg-inp"/>'
    '<input id="rq-f-parent" type="text" maxlength="20" aria-label="Parent Epic ID" data-i18n-placeholder="rq_f_parent_ph" placeholder="Parent Epic (e.g. REQ-001)" class="fg-inp"/>'
    "</div>"
    '<div class="fg-grid-2">'
    '<input id="rq-f-test" type="text" maxlength="200" aria-label="Verification test reference" data-i18n-placeholder="rq_f_test_ph" placeholder="Test Ref (e.g. pytest::test_pdf_index)" class="fg-inp"/>'
    '<input id="rq-f-docs" type="text" maxlength="400" aria-label="Linked workspace documents" data-i18n-placeholder="rq_f_docs_ph" placeholder="Linked Docs (comma-separated filenames)" class="fg-inp"/>'
    "</div>"
    '<div class="mem-card-top mt-1"><span class="text-xs font-semibold text-[#A0B0C8]" data-i18n="rq_ac_head">Acceptance Criteria (Gherkin)</span>'
    '<button id="rq-add-ac-btn" type="button" data-i18n="rq_ac_add" class="wb-btn wb-btn-sm">+ Add Criterion</button></div>'
    '<div id="rq-ac-rows" class="flex flex-col gap-2"></div>'
    "</form></div></section>"
    + REQ_LINTER_PANEL_HTML
    + REQ_TRACE_PANEL_HTML
    + REQ_EXPORT_PANEL_HTML
    + '</div><footer class="mem-foot">'
    '<span id="rq-status" role="status" aria-live="polite" data-i18n="rq_foot_note" class="mod-foot-note">Workspace-scoped IEEE 29148 requirements catalog with live Hunter ambiguity checks &amp; Work Board push.</span>'
    '<button id="rq-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
