"""OpenAI-Style Live Voice Waveform Button (Chat + Copilot) & Real-Time Conversation Overlay."""

LIVE_VOICE_SCRIPT: str = r"""
let liveVoiceOpen = false, liveVoiceTarget = "main", liveVoiceMuted = false, liveVoiceState = "idle";

function syncVoiceWaveButtons() {
  const mainWave = document.getElementById("live-voice-btn");
  if (mainWave) {
    const active = Boolean(liveVoiceOpen && liveVoiceTarget === "main");
    mainWave.setAttribute("aria-pressed", String(active));
  }
  const cpWave = document.getElementById("cp-live-voice-btn");
  if (cpWave) {
    const active = Boolean(liveVoiceOpen && liveVoiceTarget === "copilot");
    cpWave.setAttribute("aria-pressed", String(active));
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
  syncVoiceWaveButtons();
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
  const mainWave = document.getElementById("live-voice-btn"), cpWave = document.getElementById("cp-live-voice-btn");
  if (mainWave) {
    mainWave.addEventListener("click", function () {
      if (liveVoiceOpen && liveVoiceTarget === "main") { closeLiveVoiceSession(); }
      else { openLiveVoiceSession("main"); }
    });
  }
  if (cpWave) {
    cpWave.addEventListener("click", function () {
      if (liveVoiceOpen && liveVoiceTarget === "copilot") { closeLiveVoiceSession(); }
      else { openLiveVoiceSession("copilot"); }
    });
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
