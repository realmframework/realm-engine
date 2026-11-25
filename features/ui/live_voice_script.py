"""Futuristic Main-Chat Live Voice Stage & Non-Blocking Copilot Inline Plasma Orb Dock."""

LIVE_VOICE_SCRIPT: str = r"""
let liveVoiceOpen = false, liveVoiceTarget = "main", liveVoiceMuted = false, liveVoiceSpeakerMuted = false;
let liveVoiceState = "idle", liveVoiceMotionPaused = false, liveVoiceRms = 0, liveVoiceSmoothRms = 0;
let liveVoiceRaf = null, liveVoiceClock = 0, liveVoiceLastTs = 0;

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
  if (typeof getAmbientPalette === "function") { return getAmbientPalette(); }
  return { accent: [75, 184, 232], glow: [99, 102, 241], core: [232, 246, 255] };
}

function drawLiveVoiceCanvas(dt, staticOnly) {
  const canvas = document.getElementById("lv-stage-canvas");
  if (!canvas || !liveVoiceOpen || liveVoiceTarget !== "main") { return; }
  const ctx = canvas.getContext("2d");
  if (!ctx) { return; }
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(220, Math.round(rect.width || 336));
  const h = Math.max(220, Math.round(rect.height || 336));
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  let targetLvl = 0;
  if (liveVoiceState === "listening" && !liveVoiceMuted) { targetLvl = Math.min(1, liveVoiceRms * 5.8); }
  else if (liveVoiceState === "speaking" && !liveVoiceSpeakerMuted) {
    const amb = typeof ambientVoiceLevel === "number" ? ambientVoiceLevel : 0;
    targetLvl = amb > 0.04 ? amb : (0.36 + 0.24 * Math.sin(liveVoiceClock * 5.4) + 0.14 * Math.sin(liveVoiceClock * 9.1));
  } else if (liveVoiceState === "thinking" || liveVoiceState === "transcribing") {
    targetLvl = 0.22 + 0.1 * Math.sin(liveVoiceClock * 3.1);
  }
  if (staticOnly) { liveVoiceSmoothRms = targetLvl * 0.45; }
  else {
    const rate = targetLvl > liveVoiceSmoothRms ? 12 : 5.5;
    liveVoiceSmoothRms += (targetLvl - liveVoiceSmoothRms) * (1 - Math.exp(-rate * Math.max(0.008, dt)));
    liveVoiceClock += dt * (liveVoiceState === "thinking" ? 1.55 : (1 + liveVoiceSmoothRms * 0.65));
  }
  const cx = w / 2, cy = h / 2, baseR = Math.min(w, h) * 0.305, lvl = liveVoiceSmoothRms;
  const pal = lvPaletteRgb(), cAcc = pal.accent || [75, 184, 232], cGlw = pal.glow || [99, 102, 241], cCore = pal.core || [235, 248, 255];
  const rgba = function (rgb, a) { return "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + "," + a.toFixed(3) + ")"; };
  const rings = [
    { rOff: 8 + lvl * 14, amp: 3.5 + lvl * 16, f1: 3, f2: 5, spd: 1.4, col: cCore, alpha: 0.36 + lvl * 0.38, width: 1.8 },
    { rOff: 22 + lvl * 22, amp: 4.5 + lvl * 20, f1: 4, f2: 7, spd: -1.1, col: cAcc, alpha: 0.28 + lvl * 0.34, width: 1.4 },
    { rOff: 38 + lvl * 30, amp: 3.0 + lvl * 14, f1: 2, f2: 6, spd: 0.85, col: cGlw, alpha: 0.18 + lvl * 0.24, width: 1.1 },
  ];
  const steps = 96;
  for (let ri = 0; ri < rings.length; ri++) {
    const rg = rings[ri];
    ctx.beginPath();
    for (let i = 0; i <= steps; i++) {
      const a = (i / steps) * Math.PI * 2;
      const deform = staticOnly ? 0 : (Math.sin(a * rg.f1 + liveVoiceClock * rg.spd + ri) * rg.amp * 0.62 + Math.cos(a * rg.f2 - liveVoiceClock * rg.spd * 1.3 + ri * 2) * rg.amp * 0.38);
      const rad = baseR + rg.rOff + deform;
      const x = cx + Math.cos(a) * rad, y = cy + Math.sin(a) * rad;
      if (i === 0) { ctx.moveTo(x, y); } else { ctx.lineTo(x, y); }
    }
    ctx.closePath();
    ctx.strokeStyle = rgba(rg.col, Math.min(0.9, rg.alpha));
    ctx.lineWidth = rg.width;
    ctx.stroke();
  }
  const orb = document.getElementById("lv-stage-orb");
  if (orb && !staticOnly) {
    const sc = 1 + lvl * 0.14;
    orb.style.transform = "scale(" + sc.toFixed(3) + ")";
  }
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
  const labels = { listening: "Listening…", transcribing: "Transcribing…", thinking: "Thinking…", speaking: "Speaking…", muted: "Mic muted", idle: "Ready" };
  const label = labels[liveVoiceState] || liveVoiceState;
  const isSpeak = liveVoiceState === "speaking" && !liveVoiceSpeakerMuted;
  const isThink = liveVoiceState === "thinking" || liveVoiceState === "transcribing";
  const isMute = liveVoiceState === "muted" || liveVoiceMuted;
  [["lv-status", "lv-transcript", "lv-orb"], ["lv-stage-status", "lv-stage-reply", "lv-stage-orb"], ["cp-lv-status", "cp-lv-caption", "cp-lv-orb"]].forEach(function ([stId, capId, orbId]) {
    const stEl = document.getElementById(stId), capEl = document.getElementById(capId), orb = document.getElementById(orbId);
    if (stEl) { stEl.textContent = label; }
    if (caption !== undefined && capEl) { capEl.textContent = String(caption || ""); }
    if (orb) {
      orb.classList.toggle("is-speaking", isSpeak);
      orb.classList.toggle("is-thinking", isThink);
      orb.classList.toggle("is-muted", isMute);
      if (liveVoiceState !== "listening") { orb.style.transform = ""; }
    }
  });
  const cpRing = document.getElementById("cp-lv-ring");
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
  liveVoiceTarget = tgt; liveVoiceOpen = true; liveVoiceMuted = false; liveVoiceSpeakerMuted = false; liveVoiceRms = 0; liveVoiceSmoothRms = 0;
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
  if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
}

function closeLiveVoiceSession() {
  liveVoiceOpen = false; liveVoiceMuted = false; liveVoiceRms = 0; liveVoiceSmoothRms = 0;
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
    if (liveVoiceOpen && !liveVoiceMuted && liveVoiceState === "speaking") {
      setLiveVoiceState("listening");
      if (typeof scheduleVoiceLoopResume === "function") { scheduleVoiceLoopResume(liveVoiceTarget); }
    }
  }
}

function interruptLiveVoice() {
  if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
  liveVoiceMuted = false;
  syncLiveVoiceControlStates();
  setLiveVoiceState("listening", liveVoiceTarget === "copilot" ? "Listening…" : "Listening — go ahead.");
  if (typeof toggleVoiceCapture === "function") { toggleVoiceCapture(liveVoiceTarget); }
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
  document.addEventListener("visibilitychange", function () { if (liveVoiceOpen && liveVoiceTarget === "main") { if (document.hidden) { stopLiveVoiceCanvas(); } else { startLiveVoiceCanvas(); } } });
  syncLiveVoiceControlStates();
  syncVoiceWaveButtons();
}
"""
