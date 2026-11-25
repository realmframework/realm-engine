"""Modular Settings panels for Desktop Presence, Mobile Companion, Offline Voice & Dual-Speed."""

DESKTOP_APP_PANEL: str = r"""    <div class="flex flex-col gap-3 text-sm">
      <div class="flex items-center justify-between gap-2">
        <span data-i18n="desk_bg_head" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Background Presence (Desktop App)</span>
        <span id="desk-bg-status" role="status" class="text-2xs font-mono text-[#4BB8E8]"></span>
      </div>
      <p data-i18n="desk_bg_sub" class="text-xs text-[#A0B0C8]">Keep Scheduled Routines, Briefings, and local Apple Shortcuts webhooks alive even when you close the window.</p>
      <label for="cfg-tray-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none">
        <span><span data-i18n="desk_tray_lbl" class="block text-sm font-medium text-[#EEF2F8]">Keep running quietly in Menu Bar / System Tray</span><span data-i18n="desk_tray_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Closing the window hides it to your Menu Bar instead of stopping background routines.</span></span>
        <input id="cfg-tray-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <label for="cfg-login-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none">
        <span><span data-i18n="desk_login_lbl" class="block text-sm font-medium text-[#EEF2F8]">Launch REALM Engine at Login</span><span data-i18n="desk_login_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Starts automatically when you sign into your computer so morning routines never miss a beat.</span></span>
        <input id="cfg-login-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <label for="cfg-shortcuts-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none">
        <span><span data-i18n="hr_kbd_lbl" class="block text-sm font-medium text-[#EEF2F8]">Enable Global Keyboard Shortcuts</span><span data-i18n="hr_kbd_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Turn off to avoid shortcut collisions and use clickable buttons only (Copy, Paste &amp; Esc always stay active).</span></span>
        <input id="cfg-shortcuts-toggle" type="checkbox" switch role="switch" checked class="shrink-0" />
      </label>
      <div class="flex flex-col gap-2.5 pt-4 mt-1 border-t border-[rgba(238,242,248,0.08)]">
        <div class="flex items-center justify-between gap-2 flex-wrap">
          <span data-i18n="mem_hb_head" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Automatic Check-In Settings</span>
          <div class="flex items-center gap-2"><span id="mem-hb-last" class="text-2xs font-mono text-[#738196]"></span><button id="mem-run-hb-btn" type="button" data-i18n="mem_run_hb" class="wb-btn wb-btn-sm">Run Check Now</button></div>
        </div>
        <p data-i18n="mem_brf_sub" class="text-xs text-[#A0B0C8] m-0">Quiet zero-token background checks for Work Board deadlines and daily memory curation — posts updates to Profile &amp; Memory only when something matters.</p>
        <div class="mem-hb-grid">
          <label class="mem-switch-row"><span data-i18n="mem_hb_en">Enable automatic checks</span><input id="mem-hb-enabled" type="checkbox" switch role="switch" checked/></label>
          <label class="mem-switch-row"><span data-i18n="mem_hb_work">Work Board deadlines</span><input id="mem-hb-work" type="checkbox" switch role="switch" checked/></label>
          <label class="mem-switch-row"><span data-i18n="mem_hb_curate">Scan notes for facts to remember</span><input id="mem-hb-curate" type="checkbox" switch role="switch" checked/></label>
          <label class="mem-switch-row"><span data-i18n="mem_hb_daily">Quiet daily check-in</span><input id="mem-hb-daily" type="checkbox" switch role="switch" checked/></label>
          <label class="mem-switch-row"><span data-i18n="mem_hb_int">Check interval</span>
          <select id="mem-hb-interval" class="mod-agent-sel"><option value="15">15 min</option><option value="30">30 min</option><option value="60" selected>60 min</option><option value="180">3 hours</option></select></label>
        </div>
      </div>
    </div>"""

COMPANION_PANEL: str = r"""    <div class="flex flex-col gap-3 text-sm">
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <span data-i18n="cmp_head" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Private Mobile Companion (LAN / Tailscale PWA)</span>
        <span id="cmp-settings-status" role="status" class="text-2xs font-mono text-[#4BB8E8]"></span>
      </div>
      <p data-i18n="cmp_sub" class="text-xs text-[#A0B0C8]">Off by default (strict 127.0.0.1). Scoped to Briefings, Capture, local Vault Search &amp; Social Drafts over HTTPS (Tailscale Serve or local TLS cert) with expiring HttpOnly Secure sessions.</p>
      <label for="cfg-companion-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none">
        <span data-i18n="cmp_toggle" class="text-sm font-medium text-[#EEF2F8]">Enable Private HTTPS / Tailscale Companion</span>
        <input id="cfg-companion-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <div id="cmp-pair-panel" hidden class="rounded-xl bg-[#04060F] border border-[#4BB8E8]/35 p-4 flex items-center gap-4 flex-wrap">
        <div id="cmp-qr-box" class="shrink-0 rounded-lg overflow-hidden"></div>
        <div class="flex-1 min-w-[13rem] flex flex-col gap-2 text-xs">
          <p id="cmp-tls-notice" hidden class="text-xs text-amber-300 m-0"></p>
          <div><span data-i18n="cmp_url_lbl" class="block text-2xs text-[#738196]">Companion URL (HTTPS / Local Preview)</span><code id="cmp-lan-url" class="font-mono text-[#4BB8E8] break-all"></code></div>
          <div><span data-i18n="cmp_tok_lbl" class="block text-2xs text-[#738196]">One-Time Pairing Token</span><code id="cmp-lan-tok" class="font-mono text-[#EEF2F8] select-all break-all"></code></div>
          <div class="flex items-center gap-2 flex-wrap pt-1">
            <button id="cmp-rotate-btn" type="button" data-i18n="cmp_rotate" class="wb-btn wb-btn-sm">Rotate &amp; Revoke Devices</button>
            <a id="cmp-open-link" href="/companion" target="_blank" rel="noopener noreferrer" data-i18n="cmp_open" class="wb-btn wb-btn-sm">Open Companion Preview</a>
          </div>
        </div>
      </div>
    </div>"""

DESKTOP_PRESENCE_PANEL: str = DESKTOP_APP_PANEL + COMPANION_PANEL

OFFLINE_VOICE_PANEL: str = r"""    <div class="flex flex-col gap-2 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 text-xs">
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <span data-i18n="stt_panel_head" class="text-sm font-medium text-[#EEF2F8]">Offline Voice Dictation (Local Whisper)</span>
        <span id="stt-engine-badge" class="ch-badge">Checking…</span>
      </div>
      <p id="stt-panel-note" data-i18n="stt_panel_desc" class="text-[#A0B0C8] m-0">When local whisper-cpp, mlx_whisper, or whisper CLI is installed, the prompt microphone and audio uploads work 100% offline even with Local-Only Lock ON.</p>
      <div id="stt-install-row" hidden class="flex items-center gap-2 flex-wrap pt-1">
        <code id="stt-install-cmd" class="text-2xs font-mono text-[#4BB8E8] break-all flex-1"></code>
        <button id="stt-copy-hint-btn" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm shrink-0">Copy</button>
      </div>
    </div>"""

DUAL_SPEED_PANEL: str = r"""    <div class="flex flex-col gap-2.5 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 text-xs">
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <span data-i18n="hr_util_head" class="text-sm font-medium text-[#EEF2F8]">Dual-Speed Utility Model (Optional)</span>
        <span id="hr-util-status" role="status" class="text-2xs font-mono text-[#4BB8E8]"></span>
      </div>
      <p data-i18n="hr_util_desc" class="text-[#A0B0C8] m-0">Route mechanical workspace tool tasks (compaction &amp; read-only research) to a fast local model while keeping your primary model for planning and edits.</p>
      <div class="flex items-center gap-2 flex-wrap">
        <select id="cfg-util-provider" aria-label="Fast utility provider" class="fg-inp" style="width:auto;min-width:9.5rem">
          <option value="" data-i18n="hr_util_same">Follow primary model</option>
          <option value="builtin">Built-in Private AI</option>
          <option value="ollama">Ollama Local</option>
          <option value="custom">Custom / Gateway</option>
        </select>
        <input id="cfg-util-model" type="text" maxlength="120" aria-label="Fast utility model name" placeholder="e.g. compact-qwen35-4b or qwen3:4b" class="fg-inp flex-1 min-w-[10rem] font-mono"/>
        <button id="cfg-util-save-btn" type="button" data-i18n="save" class="wb-btn wb-btn-sm shrink-0">Save</button>
      </div>
    </div>"""
