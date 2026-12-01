"""True-DRY Single-Bar 4-Zone Workbench Markup: Unified Chat Tabs, Split Chat, Bottom Tools & Engine Inspector."""

from features.ui import icons
from features.ui import live_voice_stage_template as lvt
from features.ui.browser_template import BROWSER_MODAL_HTML
from features.ui.terminal_template import TERMINAL_BAR_ACTIONS_HTML, TERMINAL_PANE_HTML

CENTER_TABBAR_HTML: str = (
    '<header id="center-tabbar" class="wb-zone-bar" aria-label="Workspace bar">'
    '<div class="wb-bar-left">'
    f'<button id="sidebar-open-btn" aria-label="Expand sidebar" data-i18n-aria-label="aria_expand_rail" type="button" class="hidden topbar-icon-btn">{icons.ICON_SIDEBAR_LEFT}</button>'
    '<div id="center-chat-tabs-group" class="wb-tabs-with-add">'
    '<div id="center-tablist" role="tablist" aria-label="Open chats" data-i18n-aria-label="wb_open_chats_aria" class="wb-tab-strip"></div>'
    '<button id="center-add-tab-btn" type="button" aria-label="New Chat" title="New Chat" data-i18n-aria-label="new_chat" data-i18n-title="new_chat" class="wb-icon-btn wb-tab-add-btn">+</button>'
    "</div>"
    "</div>"
    '<div id="center-chat-actions" class="wb-bar-actions">'
    '<label for="center-agent-select" class="visually-hidden" data-i18n="sh_st_agent">Active Agent</label>'
    '<select id="center-agent-select" aria-label="Active Agent" data-i18n-aria-label="sh_st_agent" class="wb-compact-select"></select>'
    f'<button id="center-split-btn" type="button" aria-pressed="false" aria-label="Split chat right" title="Split chat right" data-i18n-aria-label="sh_toggle_right" data-i18n-title="sh_toggle_right" class="wb-icon-btn">{icons.ICON_SPLIT_EDITOR}</button>'
    '<button id="center-primary-close-btn" type="button" hidden aria-label="Close left pane" title="Close left pane" data-i18n-aria-label="sp_close_left" data-i18n-title="sp_close_left" class="wb-icon-btn">✕</button>'
    "</div>"
    "</header>"
)

CENTER_SPLIT_PANE_HTML: str = (
    '<div id="center-split-resizer" hidden role="separator" tabindex="0" aria-orientation="vertical" aria-valuemin="28" aria-valuemax="72" aria-valuenow="50" aria-label="Resize split chats" data-i18n-aria-label="sp_resize_aria" class="wb-resizer wb-resizer-v"></div>'
    '<section id="center-split-pane" hidden aria-label="Split Pane" data-i18n-aria-label="sp_pane_aria">'
    '<header id="split-chat-header" class="wb-zone-bar">'
    '<div class="wb-bar-left">'
    '<div class="wb-tabs-with-add">'
    '<div id="split-chat-tablist" role="tablist" aria-label="Split chat tabs" class="wb-tab-strip"></div>'
    '<button id="split-chat-add-btn" type="button" aria-label="New split chat" title="New split chat" data-i18n-aria-label="new_chat" data-i18n-title="new_chat" class="wb-icon-btn wb-tab-add-btn">+</button>'
    "</div>"
    "</div>"
    '<div class="wb-bar-actions">'
    '<label for="split-agent-select" class="visually-hidden" data-i18n="sp_agent_aria">Split chat agent</label>'
    '<select id="split-agent-select" aria-label="Split chat agent" data-i18n-aria-label="sp_agent_aria" class="wb-compact-select"></select>'
    '<button id="split-chat-close-btn" type="button" aria-label="Close split chat" title="Close split chat" data-i18n-aria-label="sp_close" data-i18n-title="sp_close" class="wb-icon-btn">✕</button>'
    "</div>"
    "</header>"
    '<iframe id="center-split-frame" class="wb-embed-frame" title="Split Chat"></iframe>'
    + BROWSER_MODAL_HTML
    + "</section>"
)

BOTTOM_PANEL_HTML: str = (
    '<div id="bottom-panel-resizer" hidden role="separator" tabindex="0" aria-orientation="horizontal" aria-valuemin="22" aria-valuemax="78" aria-valuenow="56" aria-label="Resize bottom panel" data-i18n-aria-label="bp_resize_aria" class="wb-resizer wb-resizer-h"></div>'
    '<section id="bottom-panel" hidden aria-label="Work tools panel" data-i18n-aria-label="bp_panel_aria">'
    '<header class="wb-zone-bar">'
    '<div id="bottom-panel-tablist" role="tablist" aria-label="Bottom panel tools" data-i18n-aria-label="bp_tools_aria" class="wb-tab-strip">'
    '<button type="button" role="tab" id="bp-tab-terminal" data-bp-tool="terminal" aria-selected="true" class="wb-zone-tab"><span data-i18n="term_tab">Terminal</span></button>'
    '<button type="button" role="tab" id="bp-tab-work" data-bp-tool="work" aria-selected="false" class="wb-zone-tab"><span data-i18n="work_board_nav">Board &amp; Calendar</span></button>'
    '<button type="button" role="tab" id="bp-tab-focus" data-bp-tool="focus" aria-selected="false" class="wb-zone-tab"><span data-i18n="focus_nav">Focus &amp; Goals</span></button>'
    '<button type="button" role="tab" id="bp-tab-impact" data-bp-tool="impact" aria-selected="false" class="wb-zone-tab"><span data-i18n="impact_nav">Time &amp; Impact</span></button>'
    '<button type="button" role="tab" id="bp-tab-workflows" data-bp-tool="workflows" aria-selected="false" class="wb-zone-tab"><span data-i18n="workflows_nav">Workflows</span></button>'
    '<button type="button" role="tab" id="bp-tab-library" data-bp-tool="library" aria-selected="false" class="wb-zone-tab"><span data-i18n="library">Library</span></button>'
    "</div>"
    '<div class="wb-bar-actions">'
    + TERMINAL_BAR_ACTIONS_HTML
    + f'<button id="bottom-panel-more-btn" type="button" popovertarget="bottom-panel-more-menu" aria-expanded="false" aria-label="Show or hide bottom panel tools" title="Show or hide tools" data-i18n-aria-label="bp_manage_tools" data-i18n-title="bp_manage_tools" class="wb-icon-btn">{icons.ICON_MORE}</button>'
    '<div id="bottom-panel-more-menu" popover="auto" class="rail-popover" aria-label="Bottom panel tools">'
    '<div focusgroup="menu nomemory" class="bp-menu-group" aria-label="Toggle visible tools">'
    '<button type="button" role="menuitemcheckbox" aria-checked="true" data-bp-vis="terminal" class="shell-pop-item bp-check-item"><span data-i18n="term_tab">Terminal</span></button>'
    '<button type="button" role="menuitemcheckbox" aria-checked="true" data-bp-vis="work" class="shell-pop-item bp-check-item"><span data-i18n="work_board_nav">Board &amp; Calendar</span></button>'
    '<button type="button" role="menuitemcheckbox" aria-checked="true" data-bp-vis="focus" class="shell-pop-item bp-check-item"><span data-i18n="focus_nav">Focus &amp; Goals</span></button>'
    '<button type="button" role="menuitemcheckbox" aria-checked="true" data-bp-vis="impact" class="shell-pop-item bp-check-item"><span data-i18n="impact_nav">Time &amp; Impact</span></button>'
    '<button type="button" role="menuitemcheckbox" aria-checked="true" data-bp-vis="workflows" class="shell-pop-item bp-check-item"><span data-i18n="workflows_nav">Workflows</span></button>'
    '<button type="button" role="menuitemcheckbox" aria-checked="true" data-bp-vis="library" class="shell-pop-item bp-check-item"><span data-i18n="library">Library</span></button>'
    '<div class="shell-pop-sep"><button id="bp-manage-modules-btn" type="button" class="shell-pop-item"><span data-i18n="mod_manage_btn">Manage Modules</span></button></div>'
    "</div>"
    "</div>"
    f'<button id="bottom-panel-max-btn" type="button" aria-pressed="false" aria-label="Maximize panel size" title="Maximize panel size" data-i18n-aria-label="bp_max_aria" data-i18n-title="bp_max_aria" class="wb-icon-btn">{icons.ICON_CHEVRON_UP}</button>'
    '<button id="bottom-panel-close-btn" type="button" aria-label="Close panel" title="Close panel" data-i18n-aria-label="bp_close_aria" data-i18n-title="bp_close_aria" class="wb-icon-btn">✕</button>'
    "</div>"
    "</header>"
    + TERMINAL_PANE_HTML
    + '<iframe id="bottom-panel-frame" class="wb-embed-frame" title="Work tools panel"></iframe>'
    "</section>"
)

RIGHT_SIDEBAR_HTML: str = (
    '<div id="right-sidebar-resizer" hidden role="separator" tabindex="0" aria-orientation="vertical" aria-valuemin="260" aria-valuemax="560" aria-valuenow="348" aria-label="Resize right sidebar" data-i18n-aria-label="rs_resize_aria" class="wb-resizer wb-resizer-v"></div>'
    '<aside id="inspector-sidebar" hidden aria-label="Right sidebar: Copilot and Engine Inspector">'
    '<header class="wb-zone-bar">'
    '<div id="right-sidebar-tablist" role="tablist" aria-label="Right sidebar views" class="wb-tab-strip">'
    f'<button id="right-tab-copilot" type="button" role="tab" data-right-tab="copilot" aria-selected="true" class="wb-zone-tab">{icons.ICON_COPILOT}<span data-i18n="rs_tab_copilot">Copilot</span></button>'
    f'<button id="right-tab-inspector" type="button" role="tab" data-right-tab="inspector" aria-selected="false" tabindex="-1" class="wb-zone-tab">{icons.ICON_INSPECTOR_LUPE}<span data-i18n="rs_tab_inspector">Inspector</span></button>'
    "</div>"
    '<button id="close-inspector-btn" type="button" aria-label="Close right sidebar" data-i18n-aria-label="aria_close_inspector" class="wb-icon-btn inspector-mobile-close">✕</button>'
    "</header>"
    '<div id="right-panel-copilot" role="tabpanel" aria-labelledby="right-tab-copilot" class="right-copilot-pane">'
    '<div class="cp-head">'
    '<div class="cp-agent-wrap"><span id="cp-agent-dot" aria-hidden="true" class="cp-agent-dot"></span>'
    '<select id="cp-agent-select" aria-label="Copilot agent" data-i18n-aria-label="cp_agent_aria" class="wb-compact-select cp-agent-select"></select></div>'
    '<div class="cp-head-actions">'
    '<button id="hr-rewind-last-btn" type="button" hidden data-i18n="hr_rewind_btn" class="wb-btn wb-btn-sm">↺ Rewind</button>'
    '<button id="cp-tier-badge" type="button" popovertarget="cp-options-popover" aria-label="Copilot Autonomy Tier" title="Active Autonomy Tier — click to switch" class="cp-tier-pill">T1–2</button>'
    f'<button id="cp-options-btn" type="button" popovertarget="cp-options-popover" aria-expanded="false" aria-label="Copilot options" title="Copilot options" data-i18n-aria-label="cp_opts_aria" data-i18n-title="cp_opts_aria" class="wb-icon-btn">{icons.ICON_SLIDERS}</button>'
    '<button id="cp-clear-btn" type="button" data-i18n="cp_new" class="wb-btn wb-btn-sm">New</button>'
    "</div>"
    "</div>"
    '<div id="cp-options-popover" popover="auto" class="rail-popover cp-opts-popover" aria-label="Copilot options">'
    '<div class="drawer-heading" style="padding:0.15rem 0.45rem 0.45rem" data-i18n="cp_opts_head">COPILOT OPTIONS</div>'
    '<label class="cp-opt-col"><span><strong>Autonomy Tier</strong><small>Controls whether Copilot auto-applies reversible actions (with Undo) or asks first</small></span>'
    '<select id="cp-tier-select" aria-label="Copilot Autonomy Tier" class="cp-tier-select">'
    '<option value="review_all">Review All (Always Ask)</option>'
    '<option value="tier_1_only">Tier 1 Auto (Reversible + Undo)</option>'
    '<option value="tier_1_2" selected>Tier 1–2 Standard (Auto + Undo)</option>'
    '<option value="tier_1_3_patched">Tier 1–3 Patched (Full Local)</option>'
    "</select></label>"
    + lvt.CP_VERBOSITY_OPT_HTML
    + '<label class="cp-opt-row"><span><strong data-i18n="cp_tools_lbl">Workspace File Tools</strong><small data-i18n="cp_tools_desc">Read &amp; edit files, run checks &amp; save undo points</small></span><input id="cp-workspace-tools-toggle" type="checkbox" switch role="switch"/></label>'
    '<label id="hr-verify-wrap" hidden class="cp-opt-row"><span><strong data-i18n="hr_auto_verify">Auto-Verify</strong><small data-i18n="cp_verify_desc">Run checks automatically after edits</small></span><input id="hr-auto-verify" type="checkbox" switch role="switch" checked/></label>'
    '<label id="hr-worktree-wrap" hidden class="cp-opt-row"><span><strong data-i18n="hr_worktree">Git Worktree</strong><small data-i18n="cp_wt_desc">Stage edits in an isolated branch first</small></span><input id="hr-worktree-toggle" type="checkbox" switch role="switch"/></label>'
    '<label id="hr-sandbox-wrap" hidden class="cp-opt-row"><span><strong>Sandbox (No Egress)</strong><small id="hr-sandbox-desc">Run checks in an isolated container</small></span><input id="hr-sandbox-toggle" type="checkbox" switch role="switch"/></label>'
    '<label id="hr-specs-wrap" hidden class="cp-opt-row"><span><strong>Independent Spec Check</strong><small id="hr-specs-desc">Verify edits against Requirements Studio specs</small></span><input id="hr-specs-toggle" type="checkbox" switch role="switch"/></label>'
    '<div class="shell-pop-sep"><button id="hr-hooks-btn" type="button" class="shell-pop-item"><span data-i18n="hr_hooks_tab">Lifecycle Hooks</span></button></div>'
    "</div>"
    '<div id="cp-messages" class="cp-messages" aria-live="polite"></div>'
    '<div class="cp-compose-wrap">'
    + lvt.COPILOT_LIVE_VOICE_BAR_HTML
    + '<div id="cp-file-menu" hidden role="listbox" aria-label="Workspace files" class="cp-file-menu"></div>'
    '<div id="cp-chips" class="cp-chips" aria-label="Attached Copilot context"></div>'
    '<form id="cp-form" class="cp-dock">'
    '<div class="cp-dock-row">'
    '<textarea id="cp-input" rows="1" aria-label="Ask Copilot" placeholder="Ask, #file, or edit…" data-i18n-placeholder="cp_ph" class="cp-input"></textarea>'
    f'<button id="cp-mic-btn" type="button" aria-pressed="false" aria-label="Speak to Copilot" title="Speak to Copilot (auto-sends)" class="cp-mic-btn">{icons.ICON_MIC}</button>'
    f'<button id="cp-live-voice-btn" type="button" aria-pressed="false" aria-label="Live Voice with Copilot" title="Live Voice with Copilot" class="cp-mic-btn live-voice-btn">{icons.ICON_WAVEFORM}</button>'
    '<button id="cp-send-btn" type="submit" aria-label="Send to Copilot" class="cp-send">↑</button>'
    "</div>"
    '<div class="cp-meta-bar">'
    '<select id="cp-model-select" aria-label="Copilot model" data-i18n-aria-label="cp_model_aria" class="cp-meta-select"></select>'
    '<select id="cp-format-select" aria-label="Copilot output format" data-i18n-aria-label="cp_format_aria" class="cp-meta-select"></select>'
    "</div>"
    "</form></div>"
    "</div>"
    '<div id="right-panel-inspector" role="tabpanel" aria-labelledby="right-tab-inspector" hidden class="right-sidebar-scroll">'
    '<div id="inspector-sidebar-body" class="flex flex-col gap-4 text-sm shrink-0 pb-10"></div>'
    "</div>"
    "</aside>"
)

CENTER_FILE_VIEW_HTML: str = '<section id="center-file-view" hidden class="center-file-view" aria-label="File view"></section>'
