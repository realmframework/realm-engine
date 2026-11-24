"""Built-in basic Bottom Panel panes: Quick Notes Scratchpad & Live Activity Output."""

BASIC_BOTTOM_PANES_HTML: str = (
    '<div id="bottom-scratchpad-pane" hidden class="bp-basic-pane" role="region" aria-label="Quick Notes" data-i18n-aria-label="bp_notes_tab">'
    '<div class="bp-tool-bar">'
    '<span class="bp-tool-meta" id="bp-notes-status" data-i18n="bp_notes_hint">Auto-saved locally for this workspace</span>'
    '<div class="bp-tool-actions">'
    '<button id="bp-notes-chat-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="bp_notes_chat">Send to Chat</button>'
    '<button id="bp-notes-save-btn" type="button" class="wb-btn wb-btn-sm wb-btn-primary" data-i18n="bp_notes_save">Save to Library</button>'
    '<button id="bp-notes-copy-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="copy_btn">Copy</button>'
    '<button id="bp-notes-clear-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="term_clear">Clear</button>'
    "</div></div>"
    '<textarea id="bp-notes-ta" class="bp-notes-ta" spellcheck="true" aria-label="Quick notes scratchpad" '
    'placeholder="Jot down ideas, meeting snippets, drafts, or checklists while you work…" data-i18n-placeholder="bp_notes_ph"></textarea>'
    "</div>"
    '<div id="bottom-output-pane" hidden class="bp-basic-pane" role="region" aria-label="Workspace Output" data-i18n-aria-label="bp_output_tab">'
    '<div class="bp-tool-bar">'
    '<div id="bp-output-pills" class="bp-out-pills"></div>'
    '<div class="bp-tool-actions">'
    '<button id="bp-output-refresh-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="ft_refresh">Refresh</button>'
    '<button id="bp-output-clear-btn" type="button" class="wb-btn wb-btn-sm" data-i18n="term_clear">Clear</button>'
    "</div></div>"
    '<div id="bp-output-log" class="bp-out-log" role="log" aria-live="polite"></div>'
    "</div>"
)
