"""Modular Settings panels for Desktop Background Presence (Tray/Login), Offline Voice & Companion."""

DESKTOP_PRESENCE_PANEL: str = r"""    <div class="flex flex-col gap-2.5 pt-3 border-t border-[rgba(238,242,248,0.08)] text-sm">
      <div class="flex items-center justify-between gap-2">
        <span data-i18n="desk_bg_head" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Background Presence (Desktop App)</span>
        <span id="desk-bg-status" role="status" class="text-2xs font-mono text-[#4BB8E8]"></span>
      </div>
      <p data-i18n="desk_bg_sub" class="text-xs text-[#A0B0C8]">Keep Scheduled Routines, Briefings, and local Apple Shortcuts webhooks alive even when you close the window.</p>
      <label for="cfg-tray-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-3.5 py-2.5 cursor-pointer select-none">
        <span><span data-i18n="desk_tray_lbl" class="block text-sm font-medium text-[#EEF2F8]">Keep running quietly in Menu Bar / System Tray</span><span data-i18n="desk_tray_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Closing the window hides it to your Menu Bar instead of stopping background routines.</span></span>
        <input id="cfg-tray-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <label for="cfg-login-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-3.5 py-2.5 cursor-pointer select-none">
        <span><span data-i18n="desk_login_lbl" class="block text-sm font-medium text-[#EEF2F8]">Launch REALM Engine at Login</span><span data-i18n="desk_login_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Starts automatically when you sign into your computer so morning routines never miss a beat.</span></span>
        <input id="cfg-login-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
    </div>"""

OFFLINE_VOICE_PANEL: str = r"""    <div class="flex flex-col gap-1.5 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-3.5 py-2.5 mt-1 text-xs">
      <div class="flex items-center justify-between gap-2 flex-wrap">
        <span data-i18n="stt_panel_head" class="font-medium text-[#EEF2F8]">Offline Voice Dictation (Local Whisper)</span>
        <span id="stt-engine-badge" class="ch-badge">Checking…</span>
      </div>
      <p id="stt-panel-note" data-i18n="stt_panel_desc" class="text-[#A0B0C8] m-0">When local whisper-cpp, mlx_whisper, or whisper CLI is installed, the prompt microphone and audio uploads work 100% offline even with Local-Only Lock ON.</p>
      <div id="stt-install-row" hidden class="flex items-center gap-2 flex-wrap pt-1">
        <code id="stt-install-cmd" class="text-2xs font-mono text-[#4BB8E8] break-all flex-1"></code>
        <button id="stt-copy-hint-btn" type="button" data-i18n="copy_btn" class="wb-btn wb-btn-sm shrink-0">Copy</button>
      </div>
    </div>"""
