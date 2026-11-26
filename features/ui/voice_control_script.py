"""Fast Cross-Platform Voice Control (Apple Speech / Whisper VAD / Web Speech, Auto-Send & Copilot Mic)."""

VOICE_CONTROL_SCRIPT: str = r"""
let voiceAutoSendEnabled = true, voiceActiveTarget = null, voiceLastTarget = "main";
let pendingVoiceSendTarget = "", lastMainPromptWasVoice = false, lastCopilotPromptWasVoice = false;
let voiceRec = null, voiceStream = null, voiceAudioCtx = null, voiceVadTimer = null, voiceSpeechRec = null;
let voiceCaptureVersion = 0, voiceTranscription = null, voiceStarting = false, voiceMaxTimer = null;
const VOICE_STOP_RE = /^(stop listening|stop voice|cancel voice|stopp zuh[öo]ren|sprache stoppen|dejar de escuchar|detener voz)[\s.!?]*$/i;

function consumeVoicePromptFlag(target) {
  const fromVoice = pendingVoiceSendTarget === target;
  if (target === "copilot") { lastCopilotPromptWasVoice = fromVoice; } else { lastMainPromptWasVoice = fromVoice; }
  pendingVoiceSendTarget = "";
  return fromVoice;
}

function voiceBtnFor(target) { return document.getElementById(target === "copilot" ? "cp-mic-btn" : "mic-btn"); }
function voiceInputFor(target) { return document.getElementById(target === "copilot" ? "cp-input" : "query"); }
function voiceStatusShow(target, msg) {
  if (typeof areaStatus === "function") { areaStatus(msg || ""); }
  if (target === "copilot" && msg && typeof showToast === "function") { showToast(msg, 1800); }
}
function voiceCaptureFailed(target, message) {
  voiceStatusShow(target, message);
  if (liveVoiceOpen && liveVoiceTarget === target && !liveVoiceMuted) { setLiveVoiceState("idle", message); }
}

function setVoiceBtnActive(target, on) {
  const btn = voiceBtnFor(target);
  if (!btn) { return; }
  btn.setAttribute("aria-pressed", on ? "true" : "false");
  if (target !== "copilot") {
    btn.className = on
      ? "w-9 h-9 rounded-full text-[#4BB8E8] bg-[#4BB8E8]/15 animate-pulse flex items-center justify-center shrink-0 transition"
      : "w-9 h-9 rounded-full text-[#A0B0C8] hover:text-[#EEF2F8] hover:bg-[#EEF2F8]/10 flex items-center justify-center shrink-0 transition";
  } else {
    btn.classList.toggle("animate-pulse", Boolean(on));
  }
}

function setVoiceAutoSendEnabled(on) {
  voiceAutoSendEnabled = Boolean(on);
  const tog = document.getElementById("voice-autosend-toggle"), badge = document.getElementById("voice-autosend-badge");
  if (tog) { tog.checked = voiceAutoSendEnabled; }
  if (badge) {
    badge.textContent = voiceAutoSendEnabled ? "ON" : "OFF";
    badge.className = "text-xs font-mono " + (voiceAutoSendEnabled ? "text-[#38D399]" : "text-[#738196]");
  }
  safeStorageSet("realm_voice_auto_send", voiceAutoSendEnabled ? "1" : "0");
}

function cleanupVoiceAudioNodes() {
  clearTimeout(voiceMaxTimer); voiceMaxTimer = null;
  if (voiceVadTimer) { clearInterval(voiceVadTimer); voiceVadTimer = null; }
  if (voiceAudioCtx) { try { voiceAudioCtx.close(); } catch (_e) {} voiceAudioCtx = null; }
  if (voiceStream) { try { voiceStream.getTracks().forEach(function (tr) { tr.stop(); }); } catch (_e) {} voiceStream = null; }
}

function stopVoiceCapture(abortOnly) {
  const prevTarget = voiceActiveTarget;
  if (abortOnly) {
    ++voiceCaptureVersion; voiceStarting = false;
    if (voiceTranscription) { voiceTranscription.abort(); voiceTranscription = null; }
  }
  if (voiceRec && voiceRec.state === "recording") {
    try { voiceRec.stop(); } catch (_e) {}
    if (!abortOnly) { return true; }
    voiceRec = null;
  }
  if (voiceSpeechRec) {
    const sr = voiceSpeechRec;
    voiceSpeechRec = null;
    if (abortOnly) { sr._aborted = true; try { sr.abort(); } catch (_e) {} }
    else { try { sr.stop(); } catch (_e) {} }
    if (prevTarget) { setVoiceBtnActive(prevTarget, false); }
    voiceActiveTarget = null;
    return true;
  }
  cleanupVoiceAudioNodes();
  if (prevTarget) { setVoiceBtnActive(prevTarget, false); }
  voiceActiveTarget = null;
  return false;
}

function dispatchVoicePrompt(target) {
  const inp = voiceInputFor(target), val = inp ? String(inp.value || "").trim() : "";
  if (!val) { return; }
  pendingVoiceSendTarget = target === "copilot" ? "copilot" : "main";
  if (target === "copilot") {
    if (typeof cpHarnessMode !== "undefined" && cpHarnessMode === "agent" && typeof startHarnessRun === "function") { startHarnessRun(val); }
    else if (typeof cpSendPrompt === "function") { cpSendPrompt(val); }
    return;
  }
  if (typeof submitQuery === "function") { submitQuery(); } else if (typeof askTutor === "function") { askTutor(); }
}

function handleVoiceTranscript(target, rawText, alreadyInInput) {
  const text = String(rawText || "").trim();
  if (!text) { voiceCaptureFailed(target, t("stt_empty")); return; }
  const inp = voiceInputFor(target);
  if (VOICE_STOP_RE.test(text)) {
    if (alreadyInInput && inp) { inp.value = ""; }
    if (typeof setVoiceLoopEnabled === "function") { setVoiceLoopEnabled(false); }
    if (typeof closeLiveVoiceSession === "function" && typeof liveVoiceOpen !== "undefined" && liveVoiceOpen) { closeLiveVoiceSession(); }
    if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
    voiceStatusShow(target, t("vc_stop_phrase"));
    return;
  }
  if (inp && !alreadyInInput) {
    inp.value = (inp.value ? inp.value.trimEnd() + " " : "") + text;
    if (target === "main" && typeof autoResizeQuery === "function") { autoResizeQuery(); }
    else if (target === "copilot") { inp.style.height = "auto"; inp.style.height = Math.min(120, inp.scrollHeight) + "px"; }
    if (typeof syncVoiceWaveButtons === "function") { syncVoiceWaveButtons(); }
    if (!(typeof liveVoiceOpen !== "undefined" && liveVoiceOpen)) { inp.focus(); }
  }
  if (typeof areaStatus === "function") { areaStatus(""); }
  const liveOn = typeof liveVoiceOpen !== "undefined" && liveVoiceOpen;
  if (liveOn && typeof setLiveVoiceUserLine === "function") { setLiveVoiceUserLine(text); }
  if (liveOn && typeof setLiveVoiceState === "function") { setLiveVoiceState("thinking", text); }
  if (liveOn || voiceAutoSendEnabled || (typeof voiceLoopEnabled !== "undefined" && voiceLoopEnabled)) { dispatchVoicePrompt(target); }
}

function attachVoiceVad(stream, rec) {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) { return; }
  try {
    const ctx = new AC(), src = ctx.createMediaStreamSource(stream), analyser = ctx.createAnalyser();
    voiceAudioCtx = ctx; analyser.fftSize = 1024; src.connect(analyser);
    const buf = new Uint8Array(analyser.fftSize), startedAt = Date.now();
    let heardSpeech = false, speechTicks = 0, lastLoudAt = startedAt;
    voiceVadTimer = setInterval(function () {
      if (!rec || rec.state !== "recording") { clearInterval(voiceVadTimer); voiceVadTimer = null; return; }
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) { const v = (buf[i] - 128) / 128; sum += v * v; }
      const rms = Math.sqrt(sum / buf.length), now = Date.now(), elapsed = now - startedAt;
      if (typeof updateLiveVoiceLevel === "function") { updateLiveVoiceLevel(rms); }
      if (elapsed > 100 && rms > 0.017) { speechTicks += 1; lastLoudAt = now; if (speechTicks >= 2 || rms > 0.045) { heardSpeech = true; } }
      if ((heardSpeech && (now - lastLoudAt) >= 1350) || (!heardSpeech && elapsed >= 7500) || elapsed >= 30000) {
        rec._silent = !heardSpeech; rec.stop();
      }
    }, 80);
  } catch (_e) {}
}

async function startLocalVoiceCapture(target) {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
    voiceCaptureFailed(target, t("st_dict_unavail")); return;
  }
  const version = ++voiceCaptureVersion, area = areaVersion, chunks = [];
  voiceStarting = true;
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    if (version !== voiceCaptureVersion || area !== areaVersion) { stream.getTracks().forEach(tr => tr.stop()); return; }
    voiceStream = stream;
    const prefMimes = ["audio/mp4", "audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus"];
    const chosen = typeof MediaRecorder.isTypeSupported === "function" ? prefMimes.find(function (m) { return MediaRecorder.isTypeSupported(m); }) : "";
    const rec = chosen ? new MediaRecorder(stream, { mimeType: chosen }) : new MediaRecorder(stream);
    voiceRec = rec; voiceActiveTarget = target; voiceLastTarget = target;
    setVoiceBtnActive(target, true); voiceStatusShow(target, t("vc_listening"));
    if (typeof liveVoiceOpen !== "undefined" && liveVoiceOpen && typeof setLiveVoiceState === "function") { setLiveVoiceState("listening"); }
    rec.ondataavailable = function (ev) { if (ev.data && ev.data.size > 0) { chunks.push(ev.data); } };
    rec.onerror = function () {
      if (voiceRec !== rec) { return; }
      stopVoiceCapture(true);
      if (area === areaVersion) { voiceCaptureFailed(target, t("st_dict_unavail")); }
    };
    rec.onstop = async function () {
      if (voiceRec !== rec) { return; }
      cleanupVoiceAudioNodes(); voiceRec = null; voiceActiveTarget = null; setVoiceBtnActive(target, false);
      if (version !== voiceCaptureVersion || area !== areaVersion) { return; }
      const mime = rec.mimeType || chosen || "audio/webm";
      const ext = mime.includes("mp4") ? "mp4" : mime.includes("ogg") ? "ogg" : mime.includes("wav") ? "wav" : "webm";
      const blob = new Blob(chunks, { type: mime });
      if (rec._silent || blob.size < 400) {
        voiceCaptureFailed(target, t("stt_empty"));
        if (liveVoiceOpen && liveVoiceTarget === target) { scheduleVoiceLoopResume(target); }
        return;
      }
      voiceStatusShow(target, t("vc_transcribing"));
      if (liveVoiceOpen && liveVoiceTarget === target) { setLiveVoiceState("transcribing", ""); }
      const controller = new AbortController();
      voiceTranscription = controller;
      const timeout = setTimeout(function () { controller.abort(); }, 45000);
      try {
        const fd = new FormData();
        fd.append("file", blob, "dictation." + ext);
        fd.append("language", typeof activeLanguage === "string" ? activeLanguage : "en");
        const r = await areaFetch("/api/audio/transcribe", { method: "POST", body: fd, signal: controller.signal });
        const d = await safeJson(r);
        if (version !== voiceCaptureVersion || area !== areaVersion) { return; }
        if (r.ok && d && d.text) { handleVoiceTranscript(target, d.text, false); }
        else { voiceCaptureFailed(target, t(controller.signal.aborted ? "vc_stt_timeout" : (r.ok ? "stt_empty" : "vc_stt_failed"))); }
      } catch (_e) {
        if (version === voiceCaptureVersion && area === areaVersion) { voiceCaptureFailed(target, t(controller.signal.aborted ? "vc_stt_timeout" : "vc_stt_failed")); }
      } finally {
        clearTimeout(timeout);
        if (voiceTranscription === controller) { voiceTranscription = null; }
      }
    };
    rec.start(200);
    voiceMaxTimer = setTimeout(function () { if (voiceRec === rec && rec.state === "recording") { rec.stop(); } }, 30000);
    attachVoiceVad(stream, rec);
  } catch (_err) {
    if (version === voiceCaptureVersion) {
      cleanupVoiceAudioNodes(); voiceRec = null; voiceActiveTarget = null; setVoiceBtnActive(target, false);
      if (area === areaVersion) { voiceCaptureFailed(target, t("st_dict_unavail")); }
    }
  } finally { if (version === voiceCaptureVersion) { voiceStarting = false; } }
}

function startBrowserSpeechCapture(target) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { voiceCaptureFailed(target, t("st_dict_unavail")); return; }
  const rec = new SR(), version = areaVersion, inp = voiceInputFor(target);
  const baseVal = inp ? String(inp.value || "").trimEnd() : "";
  let finalText = "", latestText = "";
  rec.lang = typeof activeLanguage === "string" ? (activeLanguage === "de" ? "de-DE" : (activeLanguage === "es" ? "es-ES" : "en-US")) : "en-US";
  rec.interimResults = true; rec.continuous = false;
  voiceSpeechRec = rec; activeRecognition = rec; voiceActiveTarget = target; voiceLastTarget = target;
  setVoiceBtnActive(target, true); voiceStatusShow(target, t("vc_listening"));
  rec.onresult = function (e) {
    if (version !== areaVersion) { return; }
    let fin = "", interim = "";
    for (let i = 0; i < e.results.length; i++) {
      const seg = (e.results[i][0] && e.results[i][0].transcript) || "";
      if (e.results[i].isFinal) { fin += seg; } else { interim += seg; }
    }
    finalText = fin.trim(); latestText = (fin + " " + interim).trim();
    if (inp && latestText) {
      inp.value = (baseVal ? baseVal + " " : "") + latestText;
      if (target === "main" && typeof autoResizeQuery === "function") { autoResizeQuery(); }
      else if (target === "copilot") { inp.style.height = "auto"; inp.style.height = Math.min(120, inp.scrollHeight) + "px"; }
    }
  };
  rec.onend = function () {
    const aborted = Boolean(rec._aborted);
    if (voiceSpeechRec === rec) { voiceSpeechRec = null; activeRecognition = null; voiceActiveTarget = null; setVoiceBtnActive(target, false); }
    if (!aborted && version === areaVersion) { handleVoiceTranscript(target, finalText || latestText, true); }
  };
  rec.onerror = function () {
    if (!rec._aborted && version === areaVersion) { rec._aborted = true; voiceCaptureFailed(target, t("vc_stt_failed")); }
  };
  rec.start();
}

async function toggleVoiceCapture(target) {
  const tgt = target === "copilot" ? "copilot" : "main";
  if (voiceStarting) { return; }
  if (voiceTranscription) { stopVoiceCapture(true); }
  if (voiceRec || voiceSpeechRec || activeRecognition) {
    const same = voiceActiveTarget === tgt;
    stopVoiceCapture(!same);
    if (same) { return; }
  }
  if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
  const info = window.realmLocalSttInfo || {}, eng = String(info.engine || "");
  const hasLocalStt = Boolean(window.realmLocalSttAvailable);
  const fastNativeLocal = hasLocalStt && (eng === "apple-speech" || eng === "whisper-cpp" || eng === "mlx-whisper");
  const hasWebSpeech = Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
  const locked = typeof localOnly === "function" ? localOnly() : true;
  if (fastNativeLocal || (hasLocalStt && (locked || !hasWebSpeech))) { await startLocalVoiceCapture(tgt); return; }
  if (locked) { voiceCaptureFailed(tgt, t("st_dict_locked")); return; }
  if (hasWebSpeech) { startBrowserSpeechCapture(tgt); return; }
  if (hasLocalStt) { await startLocalVoiceCapture(tgt); return; }
  voiceCaptureFailed(tgt, t("st_dict_unavail"));
}

function stripMarkdownForSpeech(md) {
  return String(md || "").replace(/```[\s\S]*?```/g, " ").replace(/`([^`]+)`/g, "$1").replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1").replace(/[#*_>~|-]+/g, " ").replace(/\s+/g, " ").trim().slice(0, 900);
}

async function playSpeechResponse(res, onDone) {
  if (!res || !res.ok) { return false; }
  const blob = await res.blob();
  if (!blob || !blob.size) { return false; }
  if (typeof stopActiveAudio === "function") { stopActiveAudio(); }
  activeAudioUrl = URL.createObjectURL(blob);
  activeAudio = new Audio(activeAudioUrl);
  activeAudio.onended = function () { if (typeof stopActiveAudio === "function") { stopActiveAudio(); } if (typeof onDone === "function") { onDone(); } };
  activeAudio.onerror = function () { if (typeof stopActiveAudio === "function") { stopActiveAudio(); } if (typeof onDone === "function") { onDone(); } };
  if (typeof connectAmbientAudio === "function") { connectAmbientAudio(activeAudio); }
  await activeAudio.play();
  return true;
}

async function speakVoiceReply(rawText, onDone) {
  const clean = stripMarkdownForSpeech(rawText);
  if (!clean) { if (typeof onDone === "function") { onDone(); } return; }
  const liveOn = typeof liveVoiceOpen !== "undefined" && liveVoiceOpen;
  const spkMuted = liveOn && typeof liveVoiceSpeakerMuted !== "undefined" && liveVoiceSpeakerMuted;
  if (liveOn && typeof setLiveVoiceState === "function") { setLiveVoiceState(spkMuted ? "idle" : "speaking", clean.slice(0, 320)); }
  if (spkMuted) { if (typeof onDone === "function") { onDone(); } return; }
  const lang = typeof activeLanguage === "string" ? activeLanguage : "en";
  if (typeof isVoiceEnabled === "function" && isVoiceEnabled()) {
    try {
      const mSel = document.getElementById("tts-model"), vSel = document.getElementById("tts-voice"), mVal = (mSel && mSel.value) || "phonon:latest";
      const res = await areaFetch("/api/audio/speak", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: clean, model: mVal, voice: (vSel && vSel.value) || "default", api_key: typeof getTtsApiKey === "function" ? (getTtsApiKey(mVal) || null) : null }),
      });
      if (await playSpeechResponse(res, onDone)) { return; }
    } catch (_e) {}
  }
  try {
    const sysRes = await areaFetch("/api/audio/speak", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: clean, model: "system", language: lang }),
    });
    if (await playSpeechResponse(sysRes, onDone)) { return; }
  } catch (_e) {}
  if (typeof onDone === "function") { onDone(); }
}

function scheduleVoiceLoopResume(target) {
  const liveOn = typeof liveVoiceOpen !== "undefined" && liveVoiceOpen && !(typeof liveVoiceMuted !== "undefined" && liveVoiceMuted);
  const loopOn = typeof voiceLoopEnabled !== "undefined" && voiceLoopEnabled;
  if (!liveOn && !loopOn) { return; }
  if (document.querySelector("dialog[open]:not(#live-voice-modal)") || activeController || (typeof cpStreaming !== "undefined" && cpStreaming)) { return; }
  clearTimeout(voiceLoopRestartTimer);
  voiceLoopRestartTimer = setTimeout(function () {
    const stillOn = (typeof liveVoiceOpen !== "undefined" && liveVoiceOpen && !(typeof liveVoiceMuted !== "undefined" && liveVoiceMuted)) || (typeof voiceLoopEnabled !== "undefined" && voiceLoopEnabled);
    if (stillOn && !voiceRec && !voiceSpeechRec && !voiceTranscription && !voiceStarting && !activeController && !(typeof cpStreaming !== "undefined" && cpStreaming)) {
      toggleVoiceCapture(target || voiceLastTarget || "main");
    }
  }, 450);
}

function handleCopilotVoiceLoopAfterAnswer(replyText) {
  const liveOn = typeof liveVoiceOpen !== "undefined" && liveVoiceOpen && liveVoiceTarget === "copilot";
  const spokenLoop = Boolean(typeof voiceLoopEnabled !== "undefined" && voiceLoopEnabled && lastCopilotPromptWasVoice);
  lastCopilotPromptWasVoice = false;
  if ((!liveOn && !spokenLoop) || !replyText) { return; }
  speakVoiceReply(replyText, function () { scheduleVoiceLoopResume("copilot"); });
}

function bindVoiceControlUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  voiceAutoSendEnabled = safeStorageGet("realm_voice_auto_send") !== "0";
  const tog = document.getElementById("voice-autosend-toggle");
  if (tog) {
    setVoiceAutoSendEnabled(voiceAutoSendEnabled);
    tog.addEventListener("change", function () { setVoiceAutoSendEnabled(tog.checked); });
  }
  const cpMic = document.getElementById("cp-mic-btn");
  if (cpMic) { cpMic.addEventListener("click", function () { toggleVoiceCapture("copilot"); }); }
}
"""
