"""Native <dialog> markup for AI Engineering & Forge (Skills SKILL.md, MCP Client Hub, A2A & Packs)."""

from features.ui.forge_creator_template import (
    FORGE_A2A_MAP_HTML,
    FORGE_A2A_PEERS_HTML,
    FORGE_MCP_SCHEMA_HTML,
    FORGE_PACKS_PANEL_HTML,
    FORGE_SKILL_WIZARD_HTML,
)

FORGE_MODAL_HTML: str = (
    '<dialog id="forge-modal" closedby="any" aria-labelledby="forge-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="forge-modal-title" data-i18n="fg_title" class="text-lg font-semibold text-[#EEF2F8]">AI Engineering &amp; Forge</h2>'
    '<span class="mod-pill">SKILL.md · MCP · A2A</span>'
    "</div>"
    '<button id="close-forge-modal" type="button" autofocus aria-label="Close AI Forge" data-i18n-aria-label="fg_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="forge-tablist" role="tablist" aria-label="AI Forge sections" class="mem-tabs">'
    '<button id="fg-tab-skills" type="button" role="tab" data-fg-tab="skills" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="fg_t_skills">Skills (SKILL.md)</span><span id="fg-skills-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="fg-tab-mcp" type="button" role="tab" data-fg-tab="mcp" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="fg_t_mcp">MCP Client Hub</span><span id="fg-mcp-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="fg-tab-a2a" type="button" role="tab" data-fg-tab="a2a" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="fg_t_a2a">A2A &amp; Delegation</span><span id="fg-a2a-cnt" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="fg-tab-packs" type="button" role="tab" data-fg-tab="packs" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="fg_t_packs">Blueprint Packs</span></button>'
    "</div>"
    '<div class="mem-body">'
    # --- TAB 1: SKILLS ---
    '<section id="fg-panel-skills" role="tabpanel" aria-labelledby="fg-tab-skills" class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="fg_sk_sub" class="text-xs text-[#A0B0C8]">Declarative SKILL.md workflows with progressive disclosure — full instructions load only when triggered.</span>'
    '<div id="fg-sk-templates" class="flex items-center gap-1.5 flex-wrap"></div>'
    "</div>"
    + FORGE_SKILL_WIZARD_HTML
    + '<div class="fg-split">'
    '<div class="flex flex-col gap-2.5">'
    '<div id="fg-skills-list" class="flex flex-col gap-2"></div>'
    '<div class="mem-card">'
    '<div class="mem-card-title" data-i18n="fg_sk_test_head">Dry-Run Progressive Disclosure</div>'
    '<form id="fg-sk-test-form" class="flex flex-col gap-2">'
    '<input id="fg-sk-test-q" type="text" aria-label="Test prompt for skill matching" data-i18n-placeholder="fg_sk_test_ph" placeholder="Type a sample prompt or /skill:slug…" class="fg-inp"/>'
    '<div class="flex items-center gap-2">'
    '<select id="fg-sk-test-cls" aria-label="Filter test by REALM class" class="mod-agent-sel flex-1"><option value="">Any REALM Class</option><option value="warrior">Warrior</option><option value="mage">Mage</option><option value="cleric">Cleric</option><option value="hunter">Hunter</option><option value="bard">Bard</option></select>'
    '<button type="submit" data-i18n="fg_sk_test_btn" class="wb-btn wb-btn-sm">Test Match</button>'
    "</div></form>"
    '<pre id="fg-sk-test-out" class="mem-daily-pre" style="max-height:11rem"></pre>'
    "</div></div>"
    '<form id="fg-sk-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_sk_ed_head">Skill Author (SKILL.md)</span>'
    '<div class="flex items-center gap-2"><button id="fg-sk-new-btn" type="button" data-i18n="fg_sk_new" class="wb-btn wb-btn-sm">+ New</button>'
    '<button type="submit" data-i18n="fg_sk_save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Skill</button></div></div>'
    '<div class="fg-grid-2">'
    '<input id="fg-sk-name" type="text" maxlength="80" aria-label="Skill name" data-i18n-placeholder="fg_sk_name_ph" placeholder="Skill name (e.g. Architecture Review)" class="fg-inp"/>'
    '<input id="fg-sk-slug" type="text" maxlength="48" aria-label="Skill slug" data-i18n-placeholder="fg_sk_slug_ph" placeholder="slug (auto from name)" class="fg-inp font-mono"/>'
    "</div>"
    '<input id="fg-sk-desc" type="text" maxlength="240" aria-label="Skill description" data-i18n-placeholder="fg_sk_desc_ph" placeholder="1-line summary shown in compact index…" class="fg-inp"/>'
    '<div class="fg-grid-2">'
    '<input id="fg-sk-triggers" type="text" aria-label="Skill trigger phrases" data-i18n-placeholder="fg_sk_trig_ph" placeholder="Triggers (comma-separated, e.g. adr, review)" class="fg-inp"/>'
    '<input id="fg-sk-classes" type="text" aria-label="REALM classes for skill" data-i18n-placeholder="fg_sk_cls_ph" placeholder="REALM classes (e.g. mage, warrior)" class="fg-inp"/>'
    "</div>"
    '<textarea id="fg-sk-body" aria-label="Skill Markdown instructions" class="mem-ta" style="min-height:11.5rem" spellcheck="false" placeholder="# Skill Protocol&#10;1. Step-by-step declarative instructions..."></textarea>'
    "</form></div></section>"
    # --- TAB 2: MCP CLIENT HUB ---
    '<section id="fg-panel-mcp" role="tabpanel" aria-labelledby="fg-tab-mcp" hidden class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="fg_mcp_sub" class="text-xs text-[#A0B0C8]">Connect local stdio or guarded HTTP MCP servers with per-tool Allow / Ask / Block security policies.</span>'
    '<div class="flex items-center gap-2 flex-wrap">'
    '<button id="fg-mcp-preset-btn" type="button" data-i18n="fg_mcp_preset" class="wb-btn wb-btn-sm">+ Add REALM Vault MCP</button>'
    '<button id="fg-mcp-json-toggle" type="button" data-i18n="fg_mcp_import_btn" class="wb-btn wb-btn-sm">Import mcpServers JSON</button>'
    "</div></div>"
    '<div class="flex flex-col gap-1.5"><span data-i18n="fg_mcp_creator_head" class="mod-sec-title">Creator &amp; Local App MCP Presets (OpenCut · Concat · Remotion · ComfyUI)</span>'
    '<div id="fg-mcp-creator-presets" class="flex flex-wrap gap-2"></div></div>'
    '<form id="fg-mcp-import-form" hidden class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_mcp_import_btn">Import mcpServers JSON</span>'
    '<button type="submit" data-i18n="fg_mcp_import_go" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs">Import</button></div>'
    '<textarea id="fg-mcp-import-ta" aria-label="mcpServers JSON input" class="mem-ta" style="min-height:7rem" spellcheck="false" placeholder=\'{"mcpServers": {"my-tool": {"command": "npx", "args": ["-y", "..."]}}}\'></textarea>'
    "</form>"
    '<form id="fg-mcp-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_mcp_add_head">Add / Update MCP Server</span>'
    '<button type="submit" data-i18n="fg_mcp_save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save Server</button></div>'
    '<div class="fg-grid-2">'
    '<input id="fg-mcp-name" type="text" maxlength="80" aria-label="MCP server name" data-i18n-placeholder="fg_mcp_name_ph" placeholder="Server name (e.g. Local Files)" class="fg-inp"/>'
    '<div class="flex items-center gap-2">'
    '<select id="fg-mcp-transport" aria-label="MCP transport type" class="mod-agent-sel flex-1"><option value="stdio">stdio (Local Process)</option><option value="http">Streamable HTTP</option></select>'
    '<select id="fg-mcp-policy" aria-label="Default MCP tool policy" class="mod-agent-sel"><option value="ask" selected>Ask First</option><option value="allow">Allow Read</option><option value="block">Block</option></select>'
    "</div></div>"
    '<div class="fg-grid-2">'
    '<input id="fg-mcp-target" type="text" maxlength="400" aria-label="MCP command or HTTP URL" data-i18n-placeholder="fg_mcp_tgt_ph" placeholder="Command (e.g. python3) or http://127.0.0.1:..." class="fg-inp font-mono"/>'
    '<input id="fg-mcp-args" type="text" maxlength="400" aria-label="MCP command arguments" data-i18n-placeholder="fg_mcp_args_ph" placeholder="Args (space-separated, e.g. -m core.mcp_bridge)" class="fg-inp font-mono"/>'
    "</div></form>"
    '<div id="fg-mcp-approval" hidden class="fg-approval">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_mcp_appr_head">Tool Execution Requires Explicit Approval</span></div>'
    '<p id="fg-mcp-appr-copy" class="mem-card-copy text-[#EEF2F8]"></p>'
    '<div class="flex items-center justify-end gap-2">'
    '<button id="fg-mcp-appr-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="fg-mcp-appr-ok" type="button" data-i18n="fg_mcp_appr_go" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs">Approve &amp; Run</button>'
    "</div></div>"
    '<div id="fg-mcp-list" class="flex flex-col gap-2.5"></div>'
    + FORGE_MCP_SCHEMA_HTML
    + '<pre id="fg-mcp-result" hidden class="mem-daily-pre" style="max-height:11rem"></pre>'
    "</section>"
    # --- TAB 3: A2A & PARTY DELEGATION ---
    '<section id="fg-panel-a2a" role="tabpanel" aria-labelledby="fg-tab-a2a" hidden class="mem-panel">'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<span data-i18n="fg_a2a_sub" class="text-xs text-[#A0B0C8]">Standard A2A Agent Cards (/.well-known/agent.json) and guarded internal party delegation.</span>'
    '<button id="fg-a2a-copy-wk" type="button" data-i18n="fg_a2a_copy_wk" class="wb-btn wb-btn-sm">Copy /.well-known/agent.json</button>'
    "</div>"
    '<form id="fg-a2a-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="fg_a2a_del_head">Delegate Task Across Your Party</span>'
    '<div class="flex items-center gap-2">'
    '<select id="fg-a2a-mode" aria-label="Delegation run mode" class="mod-agent-sel"><option value="dry_run" selected>Dry-Run Preview</option><option value="auto">Live Agent Run</option></select>'
    '<button type="submit" data-i18n="fg_a2a_run" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Delegate</button>'
    "</div></div>"
    '<div class="flex items-center gap-2 flex-wrap">'
    '<select id="fg-a2a-from" aria-label="Sender agent" class="mod-agent-sel flex-1 min-w-[9rem]"></select>'
    '<span class="text-xs text-[#738196]" aria-hidden="true">→</span>'
    '<select id="fg-a2a-to" aria-label="Receiver specialist agent" class="mod-agent-sel flex-1 min-w-[9rem]"></select>'
    '<label class="mem-switch-row shrink-0"><span data-i18n="fg_a2a_allow_lbl">Allow Pair</span><input id="fg-a2a-rule-chk" type="checkbox" switch role="switch" checked/></label>'
    "</div>"
    '<input id="fg-a2a-task" type="text" maxlength="2000" aria-label="Delegated task brief" data-i18n-placeholder="fg_a2a_task_ph" placeholder="Describe the task to hand off (e.g. Audit architecture risks for Phase 4)…" class="fg-inp"/>'
    "</form>"
    + FORGE_A2A_MAP_HTML
    + '<div class="fg-split">'
    '<div class="flex flex-col gap-2"><span class="mod-sec-title" data-i18n="fg_a2a_cards_head">A2A Agent Cards</span><div id="fg-a2a-cards" class="flex flex-col gap-2"></div></div>'
    '<div class="flex flex-col gap-2"><span class="mod-sec-title" data-i18n="fg_a2a_traces_head">Recent Handoff Traces</span><div id="fg-a2a-traces" class="flex flex-col gap-2"></div></div>'
    "</div>"
    + FORGE_A2A_PEERS_HTML
    + "</section>"
    + FORGE_PACKS_PANEL_HTML
    + "</div>"
    '<footer class="mem-foot">'
    '<span id="fg-status" role="status" aria-live="polite" data-i18n="fg_foot_note" class="mod-foot-note">Strictly local-first protocols — zero silent tool execution, zero unreviewed scripts.</span>'
    '<button id="fg-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
