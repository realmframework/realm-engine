"""Calm, human-readable 4-tab Quick Guide modal (discoverable via ? icon, ⌘/, /help, or Settings)."""

GUIDE_STYLES_CSS: str = r"""<style>
#guide-modal { inline-size: min(46rem, calc(100vw - 2rem)); max-block-size: 86vh; overflow: hidden; }
#guide-modal[open] { display: flex; flex-direction: column; }
#guide-modal:modal { overscroll-behavior: contain; }
#guide-modal::backdrop { overflow: hidden; overscroll-behavior: contain; }
#guide-tabs { display: flex; align-items: center; gap: 0.35rem; flex-wrap: nowrap; overflow-x: auto; border-bottom: 1px solid var(--border-subtle); scrollbar-width: none; scroll-snap-type: inline proximity; }
#guide-tabs::-webkit-scrollbar { display: none; }
#guide-tabs [role="tab"] { position: relative; flex: none; scroll-snap-align: start; padding: 0.55rem 0.85rem; border: 0; border-radius: 0.5rem 0.5rem 0 0; background: transparent; color: var(--text-muted); font-size: calc(0.88rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; white-space: nowrap; transition: color 0.14s ease, background-color 0.14s ease; }
#guide-tabs [role="tab"]:hover { color: var(--text); background: var(--hover-tint); }
#guide-tabs [role="tab"][aria-selected="true"] { color: var(--accent); font-weight: 600; }
#guide-tabs [role="tab"][aria-selected="true"]::after { content: ""; position: absolute; inset: auto 0.45rem 0; border-block-end: 2px solid currentColor; }
#guide-modal-body { flex: 1 1 auto; min-block-size: 14rem; max-block-size: 56vh; overflow-y: auto; overscroll-behavior: contain; display: block; padding-inline-end: 0.25rem; }
.guide-panel { padding: 0; border: 0; margin: 0; background: transparent; }
.guide-stack { display: flex; flex-direction: column; gap: 0.85rem; padding-block: 0.5rem 0.25rem; }
.guide-card { border-radius: 0.95rem; background: var(--background); border: 1px solid var(--border-subtle); padding: 1rem 1.15rem; display: flex; flex-direction: column; gap: 0.55rem; }
.guide-card-title { font-size: calc(1rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.guide-row { display: flex; align-items: baseline; justify-content: flex-start; gap: 1rem; font-size: calc(0.9375rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.55; }
.guide-kbd { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.875rem * var(--ui-scale, 1)); padding: 0.15rem 0.55rem; min-inline-size: 7.75rem; text-align: center; border-radius: 0.4rem; border: 1px solid var(--border); background: var(--surface-raised); color: var(--accent); white-space: nowrap; flex-shrink: 0; }
.guide-note { font-size: calc(0.9375rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.6; margin: 0; }
.guide-footer { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; border-top: 1px solid var(--border-subtle); padding-block-start: 0.85rem; }
.guide-jump-btn { padding: 0.45rem 0.85rem; border-radius: 0.7rem; border: 1px solid var(--border); background: var(--background); color: var(--text-muted); font-size: calc(0.875rem * var(--ui-scale, 1)); cursor: pointer; transition: border-color 140ms ease, color 140ms ease; }
.guide-jump-btn:hover { border-color: var(--accent); color: var(--text); }
</style>"""

GUIDE_MODAL_HTML: str = r"""<dialog id="guide-modal" closedby="any" aria-labelledby="guide-modal-title" class="m-auto rounded-2xl bg-[#0B1020] text-[#EEF2F8] border border-white/15 p-6 shadow-2xl gap-3">
  <div class="flex items-center justify-between gap-3 shrink-0">
    <div>
      <h2 id="guide-modal-title" data-i18n="guide_title" class="text-lg font-semibold text-[#EEF2F8]">Quick Guide</h2>
      <p data-i18n="guide_sub" class="text-sm text-[#A0B0C8] mt-0.5">Everything you can do across Chat, Library, Terminal, 12 Opt-In Studios, and Privacy.</p>
    </div>
    <button id="close-guide-modal" type="button" autofocus aria-label="Close guide" data-i18n-aria-label="aria_close_dialog" class="h-8 w-8 rounded-full text-[#738196] hover:text-[#EEF2F8] hover:bg-white/[0.06] flex items-center justify-center text-sm shrink-0">✕</button>
  </div>
  <div id="guide-tabs" role="tablist" focusgroup="tablist nomemory" aria-label="Guide sections" class="settings-tabs shrink-0">
    <button id="guide-tab-chat" type="button" role="tab" aria-selected="true" focusgroupstart tabindex="0" data-guide-tab="chat" data-i18n="gtab_chat">Chat &amp; Commands</button>
    <button id="guide-tab-library" type="button" role="tab" aria-selected="false" tabindex="-1" data-guide-tab="library" data-i18n="gtab_library">Library &amp; Capture</button>
    <button id="guide-tab-studios" type="button" role="tab" aria-selected="false" tabindex="-1" data-guide-tab="studios" data-i18n="gtab_studios">Studios &amp; Automation</button>
    <button id="guide-tab-privacy" type="button" role="tab" aria-selected="false" tabindex="-1" data-guide-tab="privacy" data-i18n="gtab_privacy">Privacy &amp; Shortcuts</button>
  </div>
  <div id="guide-modal-body">
    <section id="guide-panel-chat" role="tabpanel" aria-labelledby="guide-tab-chat" tabindex="0" class="guide-panel"><div class="guide-stack">
      <div class="guide-card">
        <h3 data-i18n="guide_slash_t" class="guide-card-title">Quick Commands ( / )</h3>
        <p data-i18n="guide_slash_intro" class="guide-note">Type / at the start of your message to choose a helpful mode or Answer Format:</p>
        <div class="guide-row"><code class="guide-kbd">/explain</code><span data-i18n="slash_explain_d">Explain clearly in plain language</span></div>
        <div class="guide-row"><code class="guide-kbd">/summarize</code><span data-i18n="slash_summarize_d">Key takeaways &amp; action items</span></div>
        <div class="guide-row"><code class="guide-kbd">/quiz</code><span data-i18n="slash_quiz_d">Socratic active-recall quiz with hints</span></div>
        <div class="guide-row"><code class="guide-kbd">/compare</code><span data-i18n="slash_compare_d">Side-by-side pros, cons &amp; trade-offs</span></div>
        <div class="guide-row"><code class="guide-kbd">/factcheck</code><span data-i18n="slash_factcheck_d">Verify claims &amp; flag assumptions</span></div>
        <div class="guide-row"><code class="guide-kbd">/translate</code><span data-i18n="slash_translate_d">Translate naturally while preserving tone</span></div>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_mention_t" class="guide-card-title">Ask Another Agent or REALM Class ( @ )</h3>
        <p data-i18n="guide_mention_d" class="guide-note">Type @ anywhere (for example @erika, @cleric, or @warrior) to bring another specialist into the same thread. Pin a preferred local or cloud model per agent in Agents.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_copilot_t" class="guide-card-title">Right Sidebar Copilot</h3>
        <p data-i18n="guide_copilot_d" class="guide-note">Click the top-right sidebar button to open Copilot beside any document, code file, board, or workflow. Attach files with #file, review inline diffs, or open Copilot options (sliders icon) for Workspace File Tools, Auto-Verify, Lifecycle Hooks, Turn Rewind &amp; Git Worktrees.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_chat_t" class="guide-card-title">Attachments, Offline Voice &amp; Answer Actions</h3>
        <p data-i18n="guide_chat_attach" class="guide-note">Click + to attach temporary files, or use the microphone with local Whisper for 100% offline dictation even when Local-Only Lock is ON. Click ··· under any reply for Second Opinion, Answer Formats, or PDF export.</p>
      </div>
    </div></section>
    <section id="guide-panel-library" role="tabpanel" aria-labelledby="guide-tab-library" hidden="until-found" class="guide-panel"><div class="guide-stack">
      <div class="guide-card">
        <h3 data-i18n="guide_files_t" class="guide-card-title">45+ Formats, Linked Folders, OCR &amp; Audio Notes</h3>
        <p data-i18n="guide_files_d" class="guide-note">Drop PDFs (scanned PDFs auto-rescue via local OCR), Word, Excel, PowerPoint, source code, photos/receipts (.png/.jpg), or voice memos (.m4a/.mp3/.wav) into your Library — or choose Link Local Folder… to index folders in place without copying.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_lib_t" class="guide-card-title">Reading, Code Editor &amp; 2D Graph View</h3>
        <p data-i18n="guide_lib_highlight" class="guide-note">Highlight any text while reading to explain, quote, or send to Copilot. Edit Markdown and code tabs with line numbers and ⌘S save, or explore topic clusters visually in Graph View.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_study_t" class="guide-card-title">Study Cards, Gap Scan &amp; Audio Briefings</h3>
        <p data-i18n="guide_lib_tools" class="guide-note">Enable Study &amp; Presentations to build spaced-repetition Study Cards (Socratic Quiz + Anki .tsv export), scan for documentation gaps, generate slide decks, or listen to offline Solo/Duo Audio Briefings.</p>
      </div>
    </div></section>
    <section id="guide-panel-studios" role="tabpanel" aria-labelledby="guide-tab-studios" hidden="until-found" class="guide-panel"><div class="guide-stack">
      <div class="guide-card">
        <h3 data-i18n="guide_mod_t" class="guide-card-title">12 Optional Studios &amp; Starter Packs</h3>
        <p data-i18n="guide_mod_d" class="guide-note">Open Modules Hub to apply 1-click Starter Packs (Everyday &amp; Study, Solo Creator, Builder &amp; Dev) or pick individual studios: Work OS (with external .ics feeds), Workflows, Study, AI Forge, Health, Requirements, SEO/AEO/GEO, Programming, Built-In Browser, Messaging Channels, Social Studio, and Solo Finance. Turning a studio off hides it without deleting data.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_auto_t" class="guide-card-title">Person Card, Living Memory &amp; Calendar Routines</h3>
        <p data-i18n="guide_auto_d" class="guide-note">Define yourself once in Living Memory → Person Card with per-agent visibility and a hard Local-Only cloud guard. Schedule any agent or workflow on real calendar times (e.g. Every Monday at 07:00) and review calm Approve &amp; Run handoff cards in Briefings.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_mob_t" class="guide-card-title">Menu Bar Presence &amp; Private Mobile Companion</h3>
        <p data-i18n="guide_mob_d" class="guide-note">In Settings → Desktop &amp; Shortcuts, keep REALM running quietly in your Menu Bar / System Tray so routines &amp; webhooks stay alive, or open Settings → Companion &amp; Backup to pair your phone over home Wi-Fi or Tailscale via a local QR code.</p>
      </div>
    </div></section>
    <section id="guide-panel-privacy" role="tabpanel" aria-labelledby="guide-tab-privacy" hidden="until-found" class="guide-panel"><div class="guide-stack">
      <div class="guide-card">
        <h3 data-i18n="guide_priv_t" class="guide-card-title">Private &amp; Local by Default + REALM Autonomy Tiers</h3>
        <p data-i18n="guide_priv_d" class="guide-note">Strict Local-Only Lock is ON by default so your files, Built-in Private AI, Ollama, Whisper voice, Health, and Solo Finance stay on your machine. REALM Tier 1–3 boundaries pause before external clicks, commits, or outbound messages. Review GDPR PII redaction, ZIP backups, and Audit Logs anytime in Settings.</p>
      </div>
      <div class="guide-card">
        <h3 data-i18n="guide_keys_t" class="guide-card-title">Useful Shortcuts (Optional)</h3>
        <p data-i18n="guide_keys_toggle_note" class="guide-note">Every feature has a clickable button. Prefer zero shortcut collisions? Turn off Global Keyboard Shortcuts in Settings → Desktop &amp; Shortcuts (Copy, Paste &amp; Esc always stay active).</p>
        <div class="guide-row"><code id="guide-kbd-search" class="guide-kbd">⌘K</code><span data-i18n="guide_k_search">Search documents, chats, modules &amp; actions</span></div>
        <div class="guide-row"><code id="guide-kbd-files" class="guide-kbd">⌘P</code><span data-i18n="guide_k_files">Quick open any Markdown or code file</span></div>
        <div class="guide-row"><code id="guide-kbd-copilot" class="guide-kbd">⌘J</code><span data-i18n="guide_k_copilot">Toggle Right Sidebar Copilot</span></div>
        <div class="guide-row"><code id="guide-kbd-inspector" class="guide-kbd">⌘I</code><span data-i18n="guide_k_inspector">Toggle Engine Inspector &amp; Retrieval X-Ray</span></div>
        <div class="guide-row"><code class="guide-kbd">Ctrl + `</code><span data-i18n="guide_k_terminal">Toggle Bottom Panel Terminal</span></div>
        <div class="guide-row"><code id="guide-kbd-save" class="guide-kbd">⌘S</code><span data-i18n="guide_k_save">Save active file tab</span></div>
        <div class="guide-row"><code class="guide-kbd">?</code><span data-i18n="guide_k_help">Open this Quick Guide anytime</span></div>
        <div class="guide-row"><code class="guide-kbd">Shift + Enter</code><span data-i18n="guide_k_newline">Add a new line in the prompt box</span></div>
        <div class="guide-row"><code class="guide-kbd">Esc</code><span data-i18n="guide_k_esc">Stop an answer or close a popup</span></div>
      </div>
    </div></section>
  </div>
  <div class="guide-footer shrink-0">
    <span data-i18n="guide_jump_lbl" class="text-xs text-[#738196]">Open:</span>
    <div class="flex items-center gap-2 flex-wrap">
      <button type="button" data-guide-jump="onboarding" data-i18n="setup_wizard" class="guide-jump-btn">Setup Wizard</button>
      <button type="button" data-guide-jump="modules" data-i18n="mod_hub_title" class="guide-jump-btn">Modules Hub</button>
      <button type="button" data-guide-jump="memory" data-i18n="guide_jump_mem" class="guide-jump-btn">Memory &amp; Routines</button>
      <button type="button" data-guide-jump="agents" data-i18n="agents_nav" class="guide-jump-btn">Agents</button>
      <button type="button" data-guide-jump="formats" data-i18n="formats_nav" class="guide-jump-btn">Answer Formats</button>
      <button type="button" data-guide-jump="settings" data-i18n="settings" class="guide-jump-btn">Settings</button>
    </div>
  </div>
</dialog>"""
