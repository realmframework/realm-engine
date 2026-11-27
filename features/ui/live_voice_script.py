"""Futuristic Main-Chat Live Voice Stage & Non-Blocking Copilot Inline Plasma Orb Dock."""

from features.ui.voice_orb_script import VOICE_ORB_SCRIPT

LIVE_VOICE_SCRIPT: str = VOICE_ORB_SCRIPT + r"""
let liveVoiceOpen = false, liveVoiceTarget = "main", liveVoiceMuted = false, liveVoiceSpeakerMuted = false;
let liveVoiceState = "idle", liveVoiceMotionPaused = false, liveVoiceRms = 0;
let liveVoiceRaf = null, liveVoiceLastTs = 0;
let liveVoiceOrbState = makeVoiceOrbState(), liveVoiceOrbSize = null, liveVoiceOrbTokens = null;

function syncVoiceWaveButtons() {
  const mainWave = document.getElementById("live-voice-btn");
  if (mainWave) { mainWave.setAttribute("aria-pressed", String(Boolean(liveVoiceOpen && liveVoiceTarget === "main"))); }
  const cpWave = document.getElementById("cp-live-voice-btn");
  if (cpWave) { cpWave.setAttribute("aria-pressed", String(Boolean(liveVoiceOpen && liveVoiceTarget === "copilot"))); }
}

function lvReducedMotion() {
  return liveVoiceMotionPaused
    || document.documentElement.classList.contains("realm-reduce-motion")
    || (typeof prefersReducedMotion === "function" && prefersReducedMotion())
    || (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
}

function lvPaletteRgb() {
  const palette = getAmbientPalette();
  if (liveVoiceOrbTokens?.base === palette) { return liveVoiceOrbTokens; }
  const styles = getComputedStyle(document.documentElement);
  const color = (key, fallback) => {
    const tokens = styles.getPropertyValue(key).match(/#[0-9a-f]{6}/gi) || [];
    return parseHexRgb(tokens[palette.isDark && tokens.length > 1 ? 1 : 0], fallback);
  };
  liveVoiceOrbTokens = { ...palette, base: palette, ok: color("--status-ok", "#34D399"), warn: color("--status-warn", "#FCD34D") };
  return liveVoiceOrbTokens;
}

function drawLiveVoiceCanvas(dt, still) {
  const canvas = document.getElementById("lv-stage-canvas");
  if (!canvas || !liveVoiceOpen || liveVoiceTarget !== "main" || document.hidden) { return; }
  const ctx = canvas.getContext("2d"), rect = liveVoiceOrbSize || canvas.getBoundingClientRect();
  const w = rect.width, h = rect.height, dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (!ctx || !w || !h) { return; }
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const speaking = liveVoiceState === "speaking" && !liveVoiceSpeakerMuted;
  const listening = liveVoiceState === "listening", muted = liveVoiceState === "muted" || liveVoiceMuted;
  const thinking = ["thinking", "transcribing", "synthesizing"].includes(liveVoiceState);
  const audio = speaking && !still ? sampleVoiceEnergy(dt) : 0;
  stepVoiceOrb(liveVoiceOrbState, { listening, speaking, thinking, muted, mic: still ? 0 : liveVoiceRms, audio }, dt, still);
  paintVoiceOrb(ctx, w, h, liveVoiceOrbState, lvPaletteRgb(), still);
}

function stopLiveVoiceCanvas() {
  if (liveVoiceRaf) { cancelAnimationFrame(liveVoiceRaf); liveVoiceRaf = null; }
  liveVoiceLastTs = 0;
}

function startLiveVoiceCanvas() {
  stopLiveVoiceCanvas();
  if (!liveVoiceOpen || liveVoiceTarget !== "main") { return; }
  if (lvReducedMotion() || document.hidden) { drawLiveVoiceCanvas(0, true); return; }
  const tick = function (ts) {
    if (!liveVoiceOpen || liveVoiceTarget !== "main" || lvReducedMotion() || document.hidden) {
      liveVoiceRaf = null; liveVoiceLastTs = 0; drawLiveVoiceCanvas(0, true); return;
    }
    const dt = liveVoiceLastTs ? Math.min(0.05, Math.max(0.008, (ts - liveVoiceLastTs) / 1000)) : 0.016;
    liveVoiceLastTs = ts;
    drawLiveVoiceCanvas(dt, false);
    liveVoiceRaf = requestAnimationFrame(tick);
  };
  liveVoiceRaf = requestAnimationFrame(tick);
}

function syncLiveVoiceControlStates() {
  const spkPairs = [["lv-stage-speaker-btn", "Mute voice output", "Unmute voice output"], ["cp-lv-speaker-btn", "Mute Copilot voice output", "Unmute Copilot voice output"]];
  spkPairs.forEach(function ([id, onLbl, offLbl]) {
    const b = document.getElementById(id);
    if (!b) { return; }
    b.classList.toggle("is-off", liveVoiceSpeakerMuted);
    b.setAttribute("aria-pressed", String(liveVoiceSpeakerMuted));
    const lbl = liveVoiceSpeakerMuted ? offLbl : onLbl;
    b.setAttribute("aria-label", lbl); b.title = lbl;
  });
  const micPairs = [["lv-stage-mic-btn", "Mute microphone", "Unmute microphone"], ["cp-lv-mic-btn", "Mute Copilot microphone", "Unmute Copilot microphone"], ["lv-mute-btn", "Mute microphone", "Unmute microphone"]];
  micPairs.forEach(function ([id, onLbl, offLbl]) {
    const b = document.getElementById(id);
    if (!b) { return; }
    b.classList.toggle("is-off", liveVoiceMuted);
    b.classList.toggle("is-muted", liveVoiceMuted);
    b.setAttribute("aria-pressed", String(liveVoiceMuted));
    const lbl = liveVoiceMuted ? offLbl : onLbl;
    b.setAttribute("aria-label", lbl); b.title = lbl;
  });
  const stage = document.getElementById("live-voice-stage");
  const mBtn = document.getElementById("lv-stage-motion-btn"), mLbl = document.getElementById("lv-stage-motion-lbl");
  if (stage) { stage.classList.toggle("is-motion-paused", liveVoiceMotionPaused); }
  if (mBtn) { mBtn.setAttribute("aria-pressed", String(liveVoiceMotionPaused)); }
  if (mLbl) { mLbl.textContent = liveVoiceMotionPaused ? "Resume Motion" : "Pause Motion"; }
}

function setLiveVoiceUserLine(text) {
  const el = document.getElementById("lv-stage-user");
  if (el) { el.textContent = text ? ("“" + String(text).slice(0, 140) + "”") : ""; }
}

function setLiveVoiceStreamPreview(md) {
  const clean = typeof stripMarkdownForSpeech === "function" ? stripMarkdownForSpeech(md) : String(md || "");
  if (!clean) { return; }
  const replyEl = document.getElementById("lv-stage-reply");
  if (replyEl) { replyEl.textContent = clean.slice(-260); }
}

function setLiveVoiceState(state, caption) {
  liveVoiceState = state || "idle";
  const labels = { listening: "Listening…", transcribing: "Transcribing…", synthesizing: "Synthesizing…", thinking: "Thinking…", speaking: "Speaking…", muted: "Mic muted", idle: "Ready" };
  const label = labels[liveVoiceState] || liveVoiceState;
  const isSpeak = liveVoiceState === "speaking" && !liveVoiceSpeakerMuted;
  const isThink = ["thinking", "transcribing", "synthesizing"].includes(liveVoiceState);
  const isMute = liveVoiceState === "muted" || liveVoiceMuted;
  [["lv-status", "lv-transcript", "lv-orb"], ["lv-stage-status", "lv-stage-reply", "lv-stage-orb"], ["cp-lv-status", "cp-lv-caption", "cp-lv-orb"]].forEach(function ([stId, capId, orbId]) {
    const stEl = document.getElementById(stId), capEl = document.getElementById(capId), orb = document.getElementById(orbId);
    if (stEl && stEl.textContent !== label) { stEl.textContent = label; }
    if (caption !== undefined && capEl) { capEl.textContent = String(caption || ""); }
    if (orb) {
      orb.classList.toggle("is-speaking", isSpeak);
      orb.classList.toggle("is-thinking", isThink);
      orb.classList.toggle("is-muted", isMute);
      if (liveVoiceState !== "listening") { orb.style.transform = ""; }
    }
  });
  const cpRing = document.getElementById("cp-lv-ring");
  if (liveVoiceOpen && lvReducedMotion()) { drawLiveVoiceCanvas(0, true); }
  if (cpRing && liveVoiceState !== "listening") { cpRing.style.transform = "scale(1)"; cpRing.style.opacity = isSpeak ? "0.68" : "0.35"; }
  const ring = document.getElementById("lv-orb-ring");
  if (ring && liveVoiceState !== "listening") { ring.style.transform = "scale(1)"; ring.style.opacity = "0.35"; }
}

function updateLiveVoiceLevel(rms) {
  liveVoiceRms = Number(rms || 0);
  if (!liveVoiceOpen || liveVoiceState !== "listening") { return; }
  const lvl = Math.min(1, Math.max(0, liveVoiceRms * 6.5));
  const ring = document.getElementById("lv-orb-ring"), orb = document.getElementById("lv-orb");
  if (ring) { ring.style.transform = "scale(" + (1 + lvl * 0.42).toFixed(2) + ")"; ring.style.opacity = (0.3 + lvl * 0.65).toFixed(2); }
  if (orb) { orb.style.transform = "scale(" + (1 + lvl * 0.1).toFixed(2) + ")"; }
  const cpRing = document.getElementById("cp-lv-ring"), cpOrb = document.getElementById("cp-lv-orb");
  if (cpRing) { cpRing.style.transform = "scale(" + (1 + lvl * 0.36).toFixed(2) + ")"; cpRing.style.opacity = (0.32 + lvl * 0.62).toFixed(2); }
  if (cpOrb) { cpOrb.style.transform = "scale(" + (1 + lvl * 0.11).toFixed(2) + ")"; }
}

function openLiveVoiceSession(target) {
  const tgt = target === "copilot" ? "copilot" : "main";
  if (liveVoiceOpen && liveVoiceTarget !== tgt) { closeLiveVoiceSession(); }
  liveVoiceTarget = tgt; liveVoiceOpen = true; liveVoiceMuted = false; liveVoiceSpeakerMuted = false; liveVoiceRms = 0; liveVoiceOrbState = makeVoiceOrbState();
  const agName = tgt === "copilot"
    ? (((typeof cpSelectedAgent === "function" && cpSelectedAgent()) || {}).name || "Copilot")
    : (typeof activeAgentName === "function" ? activeAgentName() : "Saga");
  const titleEl = document.getElementById("lv-agent-name"), stageAg = document.getElementById("lv-stage-agent");
  if (titleEl) { titleEl.textContent = agName + (tgt === "copilot" ? " · Copilot Voice" : " · Live Voice"); }
  if (stageAg) { stageAg.textContent = agName + " · Live Voice"; }
  setLiveVoiceUserLine("");
  syncLiveVoiceControlStates();
  const stage = document.getElementById("live-voice-stage");
  const cpBar = document.getElementById("cp-live-voice-bar");
  const modal = document.getElementById("live-voice-modal");
  if (tgt === "copilot") {
    if (stage) { stage.hidden = true; }
    document.documentElement.classList.remove("is-main-live-voice");
    if (typeof setRightSidebarOpen === "function") { setRightSidebarOpen(true, "copilot"); }
    if (cpBar) { cpBar.hidden = false; }
    setLiveVoiceState("listening", "Speak while you keep working");
  } else if (stage) {
    if (cpBar) { cpBar.hidden = true; }
    stage.hidden = false;
    document.documentElement.classList.add("is-main-live-voice");
    setLiveVoiceState("listening", "Speak naturally — I am listening and ready.");
    startLiveVoiceCanvas();
  } else if (modal) {
    setLiveVoiceState("listening", "Speak naturally — I will listen, reply aloud, and stay ready.");
    if (!modal.open) { modal.showModal(); }
  }
  syncVoiceWaveButtons();
  syncAmbientMotion();
  if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
}

function closeLiveVoiceSession() {
  liveVoiceOpen = false; liveVoiceMuted = false; liveVoiceRms = 0; liveVoiceOrbState = makeVoiceOrbState();
  stopLiveVoiceCanvas();
  if (typeof voiceLoopRestartTimer !== "undefined") { clearTimeout(voiceLoopRestartTimer); }
  if (typeof stopVoiceCapture === "function") { stopVoiceCapture(true); }
  if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
  const stage = document.getElementById("live-voice-stage");
  const cpBar = document.getElementById("cp-live-voice-bar");
  const modal = document.getElementById("live-voice-modal");
  if (stage) { stage.hidden = true; }
  if (cpBar) { cpBar.hidden = true; }
  document.documentElement.classList.remove("is-main-live-voice");
  if (modal && modal.open) { modal.close(); }
  syncVoiceWaveButtons();
  syncAmbientMotion();
}

function toggleLiveVoiceMicMute() {
  liveVoiceMuted = !liveVoiceMuted;
  syncLiveVoiceControlStates();
  if (liveVoiceMuted) {
    if (typeof stopVoiceCapture === "function") { stopVoiceCapture(true); }
    setLiveVoiceState("muted");
  } else {
    setLiveVoiceState("listening");
    if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
  }
}

function toggleLiveVoiceSpeakerMute() {
  liveVoiceSpeakerMuted = !liveVoiceSpeakerMuted;
  syncLiveVoiceControlStates();
  if (liveVoiceSpeakerMuted && typeof stopActiveAudio === "function") {
    stopActiveAudio();
    if (liveVoiceOpen && !liveVoiceMuted && ["synthesizing", "speaking"].includes(liveVoiceState)) {
      setLiveVoiceState("listening");
      if (typeof scheduleVoiceLoopResume === "function") { scheduleVoiceLoopResume(liveVoiceTarget); }
    }
  }
}

function interruptLiveVoice() {
  liveVoiceOrbState.ripple = 0; liveVoiceOrbState.bounce = 1;
  if (liveVoiceTarget === "main" && liveVoiceState === "thinking" && typeof lastMainPromptWasVoice !== "undefined" && lastMainPromptWasVoice) {
    stopActiveRequest();
  }
  if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
  liveVoiceMuted = false;
  syncLiveVoiceControlStates();
  setLiveVoiceState("listening", liveVoiceTarget === "copilot" ? "Listening…" : "Listening — go ahead.");
  const recording = typeof voiceActiveTarget !== "undefined" && voiceActiveTarget === liveVoiceTarget
    && (voiceRec || voiceSpeechRec || activeRecognition);
  if (!recording && typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
}

function bindLiveVoiceUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const mainWave = document.getElementById("live-voice-btn"), cpWave = document.getElementById("cp-live-voice-btn");
  if (mainWave) { mainWave.addEventListener("click", function () { if (liveVoiceOpen && liveVoiceTarget === "main") { closeLiveVoiceSession(); } else { openLiveVoiceSession("main"); } }); }
  if (cpWave) { cpWave.addEventListener("click", function () { if (liveVoiceOpen && liveVoiceTarget === "copilot") { closeLiveVoiceSession(); } else { openLiveVoiceSession("copilot"); } }); }
  ["lv-mute-btn", "lv-stage-mic-btn", "cp-lv-mic-btn"].forEach(function (id) { const b = document.getElementById(id); if (b) { b.addEventListener("click", toggleLiveVoiceMicMute); } });
  ["lv-stage-speaker-btn", "cp-lv-speaker-btn"].forEach(function (id) { const b = document.getElementById(id); if (b) { b.addEventListener("click", toggleLiveVoiceSpeakerMute); } });
  ["lv-interrupt-btn", "lv-stage-interrupt-btn", "lv-stage-orb-btn", "cp-lv-orb-btn"].forEach(function (id) { const b = document.getElementById(id); if (b) { b.addEventListener("click", interruptLiveVoice); } });
  ["lv-end-btn", "lv-stage-end-btn", "lv-stage-chat-btn", "cp-lv-end-btn"].forEach(function (id) { const b = document.getElementById(id); if (b) { b.addEventListener("click", closeLiveVoiceSession); } });
  const motBtn = document.getElementById("lv-stage-motion-btn");
  if (motBtn) { motBtn.addEventListener("click", function () { liveVoiceMotionPaused = !liveVoiceMotionPaused; syncLiveVoiceControlStates(); if (liveVoiceMotionPaused) { stopLiveVoiceCanvas(); drawLiveVoiceCanvas(0, true); } else { startLiveVoiceCanvas(); } }); }
  const modal = document.getElementById("live-voice-modal");
  if (modal) { modal.addEventListener("close", function () { if (liveVoiceOpen) { closeLiveVoiceSession(); } }); }
  const setOpenBtn = document.getElementById("lv-open-settings-btn");
  if (setOpenBtn) { setOpenBtn.addEventListener("click", function () { if (settingsModal && settingsModal.open) { settingsModal.close(); } openLiveVoiceSession("main"); }); }
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && liveVoiceOpen && liveVoiceTarget === "main" && !document.querySelector("dialog[open]")) { closeLiveVoiceSession(); } });
  const canvas = document.getElementById("lv-stage-canvas");
  if (canvas) {
    new ResizeObserver(([event]) => {
      liveVoiceOrbSize = event.contentRect.width ? event.contentRect : null;
      if (lvReducedMotion()) { drawLiveVoiceCanvas(0, true); }
    }).observe(canvas);
  }
  document.addEventListener("visibilitychange", startLiveVoiceCanvas);
  window.matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", startLiveVoiceCanvas);
  syncLiveVoiceControlStates();
  syncVoiceWaveButtons();
}
"""
