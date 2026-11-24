"""Single-bar Bottom Panel Terminal markup: inline header actions + full-height xterm.js stage."""

TERMINAL_BAR_ACTIONS_HTML: str = (
    '<div id="bp-term-actions" class="term-inline-acts">'
    '<select id="term-session-select" aria-label="Terminal session" class="term-ses-select"></select>'
    '<button id="term-new-btn" type="button" class="wb-icon-btn term-hdr-btn" title="New terminal" aria-label="New terminal" data-i18n-title="term_new" data-i18n-aria-label="term_new">+</button>'
    '<button id="term-close-btn" type="button" class="wb-icon-btn term-hdr-btn" title="Close terminal" aria-label="Close terminal">'
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M3 6h18M8 6V4h8v2m-7 4v7m6-7v7M5 6l1 14a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2l1-14"/></svg></button>'
    '<button id="term-theme-btn" type="button" class="wb-icon-btn term-hdr-btn" aria-pressed="true" title="Terminal follows active theme (click for neutral classic)" aria-label="Sync terminal with active theme">'
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 2.7a9.3 9.3 0 1 0 0 18.6 2.1 2.1 0 0 0 2.1-2.1c0-.5-.2-1-.5-1.4-.3-.4-.5-.9-.5-1.4a2.1 2.1 0 0 1 2.1-2.1h2.4a3.7 3.7 0 0 0 3.7-3.7C21.3 6 17.1 2.7 12 2.7Z"/>'
    '<circle cx="7.5" cy="11.5" r="1"/><circle cx="10.5" cy="7.5" r="1"/><circle cx="15.5" cy="8.5" r="1"/></svg></button>'
    '<button id="term-clear-btn" type="button" class="wb-btn wb-btn-sm term-hdr-pill" data-i18n="term_clear">Clear</button>'
    '<button id="term-copilot-btn" type="button" class="wb-btn wb-btn-sm term-hdr-pill" data-i18n-title="term_copilot_t" title="Send terminal output to Copilot">✦ <span data-i18n="md_copilot_btn">Copilot</span></button>'
    '<span class="bp-bar-sep" aria-hidden="true"></span>'
    "</div>"
)

TERMINAL_PANE_HTML: str = (
    '<div id="bottom-terminal-pane" hidden class="term-pane" role="region" aria-label="Integrated Terminal" data-i18n-aria-label="term_tab">'
    '<div id="term-stage" class="term-stage">'
    '<div id="term-empty" hidden class="term-empty">'
    '<span class="text-xs text-[#A0B0C8]">No active terminal session.</span>'
    '<button id="term-empty-new-btn" type="button" class="wb-btn wb-btn-sm wb-btn-primary" data-i18n="term_new">+ New terminal</button>'
    "</div></div>"
    "</div>"
)
