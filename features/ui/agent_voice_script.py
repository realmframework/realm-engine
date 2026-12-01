"""Agent-specific speech preferences and shared speech request helpers."""

AGENT_VOICE_SCRIPT: str = r"""
let agentSpeechProfiles = null, agentVoiceDraft = null;

function globalSpeechProfile() {
  return {
    model: document.getElementById("tts-model")?.value || "phonon:latest",
    voice: document.getElementById("tts-voice")?.value || "default",
    exact: false,
  };
}

function speechProfileFor(agentId) {
  if (!agentId) { return globalSpeechProfile(); }
  if (agentSpeechProfiles === null) { return { model: "disabled", voice: "default", exact: true }; }
  const saved = agentSpeechProfiles.get(agentId);
  return { ...(saved ? { ...saved, exact: true } : globalSpeechProfile()), replyAgentId: agentId };
}

function isVoiceEnabled(profile = globalSpeechProfile()) {
  const model = profile.model;
  if (model === "disabled" || (localOnly() && cloudSpeech(model))) { return false; }
  const provider = model.startsWith("openai") ? "openai" : (model.startsWith("elevenlabs") ? "elevenlabs" : "");
  return provider ? (hasSavedKey(provider) || (!profile.exact && Boolean(getTtsApiKey(model)))) : phononAvailable;
}

async function requestSpeech(profile, text, language) {
  const body = { text, model: profile.model, voice: profile.voice, language, reply_agent_id: profile.replyAgentId };
  if (profile.exact) { body.exact_voice = true; }
  else if (profile.model !== "system") { body.api_key = getTtsApiKey(profile.model) || null; }
  const res = await areaFetch("/api/audio/speak", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (res.status === 409 && profile.replyAgentId) { refreshAgentSpeechProfiles(); }
  return res;
}

function setSpeechVoiceOptions(select, model, savedVoice) {
  const voices = ttsCatalog.find(item => item.model === model)?.voices || [];
  const curated = voices.filter(voice => !EXCLUDED_RPG_RE.test(voice));
  select.replaceChildren(...(curated.length ? curated : ["default"])
    .map(voice => new Option(VOICE_LABELS[voice] || voice, voice)));
  if (savedVoice && !Array.from(select.options).some(option => option.value === savedVoice)) {
    const unavailable = new Option(savedVoice, savedVoice);
    unavailable.disabled = true;
    select.add(unavailable);
  }
  if (savedVoice) { select.value = savedVoice; }
}

async function refreshAgentSpeechProfiles() {
  try {
    const response = await fetch("/api/agents");
    if (response.ok) { updateAgentSpeechProfiles((await safeJson(response)).speech_profiles); }
  } catch (_e) {}
}

function updateAgentSpeechProfiles(profiles) {
  const prior = agentVoiceDraft && agentSpeechProfiles?.get(agentVoiceDraft.agentId);
  const followsSaved = agentVoiceDraft?.model === (prior?.model || "") && agentVoiceDraft.voice === (prior?.voice || "");
  agentSpeechProfiles = profiles ? new Map(Object.entries(profiles)) : null;
  if (followsSaved) { setAgentVoiceDraft(agentVoiceDraft.agentId); }
  renderAgentEditorVoice();
  if (currentTurns.length) { renderChatStream(); }
}

function setAgentVoiceDraft(agentId) {
  const saved = agentSpeechProfiles?.get(agentId);
  agentVoiceDraft = { agentId, model: saved?.model || "", voice: saved?.voice || "" };
  const feedback = document.getElementById("agent-voice-feedback");
  if (feedback) { feedback.textContent = ""; }
}

function renderAgentEditorVoice() {
  const form = document.getElementById("agent-editor-form"), draft = agentVoiceDraft;
  if (!form || !draft) { return; }
  const { speech_model: model, speech_voice: voice } = form.elements;
  const models = Array.from(document.getElementById("tts-model").options).filter(option => option.value !== "disabled");
  model.replaceChildren(new Option(t("agent_voice_inherit"), ""), ...models.map(option => {
    const copy = new Option(option.textContent, option.value);
    copy.disabled = localOnly() && cloudSpeech(copy.value);
    return copy;
  }));
  if (draft.model && !models.some(option => option.value === draft.model)) {
    const unavailable = new Option(draft.model, draft.model);
    unavailable.disabled = true;
    model.add(unavailable);
  }
  model.value = draft.model;
  setSpeechVoiceOptions(voice, draft.model, draft.voice);
  refreshAgentVoiceFields(form);
}

function canSelectAgentVoice(form) {
  const { speech_model: model, speech_voice: voice } = form.elements;
  return !model.selectedOptions[0]?.disabled && Boolean(voice.value) && !voice.selectedOptions[0]?.disabled;
}

function refreshAgentVoiceFields(form) {
  const { speech_model: model, speech_voice: voice } = form.elements;
  const custom = Boolean(model.value);
  model.disabled = agentSpeechProfiles === null || agentEditorSaving;
  voice.disabled = model.disabled || !custom;
  document.getElementById("agent-voice-picker").hidden = !custom;
  document.getElementById("agent-voice-cloud").hidden = !cloudSpeech(model.value);
  const preview = document.getElementById("agent-voice-preview");
  preview.hidden = !custom;
  preview.disabled = voice.disabled || !canSelectAgentVoice(form) || !isVoiceEnabled({ ...agentVoiceDraft, exact: true });
}

function agentVoiceChange() {
  const draft = agentVoiceDraft;
  if (!draft || agentSpeechProfiles === null) { return undefined; }
  const saved = agentSpeechProfiles.get(draft.agentId);
  if ((saved?.model || "") === draft.model && (saved?.voice || "") === draft.voice) { return undefined; }
  if (!draft.model) { return null; }
  if (!canSelectAgentVoice(document.getElementById("agent-editor-form"))) { throw new Error("Voice unavailable"); }
  return { model: draft.model, voice: draft.voice };
}

async function saveAgentVoice(agentId, selection) {
  const options = selection ? {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(selection),
  } : { method: "DELETE" };
  try {
    const res = await areaFetch("/api/agents/" + encodeURIComponent(agentId) + "/speech", options);
    if (!res.ok) { throw new Error("Voice update failed"); }
    const { profile } = await safeJson(res);
    if (profile === undefined) { throw new Error("Voice update unconfirmed"); }
    agentSpeechProfiles ??= new Map();
    if (profile) { agentSpeechProfiles.set(agentId, profile); }
    else { agentSpeechProfiles.delete(agentId); }
    if (currentTurns.length) { renderChatStream(); }
  } catch (_e) {
    throw new Error(t("agent_voice_save_error"));
  }
}

function bindAgentEditorVoice(form) {
  const { speech_model: model, speech_voice: voice } = form.elements;
  const status = document.getElementById("agent-voice-feedback");
  model.addEventListener("change", function () {
    agentVoiceDraft.model = model.value;
    setSpeechVoiceOptions(voice, model.value);
    agentVoiceDraft.voice = model.value ? voice.value : "";
    refreshAgentVoiceFields(form);
    status.textContent = "";
  });
  voice.addEventListener("change", function () {
    agentVoiceDraft.voice = voice.value;
    refreshAgentVoiceFields(form);
    status.textContent = "";
  });
  document.getElementById("agent-voice-preview").addEventListener("click", async function () {
    const draft = { ...agentVoiceDraft, exact: true };
    status.textContent = "";
    if (!await previewVoice(draft) && draft.agentId === agentVoiceDraft.agentId && draft.model === agentVoiceDraft.model && draft.voice === agentVoiceDraft.voice) {
      status.textContent = t("agent_voice_unavailable");
    }
  });
}

async function playSpeechResponse(res, onDone, isCurrent, onPlaying) {
  if (!res.ok || !isCurrent()) { return false; }
  const blob = await res.blob();
  if (!blob.size || !isCurrent()) { return false; }
  activeAudioUrl = URL.createObjectURL(blob);
  activeAudio = new Audio(activeAudioUrl);
  const finish = function () {
    if (!isCurrent()) { return; }
    stopActiveAudio();
    onDone?.();
  };
  activeAudio.onended = activeAudio.onerror = finish;
  activeAudio.onplaying = () => { if (isCurrent()) { onPlaying?.(); } };
  if (typeof connectAmbientAudio === "function") { connectAmbientAudio(activeAudio); }
  try { await activeAudio.play(); } catch (_e) { finish(); }
  return true;
}

async function speakVoiceReply(rawText, onDone, agentId) {
  const clean = stripMarkdownForSpeech(rawText);
  if (!clean) { onDone?.(); return; }
  const liveOn = typeof liveVoiceOpen !== "undefined" && liveVoiceOpen;
  const muted = liveOn && liveVoiceSpeakerMuted;
  if (liveOn) { setLiveVoiceState(muted ? "idle" : "synthesizing", clean.slice(0, 320)); }
  if (muted) { onDone?.(); return; }

  stopActiveAudio();
  const operation = speechOp, version = areaVersion, profile = speechProfileFor(agentId);
  const isCurrent = () => operation === speechOp && version === areaVersion;
  const onPlaying = () => { if (liveOn && liveVoiceOpen) { setLiveVoiceState("speaking"); } };
  const language = typeof activeLanguage === "string" ? activeLanguage : "en";
  if (isVoiceEnabled(profile)) {
    try {
      if (await playSpeechResponse(await requestSpeech(profile, clean, language), onDone, isCurrent, onPlaying)) { return; }
    } catch (_e) {}
  }
  if (!isCurrent()) { return; }
  if (profile.exact) {
    const message = t("agent_voice_play_error");
    if (liveOn) { setLiveVoiceState("idle", message); }
    else { showToast(message); }
  } else {
    try {
      const system = { model: "system", voice: "default", exact: false, replyAgentId: agentId };
      if (await playSpeechResponse(await requestSpeech(system, clean, language), onDone, isCurrent, onPlaying)) { return; }
    } catch (_e) {}
  }
  if (isCurrent()) { onDone?.(); }
}
"""
