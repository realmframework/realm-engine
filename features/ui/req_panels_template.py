"""Secondary tab panels for Requirements Engineering Studio: Hunter Linter, Traceability Matrix & Baselines/SRS."""

REQ_LINTER_PANEL_HTML: str = (
    '<section id="rq-panel-linter" role="tabpanel" aria-labelledby="rq-tab-linter" hidden class="mem-panel">'
    '<div class="mem-card">'
    '<div class="mem-card-top">'
    '<div class="req-kpi-row">'
    '<span id="rq-lint-avg" class="req-score is-good">Avg 100/100</span>'
    '<span id="rq-lint-high" class="req-sev is-high">0 High</span>'
    '<span id="rq-lint-total" class="mod-pill">0 Findings</span>'
    "</div>"
    '<select id="rq-lint-sev" aria-label="Filter linter findings by severity" class="mod-agent-sel" style="width:auto;min-width:9rem">'
    '<option value="all" data-i18n="rq_sev_all">All Severities</option>'
    '<option value="high" data-i18n="rq_sev_high">High Only</option>'
    '<option value="medium" data-i18n="rq_sev_med">Medium Only</option>'
    '<option value="low" data-i18n="rq_sev_low">Low Only</option>'
    "</select>"
    "</div>"
    '<p class="text-xs text-[#A0B0C8]" data-i18n="rq_lint_desc">Hunter checks every requirement against IEEE 29148 / IREB rules: vague terms, verifiable imperatives, atomic scope, Gherkin acceptance criteria, rationale, traceability &amp; duplicates.</p>'
    "</div>"
    '<div id="rq-lint-list" class="flex flex-col gap-2"></div>'
    "</section>"
)

REQ_TRACE_PANEL_HTML: str = (
    '<section id="rq-panel-trace" role="tabpanel" aria-labelledby="rq-tab-trace" hidden class="mem-panel">'
    '<div class="hl-kpi-grid">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_cov_ac">Gherkin Acceptance Coverage</span><span id="rq-cov-ac-val" class="text-xs font-mono text-[#4BB8E8]">0%</span></div>'
    '<div class="hl-bar"><div id="rq-cov-ac-bar" class="hl-bar-fill" style="width:0%"></div></div>'
    "</div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_cov_tasks">Work Board Task Traceability</span><span id="rq-cov-tasks-val" class="text-xs font-mono text-[#38D399]">0%</span></div>'
    '<div class="hl-bar"><div id="rq-cov-tasks-bar" class="hl-bar-fill is-posture" style="width:0%"></div></div>'
    "</div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_cov_tests">Test / Verification Coverage</span><span id="rq-cov-tests-val" class="text-xs font-mono text-[#4BB8E8]">0%</span></div>'
    '<div class="hl-bar"><div id="rq-cov-tests-bar" class="hl-bar-fill" style="width:0%"></div></div>'
    "</div></div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_trace_head">Requirements Traceability Matrix (RTM)</span>'
    '<a id="rq-csv-link" href="/api/requirements/traceability.csv" download="traceability-matrix.csv" data-i18n="rq_export_csv" class="wb-btn wb-btn-sm">Export CSV</a></div>'
    '<div tabindex="0" role="region" aria-labelledby="rq-trace-caption" class="req-table-wrap">'
    '<table class="req-table"><caption id="rq-trace-caption" class="visually-hidden" data-i18n="rq_trace_head">Requirements Traceability Matrix (RTM)</caption>'
    '<thead><tr>'
    '<th scope="col">ID</th>'
    '<th scope="col" data-i18n="rq_col_title">Requirement</th>'
    '<th scope="col" data-i18n="rq_col_moscow">MoSCoW</th>'
    '<th scope="col" data-i18n="rq_col_status">Status</th>'
    '<th scope="col" data-i18n="rq_col_score">Quality</th>'
    '<th scope="col" data-i18n="rq_col_ac">Gherkin</th>'
    '<th scope="col" data-i18n="rq_col_tasks">Tasks</th>'
    '<th scope="col" data-i18n="rq_col_test">Test Ref</th>'
    '<th scope="col" data-i18n="rq_col_act">Action</th>'
    '</tr></thead>'
    '<tbody id="rq-trace-tbody"></tbody>'
    "</table></div></div></section>"
)

REQ_EXPORT_PANEL_HTML: str = (
    '<section id="rq-panel-export" role="tabpanel" aria-labelledby="rq-tab-export" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<div class="flex flex-col gap-2.5">'
    '<form id="rq-vision-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_vision_head">Product Vision &amp; Scope</span>'
    '<button type="submit" data-i18n="save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save</button></div>'
    '<textarea id="rq-vision-inp" rows="4" maxlength="2000" aria-label="Product vision and scope" data-i18n-placeholder="rq_vision_ph" placeholder="Describe target users, problem statement, boundaries and release goal…" class="fg-inp"></textarea>'
    "</form>"
    '<form id="rq-bl-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_bl_head">Frozen Baselines &amp; Scope Drift</span>'
    '<button type="submit" data-i18n="rq_bl_freeze" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Freeze Baseline</button></div>'
    '<div class="fg-grid-2">'
    '<input id="rq-bl-label" type="text" maxlength="80" aria-label="Baseline label" data-i18n-placeholder="rq_bl_lbl_ph" placeholder="Baseline tag (e.g. v1.0-MVP)" class="fg-inp"/>'
    '<input id="rq-bl-notes" type="text" maxlength="400" aria-label="Baseline notes" data-i18n-placeholder="rq_bl_notes_ph" placeholder="Sign-off notes or stakeholder approval…" class="fg-inp"/>'
    "</div>"
    '<div id="rq-drift-box" class="req-drift-row"></div>'
    "</form>"
    '<div id="rq-bl-list" class="flex flex-col gap-2"></div>'
    "</div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="rq_srs_head">IEEE 29148 SRS &amp; Gherkin Exports</span>'
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="rq-copy-srs" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button>'
    '<a id="rq-dl-srs" href="/api/requirements/srs.md" download="requirements-srs.md" data-i18n="rq_dl_srs" class="wb-btn wb-btn-sm">srs.md</a>'
    '<a id="rq-dl-feat" href="/api/requirements/acceptance.feature" download="acceptance.feature" data-i18n="rq_dl_feat" class="wb-btn wb-btn-sm">.feature</a>'
    "</div></div>"
    '<pre id="rq-srs-pre" class="mem-daily-pre" style="max-height:26rem"></pre>'
    "</div></div></section>"
)
