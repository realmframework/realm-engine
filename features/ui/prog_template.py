"""Modern Engineering Command Center markup for Programming Studio & REALM v2.0 Autonomy."""

from features.ui.api_lab_template import API_LAB_PANEL_HTML
from features.ui.dev_services_template import DEV_SERVICES_PANEL_HTML
from features.ui.prog_panels_template import (
    PROG_AUTONOMY_PANEL_HTML,
    PROG_DECISIONS_PANEL_HTML,
    PROG_HOOKS_PANEL_HTML,
    PROG_SPECS_PANEL_HTML,
)

PROG_MODAL_HTML: str = (
    '<dialog id="prog-modal" closedby="any" aria-labelledby="prog-modal-title" '
    'class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-[rgba(238,242,248,0.16)] shadow-2xl">'
    '<header class="mem-head">'
    '<div class="flex items-center gap-2.5 min-w-0 flex-wrap">'
    '<h2 id="prog-modal-title" data-i18n="pr_title" class="text-lg font-semibold text-[#EEF2F8]">Programming Studio</h2>'
    '<span class="mod-pill" data-i18n="pr_role_pill">Engineering Command Center</span>'
    '<button id="pr-head-autonomy" type="button" aria-label="Change REALM Autonomy Tier" class="pr-tier is-tier_2">Standard REALM v2.0</button>'
    "</div>"
    '<button id="close-prog-modal" type="button" autofocus aria-label="Close Programming Studio" data-i18n-aria-label="pr_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="prog-tablist" role="tablist" aria-label="Programming Studio and Autonomy sections" class="mem-tabs">'
    '<button id="pr-tab-runner" type="button" role="tab" data-pr-tab="runner" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="pr_t_runner">Test &amp; Lint Runner</span><span id="pr-cnt-runs" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-services" type="button" role="tab" data-pr-tab="services" aria-selected="false" tabindex="-1" class="mem-tab"><span>Dev Services</span><span id="pr-cnt-services" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-apilab" type="button" role="tab" data-pr-tab="apilab" aria-selected="false" tabindex="-1" class="mem-tab"><span>API Lab</span><span id="pr-cnt-apilab" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-decisions" type="button" role="tab" data-pr-tab="decisions" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_dec">DECISIONS/ (ADRs)</span><span id="pr-cnt-dec" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-specs" type="button" role="tab" data-pr-tab="specs" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_specs">Spec-to-Code</span><span id="pr-cnt-specs" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-git" type="button" role="tab" data-pr-tab="git" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_git">Repository Bridge</span><span id="pr-cnt-git" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-autonomy" type="button" role="tab" data-pr-tab="autonomy" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_aut">Autonomy Tiers</span></button>'
    '<button id="pr-tab-hooks" type="button" role="tab" data-pr-tab="hooks" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="hr_hooks_tab">Lifecycle Hooks</span></button>'
    "</div>"
    '<div class="mem-body">'
    '<div id="pr-approval-box" hidden class="pr-approval-bar">'
    '<div class="flex flex-col gap-0.5"><span id="pr-app-title" class="text-xs font-semibold text-[#EEF2F8]"></span><span id="pr-app-reason" class="text-xs text-[#A0B0C8]"></span></div>'
    '<div class="flex items-center gap-2"><button id="pr-app-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="pr-app-confirm" type="button" data-i18n="pr_app_confirm" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Approve Once as Player</button></div>'
    "</div>"
    # --- TAB 1 (DEFAULT): VERIFICATION & ENGINEERING COMMAND CENTER ---
    '<section id="pr-panel-runner" role="tabpanel" aria-labelledby="pr-tab-runner" class="mem-panel">'
    '<div class="pr-hero-grid">'
    '<div class="pr-kpi-card"><div class="pr-kpi-top"><span class="pr-kpi-lbl">Repository</span><span id="pr-kpi-git-dot" class="ch-badge">—</span></div>'
    '<div id="pr-kpi-branch" class="pr-kpi-val">No Git Repo</div><span id="pr-kpi-branch-sub" class="pr-kpi-sub">Link a Git repository folder to unlock live diffs.</span>'
    '<button id="pr-open-git-sidebar-btn" type="button" class="wb-btn wb-btn-sm pr-kpi-act">Open Source Control →</button></div>'
    '<div class="pr-kpi-card"><div class="pr-kpi-top"><span class="pr-kpi-lbl">Verification Gate</span><span id="pr-kpi-check-badge" class="ch-badge">Idle</span></div>'
    '<div id="pr-kpi-checks" class="pr-kpi-val">Ready</div><span id="pr-kpi-checks-sub" class="pr-kpi-sub">Auto-detected local test, lint &amp; typecheck suites.</span>'
    '<button id="pr-run-all-btn" type="button" class="wb-btn wb-btn-sm wb-btn-primary pr-kpi-act">▶ Run All Checks</button></div>'
    '<div class="pr-kpi-card"><div class="pr-kpi-top"><span class="pr-kpi-lbl">Architecture ADRs</span><span id="pr-kpi-adr-badge" class="ch-badge">DECISIONS/</span></div>'
    '<div id="pr-kpi-adrs" class="pr-kpi-val">0 Active</div><span class="pr-kpi-sub">Append-only engineering decisions tracked in your vault.</span>'
    '<button id="pr-jump-adr-btn" type="button" class="wb-btn wb-btn-sm pr-kpi-act">+ Record Decision</button></div>'
    '<div class="pr-kpi-card"><div class="pr-kpi-top"><span class="pr-kpi-lbl">Autonomy &amp; Hooks</span><span class="pr-tier is-tier_2">REALM v2.0</span></div>'
    '<div id="pr-kpi-autonomy" class="pr-kpi-val">Standard REALM</div><span class="pr-kpi-sub">Deterministic guardrails on edits, commits &amp; tools.</span>'
    '<button id="pr-jump-aut-btn" type="button" class="wb-btn wb-btn-sm pr-kpi-act">Configure Guardrails</button></div>'
    "</div>"
    '<div class="mem-card">'
    '<div class="mem-card-top"><div class="flex items-center gap-2 flex-wrap"><span class="mem-card-title" data-i18n="pr_run_head">Detected Verification Presets (Tier 1)</span><span id="pr-cwd-pill" class="text-2xs font-mono text-[#738196]"></span></div>'
    '<div class="flex items-center gap-1.5"><button id="pr-open-term-btn" type="button" class="wb-btn wb-btn-sm">Open Terminal</button><button id="pr-runner-refresh" type="button" data-i18n="pr_refresh" class="wb-btn wb-btn-sm">↻ Refresh</button></div></div>'
    '<div id="pr-presets-row" class="pr-preset-grid"></div>'
    "</div>"
    '<div class="pr-runner-split">'
    '<div class="pr-console">'
    '<div class="pr-console-bar"><div class="pr-console-title"><span class="mem-card-title" data-i18n="pr_run_out">Console Output</span><span id="pr-run-badge" class="mod-pill">—</span><span id="pr-run-cmd" class="pr-console-cmd"></span></div>'
    '<div class="pr-console-acts"><button id="pr-copy-out-btn" type="button" class="wb-btn wb-btn-sm">Copy</button><button id="pr-fix-copilot-btn" type="button" hidden class="wb-btn wb-btn-sm wb-btn-primary">Ask Copilot to Fix →</button></div></div>'
    '<pre id="pr-run-out" class="pr-diff-pre"></pre></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_run_hist">Run History</span><span class="text-2xs text-[#738196]">Click any run to inspect</span></div>'
    '<div id="pr-runs-list" class="flex flex-col gap-1.5"></div></div>'
    "</div></section>"
    + DEV_SERVICES_PANEL_HTML
    + API_LAB_PANEL_HTML
    + PROG_DECISIONS_PANEL_HTML
    + PROG_SPECS_PANEL_HTML
    # --- TAB 4: REPOSITORY BRIDGE (LINKS DIRECTLY TO NATIVE SOURCE CONTROL & DIFF TABS) ---
    + '<section id="pr-panel-git" role="tabpanel" aria-labelledby="pr-tab-git" hidden class="mem-panel">'
    '<div class="pr-git-hero">'
    '<div class="flex flex-col gap-1"><div class="flex items-center gap-2 flex-wrap"><span id="pr-git-branch" class="mod-badge mod-badge-cls">No Git Repo</span><span id="pr-git-cwd" class="text-2xs font-mono text-[#738196] truncate"></span></div>'
    '<span class="text-xs text-[#A0B0C8]">Use REALM\'s native VS Code Source Control sidebar for staging, commit history &amp; side-by-side Diff Tabs — click any changed file below to open its diff directly.</span></div>'
    '<div class="flex items-center gap-2"><button id="pr-git-open-sc-btn" type="button" class="wb-btn wb-btn-sm wb-btn-primary">Open Source Control &amp; Diffs →</button><button id="pr-git-refresh" type="button" data-i18n="pr_refresh" class="wb-btn wb-btn-sm">↻ Refresh</button></div></div>'
    '<form id="pr-commit-form" class="mem-card"><div class="mem-card-top"><span class="mem-card-title">Quick Local Commit</span><span class="pr-tier is-tier_3">Tier 3 Guarded</span></div>'
    '<div class="flex items-center gap-2 flex-wrap"><input id="pr-commit-msg" type="text" maxlength="200" aria-label="Local Git commit message" data-i18n-placeholder="pr_commit_ph" placeholder="Local commit message (Tier 3 — requires Player approval)…" class="fg-inp flex-1"/>'
    '<button id="pr-commit-btn" type="submit" data-i18n="pr_commit_btn" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Commit (Tier 3)</button></div></form>'
    '<div class="pr-studio-split">'
    '<div class="flex flex-col gap-3">'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_git_changes">Changed Files</span><span class="text-2xs text-[#738196]">Click to open side-by-side diff</span></div><div id="pr-git-files" class="flex flex-col gap-1"></div></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_git_commits">Recent Commits</span></div><div id="pr-git-commits" class="flex flex-col gap-1.5 text-xs"></div></div></div>'
    '<div class="pr-console"><div class="pr-console-bar"><span class="mem-card-title" data-i18n="pr_git_diff">Unified Diff Preview</span><span class="text-2xs font-mono text-[#738196]">Read-only snapshot</span></div><pre id="pr-diff-pre" class="pr-diff-pre"></pre></div>'
    "</div></section>"
    + PROG_AUTONOMY_PANEL_HTML
    + PROG_HOOKS_PANEL_HTML
    + '</div><footer class="mem-foot">'
    '<span id="pr-status" role="status" aria-live="polite" data-i18n="pr_foot_note" class="mod-foot-note">REALM v2.0 Engineering Command Center · Tier 1–3 reversibility boundaries &amp; append-only DECISIONS/.</span>'
    '<button id="pr-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
