"""Phase 5 Creator Studio markup fragments: Skill Wizard, MCP Schema Drawer, Party Map & Blueprint Packs."""

FORGE_SKILL_WIZARD_HTML: str = (
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_wiz_head">Skill Wizard &amp; Converter</span>'
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<select id="fg-wiz-src" aria-label="Skill converter source" class="mod-agent-sel">'
    '<option value="brief" data-i18n="fg_wiz_brief">From Brief</option>'
    '<option value="chat" data-i18n="fg_wiz_chat">From Active Chat</option>'
    '<option value="workflow" data-i18n="fg_wiz_wf">From Workflow</option>'
    "</select>"
    '<button id="fg-wiz-go" type="button" data-i18n="fg_wiz_go" class="wb-btn wb-btn-sm">✦ Generate Draft</button>'
    "</div></div>"
    '<div id="fg-wiz-wf-row" hidden class="flex items-center gap-2">'
    '<select id="fg-wiz-wf" aria-label="Select workflow to convert" class="mod-agent-sel flex-1"></select>'
    "</div>"
    '<input id="fg-wiz-input" type="text" maxlength="2000" aria-label="Skill wizard goal or summary" data-i18n-placeholder="fg_wiz_ph" placeholder="Describe the workflow you want to turn into a reusable SKILL.md…" class="fg-inp"/>'
    "</div>"
)

FORGE_MCP_SCHEMA_HTML: str = (
    '<div id="fg-mcp-schema-box" hidden class="mem-card">'
    '<div class="mem-card-top"><div class="flex items-center gap-2 flex-wrap">'
    '<span class="mod-badge mod-badge-cls" data-i18n="fg_mcp_schema_lbl">Schema &amp; Args</span>'
    '<span id="fg-mcp-schema-title" class="mem-card-title font-mono"></span>'
    "</div>"
    '<button id="fg-mcp-schema-close" type="button" aria-label="Hide tool schema" class="text-xs text-[#738196] hover:text-[#EEF2F8] px-1.5 py-0.5">✕</button>'
    "</div>"
    '<div class="fg-grid-2">'
    '<pre id="fg-mcp-schema-pre" class="mem-daily-pre" style="max-height:9.5rem"></pre>'
    '<div class="flex flex-col gap-1.5">'
    '<textarea id="fg-mcp-args-json" aria-label="MCP tool JSON arguments" class="mem-ta" style="min-height:7.2rem" spellcheck="false" placeholder="{}"></textarea>'
    '<div class="flex justify-end"><button id="fg-mcp-run-args-btn" type="button" data-i18n="fg_mcp_run_args" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Run With Args</button></div>'
    "</div></div></div>"
)

FORGE_A2A_MAP_HTML: str = (
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_a2a_map_head">Visual Party Delegation Map</span>'
    '<span data-i18n="fg_a2a_map_hint" class="text-2xs text-[#738196]">Click any two agents to select From → To · Solid = handoffs · Dashed red = blocked</span>'
    "</div>"
    '<svg id="fg-a2a-map" class="fg-party-map" viewBox="0 0 760 226" role="img" aria-label="Interactive A2A agent party delegation map"></svg>'
    "</div>"
)

FORGE_PACKS_PANEL_HTML: str = (
    '<section id="fg-panel-packs" role="tabpanel" aria-labelledby="fg-tab-packs" hidden class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="fg_pk_sub" class="text-xs text-[#A0B0C8]">Export or import shareable declarative .realm-pack.zip bundles — zero executable scripts, zero secrets or private memory.</span>'
    '<span class="mod-pill" data-i18n="fg_pk_safe_pill">Declarative Only · Zero Code Exec</span>'
    "</div>"
    '<div class="fg-split">'
    '<form id="fg-pk-export-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_pk_exp_head">Export Blueprint Pack</span>'
    '<button type="submit" data-i18n="fg_pk_exp_btn" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Download .realm-pack.zip</button></div>'
    '<div class="fg-grid-2">'
    '<input id="fg-pk-name" type="text" maxlength="80" aria-label="Blueprint pack name" data-i18n-placeholder="fg_pk_name_ph" placeholder="Pack name (e.g. Solopreneur Ops)" class="fg-inp"/>'
    '<input id="fg-pk-author" type="text" maxlength="80" aria-label="Blueprint pack author" data-i18n-placeholder="fg_pk_author_ph" placeholder="Author (optional)" class="fg-inp"/>'
    "</div>"
    '<input id="fg-pk-desc" type="text" maxlength="300" aria-label="Blueprint pack description" data-i18n-placeholder="fg_pk_desc_ph" placeholder="What this Company-of-One pack sets up…" class="fg-inp"/>'
    '<div class="fg-grid-2">'
    '<div><span class="mod-sec-title" data-i18n="fg_pk_sec_mods">Modules</span><div id="fg-pk-mods" class="fg-chk-list"></div></div>'
    '<div><span class="mod-sec-title" data-i18n="fg_pk_sec_skills">Skills</span><div id="fg-pk-skills" class="fg-chk-list"></div></div>'
    "</div>"
    '<div class="fg-grid-2">'
    '<div><span class="mod-sec-title" data-i18n="fg_pk_sec_agents">Agents</span><div id="fg-pk-agents" class="fg-chk-list"></div></div>'
    '<div><span class="mod-sec-title" data-i18n="fg_pk_sec_wfs">Workflows</span><div id="fg-pk-wfs" class="fg-chk-list"></div></div>'
    "</div></form>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_pk_imp_head">Inspect &amp; Import Pack</span></div>'
    '<p data-i18n="fg_pk_imp_sub" class="mem-card-copy">Select a .realm-pack.zip file to inspect every agent, skill, workflow, and module before applying it.</p>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<input id="fg-pk-file" type="file" accept=".zip,.realm-pack.zip" aria-label="Select blueprint pack zip file" class="fg-inp flex-1 min-w-[12rem]"/>'
    '<button id="fg-pk-inspect-btn" type="button" data-i18n="fg_pk_inspect_btn" class="wb-btn wb-btn-sm">Inspect Pack</button>'
    "</div>"
    '<div id="fg-pk-preview" hidden class="fg-approval">'
    '<div class="mem-card-top"><span id="fg-pk-prev-title" class="mem-card-title"></span>'
    '<button id="fg-pk-apply-btn" type="button" data-i18n="fg_pk_apply_btn" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Import Pack</button></div>'
    '<pre id="fg-pk-prev-pre" class="mem-daily-pre" style="max-height:14rem"></pre>'
    "</div></div></div></section>"
)
