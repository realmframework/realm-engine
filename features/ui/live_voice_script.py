"""OpenAI-Style Live Voice Waveform Button (Chat + Copilot) & Real-Time Conversation Overlay."""

LIVE_VOICE_SCRIPT: str = r"""
let liveVoiceOpen = false, liveVoiceTarget = "main", liveVoiceMuted = false, liveVoiceState = "idle";
const LIVE_WAVE_SVG = "<svg aria-hidden='true' width='18' height='18' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.1' stroke-linecap='round'><path d='M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4'/></svg>";

function syncVoiceWaveButtons() {
  const mainBtn = document.getElementById("prompt-submit-btn");
  if (mainBtn && !activeController) {
    const hasInput = Boolean((queryEl && queryEl.value.trim()) || selectedTag || (typeof activeSlashRecipe !== "undefined" && activeSlashRecipe));
    if (hasInput) {
      mainBtn.dataset.voiceWave = "0";
      mainBtn.type = "submit";
      mainBtn.textContent = "↑";
      mainBtn.setAttribute("aria-label", t("submit_query"));
      mainBtn.title = t("submit_query");
      mainBtn.className = "w-9 h-9 rounded-full bg-[#4BB8E8] text-[#04060F] hover:brightness-110 active:scale-95 flex items-center justify-center text-base font-semibold shrink-0 transition";
    } else {
      mainBtn.dataset.voiceWave = "1";
      mainBtn.type = "button";
      mainBtn.innerHTML = LIVE_WAVE_SVG;
      mainBtn.setAttribute("aria-label", "Start Live Voice Conversation");
      mainBtn.title = "Start Live Voice Conversation";
      mainBtn.className = "is-voice-wave-btn w-9 h-9 rounded-full active:scale-95 flex items-center justify-center shrink-0 transition";
    }
  }
  const cpBtn = document.getElementById("cp-send-btn"), cpInp = document.getElementById("cp-input");
  if (cpBtn && !(typeof cpStreaming !== "undefined" && cpStreaming)) {
    const hasCp = Boolean(cpInp && cpInp.value.trim());
    if (hasCp) {
      cpBtn.dataset.voiceWave = "0";
      cpBtn.type = "submit";
      cpBtn.classList.remove("is-voice-wave-btn");
      cpBtn.textContent = "↑";
      cpBtn.setAttribute("aria-label", t("submit_query"));
      cpBtn.title = t("submit_query");
    } else {
      cpBtn.dataset.voiceWave = "1";
      cpBtn.type = "button";
      cpBtn.classList.add("is-voice-wave-btn");
      cpBtn.innerHTML = LIVE_WAVE_SVG;
      cpBtn.setAttribute("aria-label", "Live Voice with Copilot");
      cpBtn.title = "Live Voice with Copilot";
    }
  }
}

function setLiveVoiceState(state, caption) {
  liveVoiceState = state || "idle";
  const stEl = document.getElementById("lv-status"), capEl = document.getElementById("lv-transcript"), orb = document.getElementById("lv-orb"), ring = document.getElementById("lv-orb-ring");
  const labels = { listening: "Listening…", transcribing: "Transcribing…", thinking: "Thinking…", speaking: "Speaking…", muted: "Muted", idle: "Ready" };
  if (stEl) { stEl.textContent = labels[liveVoiceState] || liveVoiceState; }
  if (caption !== undefined && capEl) { capEl.textContent = String(caption || ""); }
  if (orb) {
    orb.classList.toggle("is-speaking", liveVoiceState === "speaking");
    orb.classList.toggle("is-thinking", liveVoiceState === "thinking" || liveVoiceState === "transcribing");
  }
  if (ring && liveVoiceState !== "listening") { ring.style.transform = "scale(1)"; ring.style.opacity = "0.35"; }
}

function updateLiveVoiceLevel(rms) {
  if (!liveVoiceOpen || liveVoiceState !== "listening") { return; }
  const ring = document.getElementById("lv-orb-ring"), orb = document.getElementById("lv-orb");
  const lvl = Math.min(1, Math.max(0, Number(rms || 0) * 6.5));
  if (ring) { ring.style.transform = "scale(" + (1 + lvl * 0.42).toFixed(2) + ")"; ring.style.opacity = (0.3 + lvl * 0.65).toFixed(2); }
  if (orb) { orb.style.transform = "scale(" + (1 + lvl * 0.1).toFixed(2) + ")"; }
}

function openLiveVoiceSession(target) {
  const modal = document.getElementById("live-voice-modal");
  if (!modal) { if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(target || "main"); } return; }
  liveVoiceTarget = target === "copilot" ? "copilot" : "main";
  liveVoiceOpen = true; liveVoiceMuted = false;
  const titleEl = document.getElementById("lv-agent-name"), muteBtn = document.getElementById("lv-mute-btn");
  const agName = liveVoiceTarget === "copilot"
    ? (((typeof cpSelectedAgent === "function" && cpSelectedAgent()) || {}).name || "Copilot")
    : (typeof activeAgentName === "function" ? activeAgentName() : "Saga");
  if (titleEl) { titleEl.textContent = agName + (liveVoiceTarget === "copilot" ? " · Copilot Voice" : " · Live Voice"); }
  if (muteBtn) { muteBtn.classList.remove("is-muted"); muteBtn.setAttribute("aria-pressed", "false"); }
  setLiveVoiceState("listening", "Speak naturally — I will listen, reply aloud, and stay ready.");
  if (!modal.open) { modal.showModal(); }
  if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
}

function closeLiveVoiceSession() {
  liveVoiceOpen = false; liveVoiceMuted = false;
  if (typeof voiceLoopRestartTimer !== "undefined") { clearTimeout(voiceLoopRestartTimer); }
  if (typeof stopVoiceCapture === "function") { stopVoiceCapture(true); }
  if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
  const modal = document.getElementById("live-voice-modal");
  if (modal && modal.open) { modal.close(); }
  syncVoiceWaveButtons();
}

function bindLiveVoiceUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const mainBtn = document.getElementById("prompt-submit-btn"), cpBtn = document.getElementById("cp-send-btn"), cpInp = document.getElementById("cp-input");
  if (queryEl) { queryEl.addEventListener("input", syncVoiceWaveButtons); }
  if (cpInp) { cpInp.addEventListener("input", syncVoiceWaveButtons); }
  if (mainBtn) {
    mainBtn.addEventListener("click", function (e) {
      if (mainBtn.dataset.voiceWave === "1" && !activeController) {
        e.preventDefault(); e.stopImmediatePropagation();
        openLiveVoiceSession("main");
      }
    }, true);
  }
  if (cpBtn) {
    cpBtn.addEventListener("click", function (e) {
      if (cpBtn.dataset.voiceWave === "1" && !(typeof cpStreaming !== "undefined" && cpStreaming)) {
        e.preventDefault(); e.stopImmediatePropagation();
        openLiveVoiceSession("copilot");
      }
    }, true);
  }
  const modal = document.getElementById("live-voice-modal");
  const muteBtn = document.getElementById("lv-mute-btn"), intBtn = document.getElementById("lv-interrupt-btn"), endBtn = document.getElementById("lv-end-btn"), setOpenBtn = document.getElementById("lv-open-settings-btn");
  if (muteBtn) {
    muteBtn.addEventListener("click", function () {
      liveVoiceMuted = !liveVoiceMuted;
      muteBtn.classList.toggle("is-muted", liveVoiceMuted);
      muteBtn.setAttribute("aria-pressed", String(liveVoiceMuted));
      if (liveVoiceMuted) {
        if (typeof stopVoiceCapture === "function") { stopVoiceCapture(true); }
        setLiveVoiceState("muted");
      } else {
        setLiveVoiceState("listening");
        if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
      }
    });
  }
  if (intBtn) {
    intBtn.addEventListener("click", function () {
      if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
      liveVoiceMuted = false;
      if (muteBtn) { muteBtn.classList.remove("is-muted"); muteBtn.setAttribute("aria-pressed", "false"); }
      setLiveVoiceState("listening", "Listening…");
      if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
    });
  }
  if (endBtn) { endBtn.addEventListener("click", closeLiveVoiceSession); }
  if (modal) { modal.addEventListener("close", function () { if (liveVoiceOpen) { closeLiveVoiceSession(); } }); }
  if (setOpenBtn) {
    setOpenBtn.addEventListener("click", function () {
      if (settingsModal && settingsModal.open) { settingsModal.close(); }
      openLiveVoiceSession("main");
    });
  }
  syncVoiceWaveButtons();
}
"""
