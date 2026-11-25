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
    '<button id="term-snippets-btn" type="button" popovertarget="term-snippets-popover" aria-expanded="false" class="wb-btn wb-btn-sm term-hdr-pill" title="Saved terminal command bookmarks (click to insert into prompt)">'
    '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>'
    '<span>Commands</span></button>'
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
    '<div id="term-snippets-popover" popover="auto" class="rail-popover ts-popover" aria-label="Terminal Command Bookmarks">'
    '<div class="flex items-center justify-between gap-2"><span class="bp-pop-head">Terminal Command Bookmarks</span>'
    '<div class="flex items-center gap-1.5"><button id="ts-open-apilab" type="button" class="wb-btn wb-btn-sm">API Lab</button><button id="ts-add-toggle" type="button" aria-pressed="false" class="wb-btn wb-btn-sm wb-btn-primary">+ Save Command</button></div></div>'
    '<search><input id="ts-search" type="search" aria-label="Filter saved terminal commands" placeholder="Filter commands… (click Insert to paste into terminal)" class="prov-search-inp"/></search>'
    '<div id="ts-cat-bar" role="group" aria-label="Command categories" class="prov-filter-row">'
    '<button type="button" data-ts-cat="all" aria-pressed="true" class="prov-filter-btn">All</button>'
    '<button type="button" data-ts-cat="API" aria-pressed="false" class="prov-filter-btn">API</button>'
    '<button type="button" data-ts-cat="Dev" aria-pressed="false" class="prov-filter-btn">Dev</button>'
    '<button type="button" data-ts-cat="Git" aria-pressed="false" class="prov-filter-btn">Git</button>'
    '<button type="button" data-ts-cat="Docker" aria-pressed="false" class="prov-filter-btn">Docker</button>'
    '<button type="button" data-ts-cat="Tests" aria-pressed="false" class="prov-filter-btn">Tests</button></div>'
    '<form id="ts-form" hidden class="flex flex-col gap-1.5 rounded-xl border border-white/10 bg-[#04060F] p-2.5">'
    '<input id="ts-id" type="hidden"/>'
    '<div class="fg-grid-2"><input id="ts-title" type="text" required maxlength="100" aria-label="Command title" placeholder="Title (e.g. Zutritt Rein Test)" class="fg-inp"/>'
    '<input id="ts-cat" type="text" maxlength="40" aria-label="Command category" value="API" placeholder="Category (API, Dev, Git…)" class="fg-inp"/></div>'
    '<textarea id="ts-cmd" rows="3" required maxlength="4000" aria-label="Shell command" placeholder="curl -sS -H \'X-Geraet-Schluessel: g-...\' -d \'{\"ausweisNr\":\"{{ausweisNr}}\"}\' http://127.0.0.1:3000/api/zutritt" class="al-code-ta" style="min-height:4.2rem"></textarea>'
    '<div class="flex items-center justify-between gap-2"><span class="text-2xs text-[#738196]">Tip: use <code class="font-mono text-[#4BB8E8]">{{var}}</code> for quick fill-in values.</span>'
    '<div class="flex items-center gap-1.5"><button id="ts-cancel" type="button" class="wb-btn wb-btn-sm">Cancel</button><button type="submit" class="wb-btn wb-btn-sm wb-btn-primary">Save</button></div></div></form>'
    '<div id="ts-vars-box" hidden class="flex flex-col gap-2 rounded-xl border border-[#4BB8E8]/40 bg-[#04060F] p-2.5">'
    '<span id="ts-vars-title" class="text-xs font-semibold text-[#EEF2F8]">Fill placeholders</span>'
    '<div id="ts-vars-inputs" class="flex flex-col gap-1.5"></div>'
    '<div class="flex justify-end gap-1.5"><button id="ts-vars-cancel" type="button" class="wb-btn wb-btn-sm">Cancel</button><button id="ts-vars-insert" type="button" class="wb-btn wb-btn-sm">Insert ↵</button><button id="ts-vars-run" type="button" class="wb-btn wb-btn-sm wb-btn-primary">▶ Run</button></div></div>'
    '<div id="ts-list" class="ts-list"></div></div>'
    "</div>"
)
