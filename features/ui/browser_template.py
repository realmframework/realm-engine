"""Clean Antigravity/VS Code-style edge-to-edge Split-Pane Built-In Browser (driven by Copilot & Main Chat)."""

_BP_GLOBE = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>'
_BP_BACK = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m15 18-6-6 6-6"/></svg>'
_BP_FWD = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg>'
_BP_RELOAD = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-2.64-6.36L21 8"/><path d="M21 3v5h-5"/></svg>'
_BP_SEARCH = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
_BP_STAR = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'
_BP_BMLIST = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>'
_BP_CLIP = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M12 18v-6M9 15h6"/></svg>'
_BP_SEO = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5M8.5 11.2l1.7 1.7 3.3-3.5"/></svg>'
_BP_SPLIT = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16"/></svg>'
_BP_STOP = '<svg aria-hidden="true" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>'
_BP_KEY = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="4.5"/><path d="m21 2-9.6 9.6M15.5 7.5 18 10M18 5l2.5 2.5"/></svg>'
_BP_PRIVATE = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 4 7v5c0 5 3.4 8.6 8 10 4.6-1.4 8-5 8-10V7l-8-4Z"/><path d="M9.5 12.5a2.5 2.5 0 0 1 5 0"/></svg>'

BROWSER_MODAL_HTML: str = (
    '<section id="browser-modal" hidden aria-labelledby="browser-modal-title" class="bp-split-shell">'
    '<header class="wb-zone-bar bp-top-bar">'
    '<span id="browser-modal-title" class="visually-hidden" data-i18n="bp_title">Built-In Browser</span>'
    '<div class="wb-bar-left bp-tab-row">'
    '<div id="bp-tablist" role="tablist" aria-label="Browser tabs" class="bp-tab-strip"></div>'
    '<button id="bp-new-tab-btn" type="button" aria-label="New browser tab" title="New Tab" data-i18n-title="bp_new_tab" class="wb-icon-btn wb-tab-add-btn">+</button>'
    f'<button id="bp-new-private-tab-btn" type="button" aria-label="New private browser tab" title="New Private Tab (isolated cookies &amp; storage for testing logged-out / second-user sessions)" class="wb-icon-btn bp-priv-add-btn">{_BP_PRIVATE}</button>'
    "</div>"
    '<div class="wb-bar-actions">'
    f'<button id="bp-restore-chat-btn" type="button" hidden aria-label="Show Chat beside Browser" title="Show Chat beside Browser" data-i18n-aria-label="bp_split_chat" data-i18n-title="bp_split_chat" class="wb-icon-btn">{_BP_SPLIT}</button>'
    f'<button id="bp-bm-menu-btn" type="button" popovertarget="bp-bm-popover" aria-expanded="false" aria-label="Bookmarks and History" title="Bookmarks & History" data-i18n-aria-label="bp_bms_head" data-i18n-title="bp_bms_head" class="wb-icon-btn">{_BP_BMLIST}</button>'
    f'<button id="bp-clip-btn" type="button" aria-label="Save page as Markdown" title="Save this webpage as a Markdown file in your workspace (clips/)" data-i18n-aria-label="bp_clip" data-i18n-title="bp_clip" class="wb-icon-btn">{_BP_CLIP}</button>'
    f'<button id="bp-seo-btn" type="button" aria-label="Audit in SEO Studio" title="Audit in SEO Studio" data-i18n-aria-label="bp_seo" data-i18n-title="bp_seo" class="wb-icon-btn">{_BP_SEO}</button>'
    '<button id="close-browser-modal" type="button" aria-label="Close Built-In Browser" title="Close Browser" data-i18n-aria-label="brp_close_aria" class="wb-icon-btn">✕</button>'
    "</div>"
    "</header>"
    '<div id="bp-bm-popover" popover="auto" class="rail-popover bp-bm-pop" aria-label="Bookmarks and Recent Visits">'
    '<div class="bp-pop-sec"><span class="bp-pop-head" data-i18n="bp_bms_head">Bookmarks</span><div id="bp-bm-list" class="bp-pop-list"></div></div>'
    '<div class="bp-pop-sec bp-pop-sep"><div class="bp-history-heading"><span class="bp-pop-head" data-i18n="bp_hist_head">Recent Visits</span>'
    '<button type="button" class="wb-btn wb-btn-sm" data-bp-clear-history hidden data-i18n="bp_hist_clear">Clear history</button></div><div id="bp-hist-list" class="bp-pop-list"></div></div>'
    "</div>"
    '<div id="bp-vault-popover" popover="auto" class="rail-popover bp-vault-pop" aria-label="Local Login Vault">'
    '<div class="bp-pop-sec"><div class="flex items-center justify-between gap-2"><span class="bp-pop-head">Local Password Vault (0600)</span><button id="bp-v-add-toggle" type="button" aria-pressed="false" class="wb-btn wb-btn-sm">+ Save Login</button></div>'
    '<search><input id="bp-v-search" type="search" aria-label="Filter saved logins" placeholder="Filter sites or users…" class="prov-search-inp"/></search>'
    '<form id="bp-v-form" hidden class="flex flex-col gap-1.5 pt-1">'
    '<input id="bp-v-label" type="text" required maxlength="100" aria-label="Login label" placeholder="Label (e.g. Local Admin)" class="fg-inp"/>'
    '<input id="bp-v-origin" type="text" required maxlength="320" aria-label="Site origin" placeholder="http://127.0.0.1:3000" class="fg-inp font-mono"/>'
    '<input id="bp-v-user" type="text" autocomplete="off" autocorrect="off" autocapitalize="none" spellcheck="false" maxlength="200" aria-label="Username or email" placeholder="Username / email" class="fg-inp font-mono"/>'
    '<div class="relative flex items-center"><input id="bp-v-pass" type="password" autocomplete="off" spellcheck="false" maxlength="400" aria-label="Password" placeholder="Password" class="fg-inp font-mono w-full"/><button id="bp-v-pass-eye" type="button" aria-pressed="false" aria-label="Show password" class="key-eye-btn"></button></div>'
    '<div class="flex justify-end gap-1.5"><button id="bp-v-cancel" type="button" class="wb-btn wb-btn-sm">Cancel</button><button type="submit" class="wb-btn wb-btn-sm wb-btn-primary">Save</button></div></form>'
    '<div id="bp-v-list" class="bp-pop-list" style="max-height:17rem;overflow-y:auto"></div></div>'
    "</div>"
    '<div class="bp-addr-bar">'
    '<div class="bp-nav-btns">'
    f'<button id="bp-back-btn" type="button" aria-label="Browser back" title="Back" class="wb-icon-btn bp-nav-btn">{_BP_BACK}</button>'
    f'<button id="bp-fwd-btn" type="button" aria-label="Browser forward" title="Forward" class="wb-icon-btn bp-nav-btn">{_BP_FWD}</button>'
    f'<button id="bp-reload-btn" type="button" aria-label="Reload page" title="Reload" class="wb-icon-btn bp-nav-btn">{_BP_RELOAD}</button>'
    "</div>"
    '<form id="bp-nav-form" class="bp-omnibox">'
    f'<span class="bp-omni-ico">{_BP_GLOBE}</span>'
    '<span id="bp-private-badge" hidden class="bp-priv-pill">Private</span>'
    '<input id="bp-url-inp" type="text" maxlength="500" autocomplete="off" spellcheck="false" aria-label="Search or enter a URL" data-i18n-placeholder="bp_url_ph" placeholder="Search or enter a URL…" class="bp-omni-inp"/>'
    f'<button id="bp-vault-btn" type="button" popovertarget="bp-vault-popover" aria-expanded="false" aria-label="Local Password Vault and Autofill" title="Saved Logins &amp; Autofill" class="bp-omni-act">{_BP_KEY}</button>'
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
    '<div class="bp-history-heading"><span class="bp-launch-label" data-i18n="bp_hist_head">Recent Visits</span>'
    '<button type="button" class="wb-btn wb-btn-sm" data-bp-clear-history hidden data-i18n="bp_hist_clear">Clear history</button></div>'
    '<div id="bp-home-hist" class="bp-launch-list"></div>'
    "</div>"
    '<p id="bp-launch-note" class="bp-launch-note" data-i18n="bp_iso_badge">Dedicated REALM Profile · Keeps your site cookies separate from Safari/Chrome · Ask Copilot or Chat to drive this browser</p>'
    '<p id="bp-private-note" hidden class="bp-launch-note bp-priv-note">Private Tab · Isolated in-memory cookies &amp; storage · Cleared when closed · Test logged-out or second-user sessions alongside normal tabs</p>'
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
