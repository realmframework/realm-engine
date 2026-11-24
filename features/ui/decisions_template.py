"""Settings panel for System One Decision Models (TypeSafe Jev, OpenAI Luna, Gemini, Ollama)."""

DECISION_MODELS_PANEL: str = r"""    <div id="decision-models-panel" class="flex flex-col gap-3 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.10)] p-4 text-sm">
      <div class="flex items-start justify-between gap-2 flex-wrap">
        <div>
          <span class="text-xs uppercase tracking-wider text-[#738196] font-mono">Decision Models (System One · Workflows)</span>
          <p class="text-xs text-[#A0B0C8] m-0 mt-1">Purpose-built routing &amp; classification models (~150ms, zero output tokens) for Workflow Decision Gates — separate from chat models.</p>
        </div>
        <span id="dec-active-badge" class="ch-badge">Ollama · nimble</span>
      </div>
      <div id="dec-providers-grid" role="group" aria-label="Decision model providers" class="dec-grid"></div>
      <div id="dec-typesafe-key-box" hidden class="rounded-xl bg-[#0B1020] border border-white/10 px-3.5 py-3 flex flex-col gap-2">
        <div class="flex items-center justify-between gap-2">
          <label for="dec-typesafe-key" class="text-xs font-medium text-[#A0B0C8]">TypeSafe Jev API Key</label>
          <a href="https://typesafe.ai/" target="_blank" rel="noopener noreferrer" class="text-xs text-[#4BB8E8] hover:underline">Get key ↗</a>
        </div>
        <div id="dec-typesafe-connected" hidden class="flex items-center justify-between gap-2 flex-wrap text-xs">
          <span class="inline-flex items-center gap-2"><span class="w-2 h-2 rounded-full bg-[#38D399]"></span><strong class="text-[#38D399]">Connected</strong><code id="dec-typesafe-mask" class="px-2 py-0.5 rounded bg-[#04060F] border border-white/10 font-mono text-[#EEF2F8]">••••</code></span>
          <div class="flex items-center gap-1.5"><button id="dec-typesafe-replace-btn" type="button" class="wb-btn wb-btn-sm">Replace</button><button id="dec-typesafe-remove-btn" type="button" class="wb-btn wb-btn-sm wb-btn-danger">Remove</button></div>
        </div>
        <div id="dec-typesafe-entry" class="flex items-center gap-2 flex-wrap sm:flex-nowrap">
          <input id="dec-typesafe-key" type="password" autocomplete="off" spellcheck="false" placeholder="Paste TypeSafe API key…" class="flex-1 min-w-[11rem] bg-[#04060F] border border-white/15 focus:border-[#4BB8E8] px-3 py-1.5 rounded-lg text-xs text-[#EEF2F8] outline-none"/>
          <button id="dec-typesafe-save-btn" type="button" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] text-xs font-semibold hover:brightness-110 shrink-0">Save Key</button>
        </div>
      </div>
      <div id="dec-ollama-hint" hidden class="rounded-lg bg-[#0B1020] border border-white/10 px-3 py-2 flex items-center justify-between gap-2 text-xs">
        <span class="text-[#A0B0C8]">No local Ollama decision model detected yet. Install one offline: <code id="dec-ollama-cmd" class="font-mono text-[#4BB8E8]">ollama pull nimble</code></span>
        <button id="dec-copy-pull-btn" type="button" class="wb-btn wb-btn-sm shrink-0">Copy</button>
      </div>
      <div class="flex items-center gap-2 flex-wrap">
        <label for="dec-model-input" class="text-xs text-[#A0B0C8] shrink-0">Decision Model</label>
        <input id="dec-model-input" type="text" maxlength="120" value="nimble" placeholder="e.g. jev-latest, gpt-6-luna, gemini-decision-1, nimble" class="flex-1 min-w-[11rem] bg-[#04060F] border border-white/15 focus:border-[#4BB8E8] px-3 py-1.5 rounded-lg text-xs font-mono text-[#EEF2F8] outline-none"/>
        <button id="dec-save-btn" type="button" class="px-3.5 py-1.5 rounded-lg bg-[#4BB8E8] text-[#04060F] text-xs font-semibold hover:brightness-110 shrink-0">Save Default</button>
        <span id="dec-status" role="status" class="text-xs text-[#A0B0C8]"></span>
      </div>
      <details class="rounded-xl border border-white/10 px-3.5 py-2.5 text-xs">
        <summary class="cursor-pointer font-medium text-[#EEF2F8] select-none">Test Decision Playground</summary>
        <div class="flex flex-col gap-2 pt-2.5">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <select id="dec-test-kind" aria-label="Question type" class="bg-[#04060F] border border-white/15 rounded-lg px-2.5 py-1.5 text-xs text-[#EEF2F8]"><option value="choice">Choice (Route to category)</option><option value="yes_no">Yes / No (Predicate / Noul)</option><option value="score">Score (Rubric scale)</option></select>
            <input id="dec-test-options" type="text" aria-label="Decision options or rubric levels" value="billing, technical, sales" placeholder="Comma-separated choices or levels" class="bg-[#04060F] border border-white/15 rounded-lg px-2.5 py-1.5 text-xs font-mono text-[#EEF2F8]"/>
          </div>
          <input id="dec-test-instr" type="text" aria-label="Decision question instructions" value="Which team should handle this message?" placeholder="Decision question / instructions" class="bg-[#04060F] border border-white/15 rounded-lg px-2.5 py-1.5 text-xs text-[#EEF2F8]"/>
          <textarea id="dec-test-state" rows="2" aria-label="Sample text to evaluate" placeholder="Sample text to evaluate…" class="bg-[#04060F] border border-white/15 rounded-lg px-2.5 py-1.5 text-xs text-[#EEF2F8]">Our checkout API has been returning HTTP 500 errors for 20 minutes.</textarea>
          <div class="flex items-center justify-between gap-2"><span class="text-2xs text-[#738196]">Uses your selected Decision Model above — same engine used by Workflow Decision Gates.</span><button id="dec-test-run-btn" type="button" class="wb-btn wb-btn-sm wb-btn-primary shrink-0">Run Test</button></div>
          <div id="dec-test-result" hidden class="dec-result-box"></div>
        </div>
      </details>
    </div>"""
