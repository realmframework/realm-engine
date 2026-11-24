"""Secondary tab panels for Programming Studio: REALM DECISIONS/, Spec-to-Code & Autonomy Tiers/Patches."""

PROG_DECISIONS_PANEL_HTML: str = (
    '<section id="pr-panel-decisions" role="tabpanel" aria-labelledby="pr-tab-decisions" hidden class="mem-panel">'
    '<div class="fg-split">'
    '<div id="pr-dec-list" class="flex flex-col gap-2"></div>'
    '<form id="pr-dec-form" class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_dec_head">Record REALM v2.0 Decision (DECISIONS/)</span>'
    '<button type="submit" data-i18n="pr_dec_save" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Record Decision</button></div>'
    '<p class="text-xs text-[#A0B0C8]" data-i18n="pr_dec_rule">Decisions are never deleted. A reversal links back and marks the previous decision Superseded.</p>'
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
    '<div class="fg-split">'
    '<div id="pr-specs-list" class="flex flex-col gap-2"></div>'
    '<div class="flex flex-col gap-2.5">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_sp_brief">Warrior Execution Checklist</span>'
    '<button id="pr-copy-brief" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button></div>'
    '<pre id="pr-sp-checklist" class="pr-diff-pre" style="max-height:13rem"></pre>'
    "</div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_sp_stub">Verification Test Skeleton</span>'
    '<button id="pr-copy-stub" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm">Copy</button></div>'
    '<pre id="pr-sp-stub" class="pr-diff-pre" style="max-height:10rem"></pre>'
    "</div></div></div></section>"
)

PROG_AUTONOMY_PANEL_HTML: str = (
    '<section id="pr-panel-autonomy" role="tabpanel" aria-labelledby="pr-tab-autonomy" hidden class="mem-panel">'
    '<form id="pr-aut-form" class="mem-card">'
    '<div class="mem-card-top">'
    '<div class="flex items-center gap-2 flex-wrap"><span class="mem-card-title" data-i18n="pr_aut_head">REALM v2.0 Platform Autonomy Boundary</span>'
    '<span class="mod-pill" data-i18n="pr_aut_sub">Bounds Actions Only — Never Reads</span></div>'
    '<button type="submit" data-i18n="pr_aut_apply" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Apply REALM Patch</button>'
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
    '<button type="submit" data-i18n="hr_hook_add_btn" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">+ Add Hook</button></div>'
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
