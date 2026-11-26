"""Agent-specific speech preferences and shared speech request helpers."""

AGENT_VOICE_SCRIPT: str = r"""
let agentSpeechProfiles = null, agentVoiceDraft = null, agentVoiceBusy = false;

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
  renderAgentVoiceSettings();
  if (currentTurns.length) { renderChatStream(); }
}

function setAgentVoiceDraft(agentId) {
  const saved = agentSpeechProfiles?.get(agentId);
  agentVoiceDraft = { agentId, model: saved?.model || "", voice: saved?.voice || "" };
}

function renderAgentVoiceSettings() {
  const form = document.getElementById("agent-voice-form");
  if (!form) { return; }
  const { agent, model, voice } = form.elements;
  if (!agentTeam.some(item => item.id === agentVoiceDraft?.agentId)) {
    setAgentVoiceDraft(agentTeam.find(item => item.id === activeAgentId)?.id || agentTeam[0]?.id || "");
  }
  const draft = agentVoiceDraft;
  agent.replaceChildren(...agentTeam.map(item => new Option(item.name, item.id)));
  agent.value = draft.agentId;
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
  refreshAgentVoiceControls(form);
}

function agentVoiceStatus(message) {
  document.getElementById("agent-voice-status").textContent = message ? t(message) : "";
}

function refreshAgentVoiceControls(form) {
  const { agent, model, voice } = form.elements, draft = agentVoiceDraft;
  const ready = agentSpeechProfiles !== null && Boolean(agent.value), custom = Boolean(model.value);
  const saved = agentSpeechProfiles?.get(agent.value);
  const changed = (saved?.model || "") !== model.value || (custom && saved?.voice !== voice.value);
  const selectable = !custom || (!model.selectedOptions[0]?.disabled && Boolean(voice.value) && !voice.selectedOptions[0]?.disabled);
  agent.disabled = !ready || agentVoiceBusy;
  model.disabled = agent.disabled;
  voice.disabled = agent.disabled || !custom;
  document.getElementById("agent-voice-picker").hidden = !custom;
  const preview = document.getElementById("agent-voice-preview");
  preview.hidden = !custom;
  preview.disabled = agent.disabled || !selectable || !isVoiceEnabled({ ...draft, exact: true });
  document.getElementById("agent-voice-cloud").hidden = !cloudSpeech(model.value);
  document.getElementById("agent-voice-save").disabled = agent.disabled || !changed || !selectable;
}

async function saveAgentVoice(form) {
  const save = document.getElementById("agent-voice-save");
  if (save.disabled || agentVoiceBusy) { return; }
  const { agentId, model, voice } = agentVoiceDraft;
  const selection = model ? { model, voice } : null;
  const options = selection ? {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(selection),
  } : { method: "DELETE" };
  agentVoiceBusy = true;
  refreshAgentVoiceControls(form);
  agentVoiceStatus("");
  try {
    const res = await areaFetch("/api/agents/" + encodeURIComponent(agentId) + "/speech", options);
    if (!res.ok) { throw new Error("Voice preferences could not be saved"); }
    const { profile } = await safeJson(res);
    if (profile === undefined) { throw new Error("Voice preferences were not confirmed"); }
    agentSpeechProfiles ??= new Map();
    if (profile) { agentSpeechProfiles.set(agentId, profile); }
    else { agentSpeechProfiles.delete(agentId); }
    agentVoiceStatus("agent_voice_saved");
    if (currentTurns.length) { renderChatStream(); }
  } catch (_e) {
    agentVoiceStatus("agent_voice_save_error");
  } finally {
    agentVoiceBusy = false;
    refreshAgentVoiceControls(form);
  }
}

function bindAgentVoiceSettings() {
  const form = document.getElementById("agent-voice-form");
  if (!form) { return; }
  const { agent, model, voice } = form.elements;
  agent.addEventListener("change", function () {
    setAgentVoiceDraft(agent.value);
    renderAgentVoiceSettings();
    agentVoiceStatus("");
  });
  model.addEventListener("change", function () {
    agentVoiceDraft.model = model.value;
    setSpeechVoiceOptions(voice, model.value);
    agentVoiceDraft.voice = model.value ? voice.value : "";
    refreshAgentVoiceControls(form);
    agentVoiceStatus("");
  });
  voice.addEventListener("change", function () {
    agentVoiceDraft.voice = voice.value;
    refreshAgentVoiceControls(form);
    agentVoiceStatus("");
  });
  form.addEventListener("submit", function (event) { event.preventDefault(); saveAgentVoice(form); });
  document.getElementById("agent-voice-preview").addEventListener("click", async function () {
    const draft = { ...agentVoiceDraft, exact: true };
    agentVoiceStatus("");
    if (!await previewVoice(draft) && draft.agentId === agentVoiceDraft.agentId && draft.model === agentVoiceDraft.model && draft.voice === agentVoiceDraft.voice) {
      agentVoiceStatus("agent_voice_play_error");
    }
  });
  renderAgentVoiceSettings();
}

async function playSpeechResponse(res, onDone, isCurrent) {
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
  if (typeof connectAmbientAudio === "function") { connectAmbientAudio(activeAudio); }
  try { await activeAudio.play(); } catch (_e) { finish(); }
  return true;
}

async function speakVoiceReply(rawText, onDone, agentId) {
  const clean = stripMarkdownForSpeech(rawText);
  if (!clean) { onDone?.(); return; }
  const liveOn = typeof liveVoiceOpen !== "undefined" && liveVoiceOpen;
  const muted = liveOn && liveVoiceSpeakerMuted;
  if (liveOn) { setLiveVoiceState(muted ? "idle" : "speaking", clean.slice(0, 320)); }
  if (muted) { onDone?.(); return; }

  stopActiveAudio();
  const operation = speechOp, version = areaVersion, profile = speechProfileFor(agentId);
  const isCurrent = () => operation === speechOp && version === areaVersion;
  const language = typeof activeLanguage === "string" ? activeLanguage : "en";
  if (isVoiceEnabled(profile)) {
    try {
      if (await playSpeechResponse(await requestSpeech(profile, clean, language), onDone, isCurrent)) { return; }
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
      if (await playSpeechResponse(await requestSpeech(system, clean, language), onDone, isCurrent)) { return; }
    } catch (_e) {}
  }
  if (isCurrent()) { onDone?.(); }
}
"""
