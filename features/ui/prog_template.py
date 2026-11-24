"""Native <dialog> markup for Programming Studio (Warrior + Mage) & REALM v2.0 Autonomy Hub."""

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
    '<span class="mod-pill" data-i18n="pr_role_pill">Warrior + Mage · REALM v2.0</span>'
    '<button id="pr-head-autonomy" type="button" aria-label="Change REALM Autonomy Tier" class="pr-tier is-tier_2">Standard REALM v2.0</button>'
    "</div>"
    '<button id="close-prog-modal" type="button" autofocus aria-label="Close Programming Studio" data-i18n-aria-label="pr_close_aria" '
    'class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>'
    "</header>"
    '<div id="prog-tablist" role="tablist" aria-label="Programming Studio and Autonomy sections" class="mem-tabs">'
    '<button id="pr-tab-git" type="button" role="tab" data-pr-tab="git" aria-selected="true" tabindex="0" class="mem-tab"><span data-i18n="pr_t_git">Git &amp; Diff</span><span id="pr-cnt-git" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-runner" type="button" role="tab" data-pr-tab="runner" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_runner">Test &amp; Lint Runner</span></button>'
    '<button id="pr-tab-decisions" type="button" role="tab" data-pr-tab="decisions" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_dec">DECISIONS/ (ADRs)</span><span id="pr-cnt-dec" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-specs" type="button" role="tab" data-pr-tab="specs" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_specs">Spec-to-Code</span><span id="pr-cnt-specs" hidden class="mem-tab-cnt">0</span></button>'
    '<button id="pr-tab-autonomy" type="button" role="tab" data-pr-tab="autonomy" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="pr_t_aut">Autonomy Tiers</span></button>'
    '<button id="pr-tab-hooks" type="button" role="tab" data-pr-tab="hooks" aria-selected="false" tabindex="-1" class="mem-tab"><span data-i18n="hr_hooks_tab">Lifecycle Hooks</span></button>'
    "</div>"
    '<div class="mem-body">'
    '<div id="pr-approval-box" hidden class="pr-approval-bar">'
    '<div class="flex flex-col gap-0.5"><span id="pr-app-title" class="text-xs font-semibold text-[#EEF2F8]"></span><span id="pr-app-reason" class="text-xs text-[#A0B0C8]"></span></div>'
    '<div class="flex items-center gap-2"><button id="pr-app-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="pr-app-confirm" type="button" data-i18n="pr_app_confirm" class="px-3 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Approve Once as Player</button></div>'
    "</div>"
    '<section id="pr-panel-git" role="tabpanel" aria-labelledby="pr-tab-git" class="mem-panel">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><div class="flex items-center gap-2 flex-wrap">'
    '<span id="pr-git-branch" class="mod-badge mod-badge-cls">No Git Repo</span>'
    '<span id="pr-git-cwd" class="text-2xs font-mono text-[#738196] truncate"></span></div>'
    '<button id="pr-git-refresh" type="button" data-i18n="pr_refresh" class="wb-btn wb-btn-sm">↻ Refresh</button></div>'
    '<form id="pr-commit-form" class="flex items-center gap-2 flex-wrap">'
    '<input id="pr-commit-msg" type="text" maxlength="200" aria-label="Local Git commit message" data-i18n-placeholder="pr_commit_ph" placeholder="Local commit message (Tier 3 — requires Player approval)…" class="fg-inp flex-1"/>'
    '<button id="pr-commit-btn" type="submit" data-i18n="pr_commit_btn" class="px-3 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Commit (Tier 3)</button>'
    "</form></div>"
    '<div class="fg-split">'
    '<div class="flex flex-col gap-2.5">'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_git_changes">Changed Files</span></div><div id="pr-git-files" class="flex flex-col gap-1 text-xs font-mono"></div></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_git_commits">Recent Commits</span></div><div id="pr-git-commits" class="flex flex-col gap-1 text-xs"></div></div>'
    "</div>"
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_git_diff">Unified Diff</span></div><pre id="pr-diff-pre" class="pr-diff-pre"></pre></div>'
    "</div></section>"
    '<section id="pr-panel-runner" role="tabpanel" aria-labelledby="pr-tab-runner" hidden class="mem-panel">'
    '<div class="mem-card">'
    '<div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_run_head">Detected Verification Presets (Tier 1)</span></div>'
    '<div id="pr-presets-row" class="seo-chips"></div>'
    "</div>"
    '<div class="fg-split">'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_run_out">Latest Output</span><span id="pr-run-badge" class="mod-pill">—</span></div><pre id="pr-run-out" class="pr-diff-pre"></pre></div>'
    '<div class="mem-card"><div class="mem-card-top"><span class="mem-card-title" data-i18n="pr_run_hist">Run History</span></div><div id="pr-runs-list" class="flex flex-col gap-2"></div></div>'
    "</div></section>"
    + PROG_DECISIONS_PANEL_HTML
    + PROG_SPECS_PANEL_HTML
    + PROG_AUTONOMY_PANEL_HTML
    + PROG_HOOKS_PANEL_HTML
    + '</div><footer class="mem-foot">'
    '<span id="pr-status" role="status" aria-live="polite" data-i18n="pr_foot_note" class="mod-foot-note">REALM v2.0 Platform Autonomy Engine enforces Tier 1–3 reversibility boundaries &amp; append-only DECISIONS/.</span>'
    '<button id="pr-done-btn" type="button" data-i18n="mod_done" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Done</button>'
    "</footer></dialog>"
)
