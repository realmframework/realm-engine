"""Antigravity/VS Code-style edge-to-edge Split-Pane Built-In Browser & Web Pilot."""

_BP_GLOBE = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>'
_BP_BACK = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>'
_BP_FWD = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>'
_BP_RELOAD = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36L21 8"/><path d="M21 3v5h-5"/></svg>'
_BP_SEARCH = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
_BP_STAR = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
_BP_PILOT = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9Z"/><path d="M19 16l.7 1.8L21.5 18.5l-1.8.7L19 21l-.7-1.8-1.8-.7 1.8-.7Z"/></svg>'
_BP_BMLIST = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>'
_BP_CLIP = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M12 18v-6M9 15h6"/></svg>'
_BP_SEO = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M8.5 11.2l1.7 1.7 3.3-3.5"/></svg>'
_BP_SPLIT = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16"/></svg>'
_BP_STOP = '<svg aria-hidden="true" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>'

BROWSER_MODAL_HTML: str = (
    '<section id="browser-modal" hidden aria-labelledby="browser-modal-title" class="bp-split-shell">'
    '<header class="wb-zone-bar bp-top-bar">'
    '<div class="wb-bar-left bp-tab-row">'
    '<div class="bp-tab-chip">'
    f'<span class="bp-tab-ico">{_BP_GLOBE}</span>'
    '<span id="browser-modal-title" class="bp-tab-title" data-i18n="bp_new_tab">New Tab</span>'
    '<span id="bp-engine-pill" class="bp-engine-tag" title="Isolated local browser">Chrome CDP</span>'
    "</div>"
    '<button id="bp-new-tab-btn" type="button" aria-label="New browser tab" title="Start page" data-i18n-title="bp_new_tab" class="wb-icon-btn wb-tab-add-btn">+</button>'
    "</div>"
    '<div class="wb-bar-actions">'
    f'<button id="bp-restore-chat-btn" type="button" hidden aria-label="Show Chat beside Browser" title="Show Chat beside Browser" data-i18n-aria-label="bp_split_chat" data-i18n-title="bp_split_chat" class="wb-icon-btn">{_BP_SPLIT}</button>'
    f'<button id="bp-pilot-toggle-btn" type="button" aria-pressed="false" aria-label="Web Pilot Agent" title="Web Pilot Agent" data-i18n-aria-label="bp_pilot_btn" data-i18n-title="bp_pilot_btn" class="wb-icon-btn">{_BP_PILOT}</button>'
    f'<button id="bp-bm-menu-btn" type="button" popovertarget="bp-bm-popover" aria-expanded="false" aria-label="Bookmarks and History" title="Bookmarks & History" data-i18n-aria-label="bp_bms_head" data-i18n-title="bp_bms_head" class="wb-icon-btn">{_BP_BMLIST}</button>'
    f'<button id="bp-clip-btn" type="button" aria-label="Clip page to Workspace" title="Clip page to Workspace" data-i18n-aria-label="bp_clip" data-i18n-title="bp_clip" class="wb-icon-btn">{_BP_CLIP}</button>'
    f'<button id="bp-seo-btn" type="button" aria-label="Audit in SEO Studio" title="Audit in SEO Studio" data-i18n-aria-label="bp_seo" data-i18n-title="bp_seo" class="wb-icon-btn">{_BP_SEO}</button>'
    '<button id="close-browser-modal" type="button" aria-label="Close Built-In Browser" title="Close Browser" data-i18n-aria-label="brp_close_aria" class="wb-icon-btn">✕</button>'
    "</div>"
    "</header>"
    '<div id="bp-bm-popover" popover="auto" class="rail-popover bp-bm-pop" aria-label="Bookmarks and Recent Visits">'
    '<div class="bp-pop-sec"><span class="bp-pop-head" data-i18n="bp_bms_head">Bookmarks</span><div id="bp-bm-list" class="bp-pop-list"></div></div>'
    '<div class="bp-pop-sec bp-pop-sep"><span class="bp-pop-head" data-i18n="bp_hist_head">Recent Visits</span><div id="bp-hist-list" class="bp-pop-list"></div></div>'
    "</div>"
    '<div class="bp-addr-bar">'
    '<div class="bp-nav-btns">'
    f'<button id="bp-back-btn" type="button" aria-label="Browser back" title="Back" class="wb-icon-btn bp-nav-btn">{_BP_BACK}</button>'
    f'<button id="bp-fwd-btn" type="button" aria-label="Browser forward" title="Forward" class="wb-icon-btn bp-nav-btn">{_BP_FWD}</button>'
    f'<button id="bp-reload-btn" type="button" aria-label="Reload page" title="Reload" class="wb-icon-btn bp-nav-btn">{_BP_RELOAD}</button>'
    "</div>"
    '<form id="bp-nav-form" class="bp-omnibox">'
    f'<span class="bp-omni-ico">{_BP_GLOBE}</span>'
    '<input id="bp-url-inp" type="text" maxlength="500" autocomplete="off" spellcheck="false" aria-label="Search or enter a URL" data-i18n-placeholder="bp_url_ph" placeholder="Search or enter a URL…" class="bp-omni-inp"/>'
    f'<button id="bp-bm-btn" type="button" aria-label="Bookmark this page" title="Bookmark this page" data-i18n-title="bp_bm_add" class="bp-omni-act">{_BP_STAR}</button>'
    "</form>"
    f'<button id="bp-stop-btn" type="button" hidden aria-label="Stop browser session" title="Stop browser session" data-i18n-title="bp_stop" class="wb-icon-btn bp-nav-btn bp-stop-btn">{_BP_STOP}</button>'
    "</div>"
    '<div id="bp-lock-banner" hidden class="bp-banner">'
    '<span class="bp-banner-txt" data-i18n="bp_lock_msg">Local-Only Lock is ON — external browsing is blocked. Turn off Local-Only Lock in Settings to launch the isolated browser.</span>'
    "</div>"
    '<div id="bp-approval-box" hidden class="bp-banner bp-approval">'
    '<div class="bp-approval-copy"><strong id="bp-app-title"></strong><span id="bp-app-reason"></span></div>'
    '<div class="bp-approval-acts"><button id="bp-app-cancel" type="button" data-i18n="cancel" class="wb-btn wb-btn-sm">Cancel</button>'
    '<button id="bp-app-confirm" type="button" data-i18n="pr_app_confirm" class="bp-primary-btn">Approve Once</button></div>'
    "</div>"
    '<div id="bp-pilot-drawer" hidden class="bp-pilot-drawer">'
    '<form id="bp-pilot-form" class="bp-pilot-row">'
    f'<span class="bp-pilot-ico">{_BP_PILOT}</span>'
    '<input id="bp-goal-inp" type="text" maxlength="1000" aria-label="Autonomous Web Pilot goal" data-i18n-placeholder="bp_goal_ph" placeholder="Describe what the agent should check on this site (Tier 3 pauses before clicks)…" class="bp-pilot-inp"/>'
    '<button id="bp-pilot-run-btn" type="submit" data-i18n="bp_pilot_run" class="bp-primary-btn">Run Pilot</button>'
    '<button id="bp-pilot-stop-btn" type="button" hidden data-i18n="bp_pilot_stop" class="wb-btn wb-btn-sm">Stop</button>'
    "</form>"
    '<div id="bp-pilot-card" hidden class="bp-pilot-trace">'
    '<div class="bp-trace-head"><span data-i18n="bp_pilot_trace">Web Pilot Trace</span><span id="bp-pilot-state" class="ch-badge"></span></div>'
    '<div id="bp-pilot-steps" class="bp-trace-steps"></div>'
    '<p id="bp-pilot-summary" hidden class="bp-trace-sum"></p>'
    "</div>"
    "</div>"
    '<div class="bp-stage">'
    '<div id="bp-empty-state" class="bp-launchpad">'
    '<div class="bp-launch-inner">'
    '<form id="bp-home-form" class="bp-home-omni">'
    f'<span class="bp-omni-ico">{_BP_SEARCH}</span>'
    '<input id="bp-home-url" type="text" maxlength="500" autocomplete="off" spellcheck="false" aria-label="Search or enter a URL" data-i18n-placeholder="bp_url_ph" placeholder="Search or enter a URL…"/>'
    "</form>"
    '<div class="bp-launch-group">'
    '<span class="bp-launch-label" data-i18n="bp_quick_head">Quick Launch</span>'
    f'<button type="button" data-bp-quick="https://realmframework.org" class="bp-launch-row">{_BP_GLOBE}<span>realmframework.org</span><small>REALM Framework</small></button>'
    f'<button type="button" data-bp-quick="https://example.com" class="bp-launch-row">{_BP_GLOBE}<span>example.com</span><small>Test Page</small></button>'
    "</div>"
    '<div id="bp-home-bms-wrap" hidden class="bp-launch-group">'
    '<span class="bp-launch-label" data-i18n="bp_bms_head">Bookmarks</span>'
    '<div id="bp-home-bms" class="bp-launch-list"></div>'
    "</div>"
    '<div id="bp-home-hist-wrap" hidden class="bp-launch-group">'
    '<span class="bp-launch-label" data-i18n="bp_hist_head">Recent Visits</span>'
    '<div id="bp-home-hist" class="bp-launch-list"></div>'
    "</div>"
    '<p class="bp-launch-note" data-i18n="bp_iso_badge">Isolated Profile · Zero Personal Cookies · Tier 3 Gated</p>'
    "</div>"
    "</div>"
    '<div id="bp-viewport-wrap" hidden tabindex="0" aria-label="Live browser viewport — click and type directly" class="bp-vp-wrap">'
    '<img id="bp-viewport-img" hidden decoding="async" draggable="false" alt="Isolated built-in browser live viewport"/>'
    "</div>"
    "</div>"
    '<footer id="bp-page-dock" class="bp-page-dock">'
    '<div id="bp-live-controls" hidden class="bp-dock-ctrl">'
    '<button id="bp-scroll-up" type="button" aria-label="Scroll up" title="Scroll up" class="wb-btn wb-btn-sm">↑</button>'
    '<button id="bp-scroll-down" type="button" aria-label="Scroll down" title="Scroll down" class="wb-btn wb-btn-sm">↓</button>'
    '<form id="bp-type-form" class="bp-type-form">'
    '<input id="bp-type-inp" type="text" maxlength="400" aria-label="Text to type into page" data-i18n-placeholder="bp_type_ph" placeholder="Type into active field…" class="bp-type-inp"/>'
    '<button type="submit" data-i18n="bp_type_btn" class="wb-btn wb-btn-sm">Type</button>'
    '<button id="bp-enter-btn" type="button" aria-label="Send Enter key" title="Send Enter" class="wb-btn wb-btn-sm">⏎</button>'
    "</form>"
    "</div>"
    '<span id="bp-status" role="status" aria-live="polite" data-i18n="bp_foot_note" class="bp-status-txt">Click or scroll the live viewport · Isolated profile</span>'
    "</footer>"
    "</section>"
)
