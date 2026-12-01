"""Secondary tab panels for Programming Studio: Interactive ADR Studio, Spec-to-Code, Autonomy & Hooks."""

PROG_DECISIONS_PANEL_HTML: str = (
    '<section id="pr-panel-decisions" role="tabpanel" aria-labelledby="pr-tab-decisions" hidden class="mem-panel">'
    '<div class="pr-studio-split">'
    '<div class="flex flex-col gap-3">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title">Architecture Decision Log (DECISIONS/)</span>'
    '<div id="pr-dec-filters" class="pc-chip-row" role="group" aria-label="Filter decisions">'
    '<button type="button" data-pr-dec-f="all" class="pc-chip is-on">All</button>'
    '<button type="button" data-pr-dec-f="active" class="pc-chip">Active</button>'
    '<button type="button" data-pr-dec-f="superseded" class="pc-chip">Superseded</button>'
    "</div></div>"
    '<input id="pr-dec-search" type="search" aria-label="Search architecture decisions" placeholder="Search DECISIONS/ by ID, subject, or rationale…" class="fg-inp"/>'
    "</div>"
    '<div id="pr-dec-list" class="flex flex-col gap-2.5"></div>'
    "</div>"
    '<form id="pr-dec-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_dec_head">Record REALM v2.0 Decision (DECISIONS/)</span>'
    '<button type="submit" data-i18n="pr_dec_save" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Record Decision</button></div>'
    '<p class="mem-card-copy" data-i18n="pr_dec_rule">Decisions are append-only and saved as Markdown in DECISIONS/. Superseding links back cleanly.</p>'
    '<div class="fg-grid-2">'
    '<input id="pr-d-subj" type="text" required maxlength="160" aria-label="Decision subject" data-i18n-placeholder="pr_d_subj_ph" placeholder="Subject (e.g. Use SQLite FTS5 for offline RAG)" class="fg-inp"/>'
    '<input id="pr-d-sup" type="text" maxlength="20" aria-label="Supersedes decision ID optional" data-i18n-placeholder="pr_d_sup_ph" placeholder="Supersedes ID (optional, e.g. DEC-001)" class="fg-inp"/>'
    "</div>"
    '<textarea id="pr-d-what" rows="2" required maxlength="1200" aria-label="What was decided" data-i18n-placeholder="pr_d_what_ph" placeholder="1. What was decided…" class="fg-inp"></textarea>'
    '<textarea id="pr-d-rests" rows="2" required maxlength="1200" aria-label="What the decision rests on" data-i18n-placeholder="pr_d_rests_ph" placeholder="2. What it rests on (evidence, constraints, Mage reading)…" class="fg-inp"></textarea>'
    '<textarea id="pr-d-rev" rows="2" required maxlength="800" aria-label="What would reverse this decision" data-i18n-placeholder="pr_d_rev_ph" placeholder="3. What would reverse it…" class="fg-inp"></textarea>'
    '<input id="pr-d-when" type="text" maxlength="64" aria-label="When to look again" data-i18n-placeholder="pr_d_when_ph" placeholder="4. When to look again (e.g. 2027-Q1 or next Season Review)" class="fg-inp"/>'
    "</form></div></section>"
)

PROG_SPECS_PANEL_HTML: str = (
    '<section id="pr-panel-specs" role="tabpanel" aria-labelledby="pr-tab-specs" hidden class="mem-panel">'
    '<div class="pr-studio-split">'
    '<div class="flex flex-col gap-2.5">'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title">Active Workspace Specs (REQ-*)</span>'
    '<button id="pr-open-req-studio-btn" type="button" class="wb-btn wb-btn-sm">Open Requirements Studio</button></div>'
    '<p class="mem-card-copy">Pick any requirement below to generate an execution checklist, verification test stub, and launch directly in Copilot.</p></div>'
    '<div id="pr-specs-list" class="flex flex-col gap-2"></div>'
    "</div>"
    '<div class="flex flex-col gap-3">'
    '<div class="pr-console">'
    '<div class="pr-console-bar"><span class="mem-card-title" data-i18n="pr_sp_brief">Warrior Execution Checklist</span>'
    '<div class="pr-console-acts"><button id="pr-copy-brief" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button>'
    '<button id="pr-send-spec-copilot" type="button" class="wb-btn wb-btn-sm wb-btn-primary">Send to Copilot →</button></div></div>'
    '<pre id="pr-sp-checklist" class="pr-diff-pre" style="min-height:11rem;max-height:16rem"></pre>'
    "</div>"
    '<div class="pr-console">'
    '<div class="pr-console-bar"><span class="mem-card-title" data-i18n="pr_sp_stub">Verification Test Skeleton</span>'
    '<button id="pr-copy-stub" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button></div>'
    '<pre id="pr-sp-stub" class="pr-diff-pre" style="min-height:9rem;max-height:14rem"></pre>'
    "</div></div></div></section>"
)

PROG_AUTONOMY_PANEL_HTML: str = (
    '<section id="pr-panel-autonomy" role="tabpanel" aria-labelledby="pr-tab-autonomy" hidden class="mem-panel">'
    '<form id="pr-aut-form" class="mem-card">'
    '<div class="mem-card-top">'
    '<div class="flex items-center gap-2 flex-wrap"><span class="mem-card-title" data-i18n="pr_aut_head">REALM v2.0 Platform Autonomy Boundary</span>'
    '<span class="mod-pill" data-i18n="pr_aut_sub">Bounds Actions Only — Never Reads</span></div>'
    '<button type="submit" data-i18n="pr_aut_apply" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Apply REALM Patch</button>'
    "</div>"
    '<div class="fg-grid-2">'
    '<label class="hl-field"><span data-i18n="pr_aut_scope">Target Scope</span><select id="pr-aut-scope" aria-label="Autonomy patch scope" class="mod-agent-sel"><option value="workspace">Workspace Default</option></select></label>'
    '<label class="hl-field"><span data-i18n="pr_aut_note">Patch Note (Optional)</span><input id="pr-aut-note" type="text" maxlength="400" aria-label="Optional patch note" data-i18n-placeholder="pr_aut_note_ph" placeholder="Reason or context for this boundary update…" class="fg-inp"/></label>'
    "</div>"
    '<input id="pr-aut-ceil" type="hidden" value="tier_1_2"/>'
    '<div id="pr-ceil-grid" role="group" aria-label="Choose REALM Autonomy Ceiling" class="pr-ceil-grid"></div>'
    '<div id="pr-ev-wrap" hidden class="flex flex-col gap-1">'
    '<span class="text-xs font-medium text-[#F59E0B]" data-i18n="pr_aut_ev_lbl">Evidence Required to Elevate Boundary (REALM v2.0 Patch Rule)</span>'
    '<input id="pr-aut-ev" type="text" maxlength="800" aria-label="Evidence justifying autonomy elevation" data-i18n-placeholder="pr_aut_ev_ph" placeholder="Document observed reliability evidence earning this higher boundary…" class="fg-inp"/>'
    "</div>"
    "</form>"
    '<div id="pr-tiers-ref" class="hl-kpi-grid"></div>'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_patch_log">Immutable REALM Patch History</span></div>'
    '<div id="pr-patch-list" class="flex flex-col gap-2"></div>'
    "</div></section>"
)

PROG_HOOKS_PANEL_HTML: str = (
    '<section id="pr-panel-hooks" role="tabpanel" aria-labelledby="pr-tab-hooks" hidden class="mem-panel">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hr_hooks_head">Deterministic Agent Lifecycle Hooks</span>'
    '<span class="mod-pill" data-i18n="hr_hooks_sub">PreTool · PostTool · OnStop</span></div>'
    '<p class="mem-card-copy" data-i18n="hr_hooks_desc">Enforce hard safety rules and automatic verification checks outside the LLM on every Agent Mode tool call.</p>'
    '<div id="hr-hooks-list" class="flex flex-col gap-1.5"></div>'
    "</div>"
    '<form id="hr-hook-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="hr_hook_add_h">Add Custom Hook Rule</span>'
    '<button type="submit" data-i18n="hr_hook_add_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Add Hook</button></div>'
    '<div class="rt-grid-3">'
    '<input id="hr-hk-label" type="text" required maxlength="120" aria-label="Hook label" data-i18n-placeholder="hr_hk_lbl_ph" placeholder="Rule label (e.g. Protect migrations)…" class="fg-inp"/>'
    '<select id="hr-hk-event" aria-label="Hook event" class="fg-inp"><option value="pre_tool">PreToolUse</option><option value="post_tool">PostToolUse</option><option value="on_stop">OnStop</option></select>'
    '<select id="hr-hk-action" aria-label="Hook action" class="fg-inp"><option value="deny">Deny tool</option><option value="warn">Warn</option><option value="verify_preset">Run verify preset</option><option value="require_verify">Require verify</option></select>'
    "</div>"
    '<div class="rt-grid-3">'
    '<input id="hr-hk-tool" type="text" value="edit_file|write_file" maxlength="80" aria-label="Tool pattern" placeholder="edit_file|write_file" class="fg-inp font-mono"/>'
    '<input id="hr-hk-path" type="text" maxlength="140" aria-label="Path glob pattern" placeholder="*migrations*|*.lock" class="fg-inp font-mono"/>'
    '<input id="hr-hk-preset" type="text" maxlength="64" aria-label="Preset ID optional" placeholder="ruff / pytest (optional)" class="fg-inp font-mono"/>'
    "</div></form></section>"
)
