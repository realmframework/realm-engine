"""Split Settings field blocks keeping settings_template.py well under the 150-line ceiling."""

from features.ui.experience_template import CUSTOM_ENDPOINT_HTML
from features.ui.local_ai_template import BUILTIN_AI_SETTINGS_PANEL

AI_PROVIDERS_FIELDS: str = (
    r"""    <div class="flex flex-col gap-3.5 text-sm">
      <div id="policy-ai-banner" hidden role="status" class="rounded-lg bg-[#4BB8E8]/10 border border-[#4BB8E8]/35 px-3 py-2 text-xs text-[#EEF2F8]"></div>
      <div class="ai-active-strip">
        <div class="flex items-center gap-2.5 flex-1 min-w-0 flex-wrap">
          <label for="settings-model" data-i18n="active_model" class="text-xs uppercase tracking-wider text-[#738196] font-mono shrink-0">Active Chat Model</label>
          <select id="settings-model" aria-label="Active AI Model" class="flex-1 min-w-[12rem] bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] px-3 py-1.5 rounded-lg text-sm text-[#EEF2F8] outline-none cursor-pointer"></select>
        </div>
        <div class="flex items-center gap-2 shrink-0 flex-wrap">
          <button id="model-refresh" type="button" title="Refresh models" aria-label="Refresh models" data-i18n-title="aria_refresh_models" data-i18n-aria-label="aria_refresh_models" class="bg-[#0B1020] border border-[rgba(238,242,248,0.12)] hover:border-[#4BB8E8] px-2.5 py-1.5 rounded-lg text-xs text-[#A0B0C8] hover:text-[#EEF2F8] transition">↻ Refresh</button>
          <button id="toggle-cloud-access-btn" type="button" data-i18n="allow_cloud" class="px-2.5 py-1.5 rounded-lg bg-[#04060F] border border-[#4BB8E8]/40 text-xs font-medium text-[#4BB8E8] hover:bg-[#4BB8E8]/10 transition">Allow Cloud APIs</button>
        </div>
      </div>
      <div id="cloud-access-banner" role="status" class="rounded-lg bg-[#04060F] border border-[rgba(238,242,248,0.08)] px-3.5 py-2 text-xs text-[#A0B0C8]">Local-Only Lock is ON — click <strong class="text-[#EEF2F8]">Allow Cloud APIs</strong> to use paid API keys alongside Built-in Private AI &amp; Ollama.</div>
      <select id="provider" aria-label="AI Provider" class="visually-hidden"><option value="builtin">Built-in Private AI</option><option value="ollama" selected>Ollama Local</option><option value="custom">Custom / Gateway (OpenAI-Compatible)</option><option value="kimi">Kimi / Moonshot</option><option value="deepseek">DeepSeek</option><option value="openai">OpenAI</option><option value="gemini">Gemini</option><option value="anthropic">Anthropic</option><option value="xai">xAI</option><option value="mistral">Mistral</option></select>
      <div class="prov-directory">
        <aside class="prov-sidebar" aria-label="AI provider directory">
          <search><input id="prov-search-inp" type="search" autocomplete="off" spellcheck="false" aria-label="Filter AI providers" placeholder="Filter providers…" class="prov-search-inp"/></search>
          <div id="prov-filter-bar" role="group" aria-label="Filter providers by category" class="prov-filter-row"><button type="button" data-prov-filter="all" aria-pressed="true" class="prov-filter-btn">All</button><button type="button" data-prov-filter="ready" aria-pressed="false" class="prov-filter-btn">Ready</button><button type="button" data-prov-filter="local" aria-pressed="false" class="prov-filter-btn">Local</button><button type="button" data-prov-filter="cloud" aria-pressed="false" class="prov-filter-btn">Cloud</button></div>
          <div id="saved-keys-bar" role="group" aria-label="AI providers and saved keys" class="prov-list"></div>
        </aside>
        <div id="provider-detail-card" class="prov-detail-card">
          <div class="prov-detail-head"><div class="flex items-start gap-3 min-w-0"><span id="prov-detail-logo" class="prov-logo" aria-hidden="true"></span><div class="min-w-0"><div class="flex items-center gap-2 flex-wrap"><strong id="prov-detail-name" class="text-sm font-semibold text-[#EEF2F8]">Ollama (Local)</strong><span id="prov-detail-region" class="prov-region-pill">100% Local</span></div><p id="prov-detail-desc" class="text-xs text-[#A0B0C8] m-0 mt-0.5">Local Ollama server — chat, embeddings, Phonon TTS &amp; System One decisions.</p></div></div><button type="button" data-open-settings-tab="privacy" data-i18n="manage_local_policy" class="text-xs text-[#4BB8E8] hover:underline shrink-0">Privacy policy</button></div>
          <div id="settings-privacy-notice" role="status" data-i18n="local_exec_notice" class="text-xs text-[#738196]">Local execution — data stays on this device</div>
          <div id="prov-builtin-wrap" hidden>"""
    + BUILTIN_AI_SETTINGS_PANEL
    + r"""</div>"""
    + CUSTOM_ENDPOINT_HTML
    + r"""
          <div id="settings-api-key-group" class="hidden flex-col gap-2">
            <div class="flex items-center justify-between gap-2"><label for="api-key" id="settings-api-key-label" data-i18n="api_key_lbl" class="text-xs font-medium text-[#A0B0C8]">API Key</label><a id="api-key-get-link" hidden href="#" target="_blank" rel="noopener noreferrer" data-i18n="key_get_link" class="text-xs text-[#4BB8E8] hover:underline">Get key ↗</a></div>
            <div id="api-key-connected-card" hidden class="rounded-xl bg-[#04060F] border border-[#38D399]/40 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
              <div class="flex flex-wrap items-center gap-2.5 min-w-0"><span id="api-key-badge-wrap" class="inline-flex items-center gap-1.5 text-xs font-semibold text-[#38D399]"><span id="api-key-status-dot" aria-hidden="true" class="w-2.5 h-2.5 rounded-full bg-[#38D399] shrink-0"></span><span id="api-key-connected-badge" data-i18n="key_connected">Connected</span></span><code id="api-key-mask" class="px-2.5 py-0.5 rounded-md bg-[#0B1020] border border-white/10 font-mono text-xs text-[#EEF2F8]">••••</code><span id="api-key-source-note" class="text-xs text-[#A0B0C8]">Stored locally</span></div>
              <div class="flex items-center gap-2 shrink-0 flex-wrap"><button id="test-api-key-btn" type="button" data-i18n="key_test_btn" class="px-3 py-1.5 rounded-lg bg-[#0B1020] border border-[#4BB8E8]/45 hover:border-[#4BB8E8] text-xs font-medium text-[#4BB8E8] transition">Test</button><button id="replace-api-key-btn" type="button" data-i18n="key_replace_btn" class="px-3 py-1.5 rounded-lg bg-[#0B1020] border border-[rgba(238,242,248,0.14)] hover:border-[#4BB8E8] text-xs font-medium text-[#EEF2F8] transition">Replace</button><button id="remove-api-key-btn" type="button" data-i18n="key_remove_btn" class="px-3 py-1.5 rounded-lg bg-[#0B1020] border border-[#EF4444]/40 hover:border-[#EF4444] text-xs font-medium text-[#FCA5A5] transition">Remove</button></div>
            </div>
            <div id="api-key-entry-row" class="flex items-center gap-2 flex-wrap sm:flex-nowrap">
              <div class="relative flex-1 min-w-[12rem] flex items-center"><input id="api-key" type="password" autocomplete="off" autocorrect="off" autocapitalize="none" spellcheck="false" placeholder="Paste your API key" data-i18n-placeholder="api_key_enter_ph" class="key-secret-input w-full bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] px-3 py-1.5 rounded-lg text-sm text-[#EEF2F8] placeholder:text-[#738196] outline-none" /><button id="toggle-api-key-visibility" type="button" aria-pressed="false" aria-label="Show API key" class="key-eye-btn"></button></div>
              <button id="save-api-key-btn" type="button" data-i18n="save_key" class="px-4 py-2 rounded-lg bg-[#4BB8E8] text-[#04060F] text-xs font-semibold hover:brightness-110 shrink-0 transition">Save Key</button>
              <button id="cancel-replace-key-btn" type="button" hidden data-i18n="cancel" class="px-3 py-2 rounded-lg bg-[#04060F] border border-[rgba(238,242,248,0.14)] text-xs font-medium text-[#A0B0C8] hover:text-[#EEF2F8] shrink-0 transition">Cancel</button>
            </div>
            <span id="api-key-status" role="status" class="text-xs text-[#A0B0C8]"></span>
          </div>
          <div class="flex flex-col gap-1.5 pt-2 border-t border-[rgba(238,242,248,0.08)]"><div class="flex items-center justify-between gap-2"><span class="text-xs font-medium text-[#A0B0C8]">Available models from this provider (click to activate)</span><button id="prov-models-refresh" type="button" class="text-2xs text-[#4BB8E8] hover:underline">↻ Reload</button></div><div id="provider-models-list" class="prov-model-chips"></div></div>
        </div>
      </div>
    </div>"""
)

VOICE_SETTINGS_FIELDS: str = r"""    <div class="flex flex-col gap-3 text-sm">
      <div data-i18n="voice_output_title" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Global Voice Output</div>
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 items-end">
        <label class="flex flex-col gap-1"><span data-i18n="speech_model" class="text-xs text-[#A0B0C8]">Speech Model</span><select id="tts-model" class="bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-2.5 py-1.5 text-sm text-[#EEF2F8] outline-none cursor-pointer"><option value="phonon:latest" data-i18n="tts_opt_local">Local Phonon (Ollama)</option><option value="phonon:40m-de" data-i18n="tts_opt_local_de">Local Phonon DE (Ollama)</option><option value="openai:tts-1" data-i18n="tts_opt_openai">OpenAI TTS (tts-1 — Alloy / Nova / Echo)</option><option value="elevenlabs:tts" data-i18n="tts_opt_eleven">ElevenLabs TTS</option><option value="disabled" data-i18n="tts_opt_off">Disabled (Hide Voice Controls)</option></select></label>
        <div class="flex flex-col gap-1"><label for="tts-voice" data-i18n="voice_lbl" class="text-xs text-[#A0B0C8]">Voice</label><div class="flex items-center gap-1.5"><select id="tts-voice" class="flex-1 min-w-0 bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-2.5 py-1.5 text-sm text-[#EEF2F8] outline-none cursor-pointer"><option value="default">default</option><option value="Zoey (US Female)">Zoey (US Female)</option><option value="Easton (US Male)">Easton (US Male)</option><option value="Freya (UK Female)">Freya (UK Female)</option><option value="Hugh (UK Male)">Hugh (UK Male)</option><option value="Hadley (US Female)">Hadley (US Female)</option><option value="Alfie">Alfie</option><option value="Bryony">Bryony</option><option value="Delia">Delia</option><option value="Edwin">Edwin</option><option value="Elodie-Rose">Elodie-Rose</option><option value="Everly">Everly</option><option value="Harper">Harper</option><option value="Imogen">Imogen</option><option value="Juniper">Juniper</option><option value="Lottie">Lottie</option><option value="Maeve">Maeve</option><option value="Micah">Micah</option><option value="Miles">Miles</option><option value="Pippa">Pippa</option><option value="Preston">Preston</option><option value="Russell">Russell</option><option value="Spencer">Spencer</option><option value="Teddy">Teddy</option><option value="Toby">Toby</option><option value="Trevor">Trevor</option></select><button id="tts-test-btn" type="button" data-i18n="test_voice_btn" title="Audition selected voice" class="px-3 py-2 rounded-lg bg-[#04060F] border border-[rgba(238,242,248,0.12)] hover:border-[#4BB8E8] text-xs font-medium text-[#4BB8E8] shrink-0 transition">▶ Test</button></div></div>
      </div>
      <div id="tts-api-key-group" class="hidden flex-col gap-1.5"><div class="flex items-center justify-between gap-2"><label for="tts-api-key" data-i18n="cloud_tts_key" class="text-xs text-[#A0B0C8]">Cloud TTS API Key (OpenAI / ElevenLabs)</label><span id="tts-key-status" role="status" class="text-xs text-[#38D399]"></span></div><div class="flex items-center gap-2"><div class="relative flex-1 flex items-center"><input id="tts-api-key" type="password" autocomplete="off" autocorrect="off" autocapitalize="none" spellcheck="false" placeholder="Paste API key" data-i18n-placeholder="api_key_enter_ph" class="key-secret-input w-full bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] px-3 py-1.5 rounded-lg text-sm text-[#EEF2F8] placeholder:text-[#738196] outline-none" /><button id="toggle-tts-key-visibility" type="button" aria-pressed="false" aria-label="Show API key" class="key-eye-btn"></button></div><button id="save-tts-key-btn" type="button" data-i18n="save_key" class="px-3.5 py-2 rounded-lg bg-[#4BB8E8] text-[#04060F] text-xs font-semibold hover:brightness-110 shrink-0 transition">Save Key</button></div></div>
      <form id="agent-voice-form" aria-labelledby="agent-voice-heading" class="flex flex-col gap-3 pt-4 border-t border-[rgba(238,242,248,0.08)]">
        <h3 id="agent-voice-heading" data-i18n="agent_voice_title" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Agent Voices</h3>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <label class="flex flex-col gap-1"><span data-i18n="agent_voice_agent" class="text-xs text-[#A0B0C8]">Agent</span><select id="agent-voice-agent" name="agent" disabled class="min-w-0 bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-2.5 py-1.5"></select></label>
          <label class="flex flex-col gap-1"><span data-i18n="speech_model" class="text-xs text-[#A0B0C8]">Speech Model</span><select id="agent-voice-model" name="model" disabled class="min-w-0 bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-2.5 py-1.5"></select></label>
        </div>
        <div id="agent-voice-picker" hidden>
          <label class="flex flex-col gap-1"><span data-i18n="voice_lbl" class="text-xs text-[#A0B0C8]">Voice</span><select id="agent-voice-voice" name="voice" disabled class="min-w-0 bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-2.5 py-1.5"></select></label>
        </div>
        <p id="agent-voice-cloud" data-i18n="agent_voice_cloud" class="text-xs text-amber-300" hidden>Cloud voices send spoken reply text to the selected provider and require its configured API key.</p>
        <div class="flex flex-wrap items-center gap-2">
          <button id="agent-voice-save" type="submit" data-i18n="agent_voice_save" class="wb-btn wb-btn-sm wb-btn-primary" disabled>Save agent voice</button>
          <button id="agent-voice-preview" type="button" data-i18n="agent_voice_preview" class="wb-btn wb-btn-sm" hidden disabled>Preview voice</button>
          <p id="agent-voice-status" role="status" class="text-xs text-[#A0B0C8]"></p>
        </div>
      </form>
      <label for="voice-autosend-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none mt-1">
        <span><span class="flex items-center gap-2"><span data-i18n="vc_autosend_title" class="text-sm font-medium text-[#EEF2F8]">Auto-Send After Speaking</span><span id="voice-autosend-badge" class="text-2xs font-mono text-[#38D399]">ON</span></span><span data-i18n="vc_autosend_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Automatically sends your voice command as soon as you pause speaking.</span></span>
        <input id="voice-autosend-toggle" type="checkbox" switch role="switch" checked class="shrink-0" />
      </label>
      <label for="voice-loop-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none mt-1">
        <span><span class="flex items-center gap-2"><span data-i18n="vl_title" class="text-sm font-medium text-[#EEF2F8]">Hands-Free Voice Loop</span><span id="voice-loop-badge" class="text-2xs font-mono text-[#738196]">OFF</span></span><span data-i18n="vl_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Speak → auto-send → agent speaks reply aloud → softly listens again. Or click the Waveform button in the prompt bar anytime for Live Voice Mode.</span></span>
        <input id="voice-loop-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <div class="flex items-center justify-end"><button id="lv-open-settings-btn" type="button" class="wb-btn wb-btn-sm wb-btn-primary">Open Live Voice Mode</button></div>
    </div>"""

LOCAL_API_FIELDS: str = r"""    <div class="flex flex-col gap-2.5 pt-4 border-t border-[rgba(238,242,248,0.08)] text-sm">
      <div class="flex items-center justify-between gap-2"><span data-i18n="lapi_title" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Local API &amp; MCP Bridge</span><span id="local-api-badge" class="text-2xs font-mono text-[#738196]">OFF</span></div>
      <label for="local-api-toggle" class="flex items-center justify-between gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] px-4 py-3 cursor-pointer select-none">
        <span><span data-i18n="lapi_enable" class="block text-sm font-medium text-[#EEF2F8]">Enable Local OpenAI-Compatible API (/v1)</span><span data-i18n="lapi_desc" class="block text-xs text-[#A0B0C8] mt-0.5">Query your REALM vaults &amp; agents from VS Code, Cursor, Raycast, or Apple Shortcuts on 127.0.0.1.</span></span>
        <input id="local-api-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <div id="local-api-info" hidden class="rounded-lg bg-[#04060F] border border-[#4BB8E8]/25 px-3.5 py-2.5 text-xs font-mono text-[#A0B0C8] flex flex-col gap-1">
        <span>Base URL: <span id="local-api-url">http://127.0.0.1:8000/v1</span> · Model: realm/saga</span>
        <span>CLI / MCP: realm-engine ask "…" · realm-engine mcp</span>
      </div>
    </div>"""

RAG_FIELDS: str = r"""    <div class="flex items-center justify-between gap-2 bg-[#04060F] border border-[rgba(238,242,248,0.08)] rounded-xl px-3.5 py-2.5">
      <span id="rag-engine-status-badge" role="status" class="text-xs font-mono text-[#4BB8E8]">● Fast Keyword Search Mode (No Embedding Model Needed)</span>
    </div>
    <label for="ask-tutor-toggle" class="flex items-center justify-between gap-3 bg-[#04060F] border border-[rgba(238,242,248,0.08)] rounded-xl px-4 py-3 cursor-pointer select-none"><span data-i18n="rag_tutor_toggle" class="text-sm text-[#EEF2F8]">Tutor Synthesis vs. Raw Search Only</span><input id="ask-tutor-toggle" type="checkbox" switch role="switch" checked class="shrink-0" /></label>
    <div class="flex flex-col gap-2">
      <span data-i18n="rag_retrieval_mode" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Retrieval Mode</span>
      <div role="group" aria-label="Retrieval Mode" class="grid grid-cols-3 gap-1.5 bg-[#04060F] p-1 rounded-xl border border-[rgba(238,242,248,0.10)]">
        <button type="button" data-retrieval-mode="hybrid" aria-pressed="true" data-i18n="rag_mode_hybrid" class="rag-mode-btn py-2 px-2 rounded-lg text-xs font-medium transition bg-[#4BB8E8] text-[#04060F]">Hybrid (RRF)</button>
        <button type="button" data-retrieval-mode="lexical" aria-pressed="false" data-i18n="rag_mode_lexical" class="rag-mode-btn py-2 px-2 rounded-lg text-xs font-medium transition text-[#A0B0C8] hover:text-[#EEF2F8]">Lexical (BM25)</button>
        <button type="button" data-retrieval-mode="vector" aria-pressed="false" data-i18n="rag_mode_vector" class="rag-mode-btn py-2 px-2 rounded-lg text-xs font-medium transition text-[#A0B0C8] hover:text-[#EEF2F8]">Vector (Cosine)</button>
      </div>
    </div>
    <div class="flex flex-col gap-1"><div class="flex items-center justify-between"><label for="rag-top-k" data-i18n="rag_top_k" class="text-xs text-[#A0B0C8]">Top-K Chunks</label><span id="rag-top-k-badge" class="text-xs font-mono text-[#4BB8E8]">Top 5 chunks</span></div><input id="rag-top-k" type="range" min="1" max="15" step="1" value="5" aria-valuetext="Top 5 chunks" class="rag-slider" /></div>
    <div class="flex flex-col gap-1"><div class="flex items-center justify-between"><label for="rag-rrf-k" data-i18n="rag_rrf_k" class="text-xs text-[#A0B0C8]">RRF Constant k</label><span id="rag-rrf-k-badge" class="text-xs font-mono text-[#4BB8E8]">k = 60</span></div><input id="rag-rrf-k" type="range" min="10" max="100" step="5" value="60" aria-valuetext="k = 60" class="rag-slider" /></div>
    <div class="flex flex-col gap-1"><div class="flex items-center justify-between"><label for="rag-temperature" data-i18n="rag_temp" class="text-xs text-[#A0B0C8]">Tutor Temperature</label><span id="rag-temperature-badge" class="text-xs font-mono text-[#4BB8E8]">0.2</span></div><input id="rag-temperature" type="range" min="0" max="1" step="0.1" value="0.2" aria-valuetext="0.2" class="rag-slider" /></div>
    <div class="pt-3 border-t border-[rgba(238,242,248,0.08)] flex justify-end"><button id="rag-reset-btn" type="button" data-i18n="rag_reset_btn" class="text-xs text-[#A0B0C8] hover:text-[#EEF2F8] border border-[rgba(238,242,248,0.12)] hover:border-[#4BB8E8]/50 px-3.5 py-1.5 rounded-xl transition">Reset Sliders to Default</button></div>
    <div class="flex flex-col gap-2 pt-3 border-t border-[rgba(238,242,248,0.08)] text-sm">
      <div class="flex items-center justify-between gap-2"><span data-i18n="eco_title" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Light Hardware / Eco Mode</span><span id="eco-mode-badge" class="text-2xs font-mono text-[#738196]">OFF</span></div>
      <label for="eco-mode-toggle" class="flex items-center justify-between gap-3 bg-[#04060F] border border-[rgba(238,242,248,0.08)] rounded-xl px-4 py-3 cursor-pointer select-none">
        <span class="flex flex-col gap-0.5"><span data-i18n="eco_enable" class="text-sm font-medium text-[#EEF2F8]">Auto Context Diet (Faster on 8 GB / CPU)</span><span data-i18n="eco_desc" class="text-xs text-[#A0B0C8]">Caps retrieval to top-3 crisp snippets, trims chat history to 2 turns, and keeps reasoning light.</span></span>
        <input id="eco-mode-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <p id="eco-mode-ram-hint" hidden class="text-xs text-amber-300 px-1"></p>
    </div>
    <div class="flex flex-col gap-2.5 pt-3 border-t border-[rgba(238,242,248,0.08)] text-sm">
      <div class="flex items-center justify-between gap-2"><span data-i18n="web_search_title" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Opt-In Web Search</span><span id="web-search-badge" class="text-2xs font-mono text-[#738196]">OFF</span></div>
      <label for="web-search-toggle" class="flex items-center justify-between gap-3 bg-[#04060F] border border-[rgba(238,242,248,0.08)] rounded-xl px-4 py-3 cursor-pointer select-none">
        <span class="flex flex-col gap-0.5"><span data-i18n="web_search_enable" class="text-sm font-medium text-[#EEF2F8]">Allow Web Search Toggle in Chat</span><span data-i18n="web_search_note" class="text-xs text-[#A0B0C8]">Shows the Globe toggle in the prompt bar so you can include live web results per message. Blocked while Local-Only Lock is ON.</span></span>
        <input id="web-search-toggle" type="checkbox" switch role="switch" class="shrink-0" />
      </label>
      <div id="web-search-lock-note" hidden data-i18n="web_search_lock_note" class="rounded-lg bg-[#04060F] border border-amber-400/25 px-3 py-2 text-xs text-amber-300">Strict Local-Only Lock is ON — unlock Cloud APIs in AI &amp; Models to enable Web Search.</div>
      <div id="web-search-options" class="flex flex-col gap-2">
        <label class="flex flex-col gap-1"><span data-i18n="web_search_provider_label" class="text-xs text-[#A0B0C8]">Search Engine</span><select id="web-search-provider" class="bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-3 py-1.5 text-sm text-[#EEF2F8] outline-none cursor-pointer"><option value="duckduckgo" data-i18n="ws_opt_ddg">DuckDuckGo (No API Key Needed)</option><option value="ollama" data-i18n="ws_opt_ollama">Ollama Web Search (Requires Ollama API Key)</option><option value="searxng" data-i18n="ws_opt_searx">Self-Hosted SearXNG URL</option></select></label>
        <div id="web-search-ollama-key-group" hidden class="flex flex-col gap-1.5"><label for="web-search-ollama-key" data-i18n="web_search_ollama_key" class="text-xs text-[#A0B0C8]">Ollama Web Search API Key</label><div class="flex items-center gap-2"><div class="relative flex-1 flex items-center"><input id="web-search-ollama-key" type="password" autocomplete="off" autocorrect="off" autocapitalize="none" spellcheck="false" placeholder="OLLAMA_API_KEY" class="key-secret-input w-full bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-3 py-1.5 text-sm text-[#EEF2F8] outline-none" /><button id="toggle-ollama-web-key-visibility" type="button" aria-pressed="false" aria-label="Show API key" class="key-eye-btn"></button></div><button id="save-ollama-web-key-btn" type="button" data-i18n="save_key" class="px-3.5 py-2 rounded-lg bg-[#4BB8E8] text-[#04060F] text-xs font-semibold hover:brightness-110 shrink-0 transition">Save Key</button></div><span id="ollama-web-key-status" role="status" class="text-xs text-[#A0B0C8]"></span></div>
        <div id="web-search-searxng-group" hidden class="flex flex-col gap-1"><label for="web-search-searxng-url" data-i18n="web_search_searxng_url" class="text-xs text-[#A0B0C8]">SearXNG Base URL</label><div class="flex items-center gap-2"><input id="web-search-searxng-url" type="url" placeholder="http://127.0.0.1:8080" class="flex-1 bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-3 py-1.5 text-sm font-mono text-[#EEF2F8] outline-none" /><button id="save-searxng-btn" type="button" data-i18n="save" class="px-3.5 py-2 rounded-lg bg-[#4BB8E8] text-[#04060F] text-xs font-semibold hover:brightness-110 shrink-0 transition">Save</button></div></div>
      </div>
    </div>"""

PIPELINE_HELP: str = """<details id="rag-pipeline-details" class="rounded-xl border border-white/10 p-4">
<summary data-i18n="rag_pipeline_title" class="cursor-pointer text-sm font-medium">How the RAG Pipeline Works</summary>
<ol class="mt-3 flex flex-col gap-3 text-sm text-[#A0B0C8] leading-relaxed">
<li><strong data-i18n="rag_p1" class="text-[#EEF2F8]">1. Local ingestion:</strong> <span data-i18n="rag_p1_d">Documents become Markdown sections with source metadata. Installed local embedding models add vectors.</span></li>
<li><strong data-i18n="rag_p2" class="text-[#EEF2F8]">2. Retrieval:</strong> <span data-i18n="rag_p2_d">The Decision Router chooses defaults. BM25 keyword search and vector similarity can be combined with Reciprocal Rank Fusion (RRF); the controls above override those defaults.</span></li>
<li><strong data-i18n="rag_p3" class="text-[#EEF2F8]">3. Grounded answers:</strong> <span data-i18n="rag_p3_d">Retrieved passages are escaped and marked as untrusted context. The chosen AI receives selected passages and recent chat history, subject to the local-only lock and cloud budget guard.</span></li>
<li><strong data-i18n="rag_p4" class="text-[#EEF2F8]">4. Review:</strong> <span data-i18n="rag_p4_d">Citations link back to the source. With no matching passages, the app refuses generation. Privacy audits measure patterns and retrieval diagnostics, not AI answer accuracy or legal compliance.</span></li>
</ol></details>"""
