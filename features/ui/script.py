"""Client-side JavaScript for the Google Stitch AI Engineering Knowledge Engine UI."""

from features.ui.advisor_script import ADVISOR_SCRIPT
from features.ui.agent_script import AGENT_SCRIPT
from features.ui.ambient_script import AMBIENT_SCRIPT
from features.ui.backup_script import BACKUP_SCRIPT
from features.ui.budget_script import BUDGET_SCRIPT
from features.ui.chat_actions import CHAT_ACTIONS_SCRIPT
from features.ui.chat_script import CHAT_SCRIPT
from features.ui.compliance_script import COMPLIANCE_SCRIPT
from features.ui.graph_script import GRAPH_SCRIPT
from features.ui.i18n_script import I18N_SCRIPT
from features.ui.install_script import INSTALL_SCRIPT
from features.ui.interaction_script import INTERACTION_SCRIPT
from features.ui.keys_script import KEYS_SCRIPT
from features.ui.library_script import LIBRARY_SCRIPT
from features.ui.onboarding_script import ONBOARDING_SCRIPT
from features.ui.privacy_script import PRIVACY_SCRIPT
from features.ui.scope_script import SCOPE_SCRIPT
from features.ui.settings_script import SETTINGS_SCRIPT
from features.ui.shared_ui_script import SHARED_UI_SCRIPT
from features.ui.stream_script import STREAM_SCRIPT
from features.ui.studio_script import STUDIO_SCRIPT
from features.ui.theme_script import THEME_SCRIPT
from features.ui.topics_script import TOPICS_SCRIPT
from features.ui.ux_bundle_script import UX_BUNDLE_SCRIPT
from features.ui.workspace_menu_script import WORKSPACE_MENU_SCRIPT

CLIENT_SCRIPT: str = (
    r"""<script>
const resultsEl = document.getElementById("results"), tutorEl = document.getElementById("tutor"), queryEl = document.getElementById("query"), providerEl = document.getElementById("provider"), modelEl = document.getElementById("model"), apiKeyEl = document.getElementById("api-key"), askTutorToggle = document.getElementById("ask-tutor-toggle"), promptBox = document.getElementById("prompt-container"), submitBtn = document.getElementById("prompt-submit-btn"), chunksHeader = document.getElementById("chunks-header"), chunksTitle = document.getElementById("chunks-title"), settingsModal = document.getElementById("settings-modal"), onboardingModal = document.getElementById("onboarding-modal"), uploadModal = document.getElementById("upload-modal"), micBtn = document.getElementById("mic-btn");
let selectedTag = null, isActiveView = false, activeController = null, activeRequestId = null, chunksCollapsed = true, chunkCount = 0, activeRecognition = null;
const NON_CHAT_RE = /^(nomic-embed|mxbai-embed|bge-|all-minilm|text-embedding|mistral-embed|whisper|phonon|kokoro|piper|tts-)|embed/i;
const SPARKLE_SVG = "<svg aria-hidden='true' class='w-4 h-4 shrink-0' viewBox='0 0 24 24' fill='currentColor'><path d='M12 2L14.6 9.4L22 12L14.6 14.6L12 22L9.4 14.6L2 12L9.4 9.4L12 2Z'/></svg>";
const PROVIDER_LABELS = { builtin: "Built-in Private AI", ollama: "Ollama (Local)", custom: "Custom / Gateway", openai: "OpenAI", gemini: "Gemini", anthropic: "Anthropic", kimi: "Kimi", deepseek: "DeepSeek", xai: "xAI", mistral: "Mistral" };
const PROVIDER_ORDER = ["builtin", "ollama", "custom", "openai", "gemini", "anthropic", "kimi", "deepseek", "xai", "mistral"];
function isLocalProvider(p) { return p === "builtin" || p === "ollama" || (p === "custom" && typeof isCustomLocalEndpoint === "function" && isCustomLocalEndpoint()); }
let appKeyStatus = {}, loadModelsOp = 0, modelUserSelected = false;
async function safeJson(res) { try { return await res.json(); } catch (_e) { return {}; } }
function safeStorageGet(k, fb) { try { const v = localStorage.getItem(k); return v !== null ? v : (fb === undefined ? null : fb); } catch (_e) { return fb === undefined ? null : fb; } }
function safeStorageSet(k, v) { try { localStorage.setItem(k, v); } catch (_e) {} }
function safeStorageRemove(k) { try { localStorage.removeItem(k); } catch (_e) {} }
function getApiKey() { return apiKeyEl.value.trim(); }
function hasSavedKey(provider) { return Boolean(appKeyStatus[provider] && appKeyStatus[provider].configured); }
function escapeHtml(value) { return String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;"); }
"""
    + SHARED_UI_SCRIPT
    + SETTINGS_SCRIPT
    + I18N_SCRIPT
    + KEYS_SCRIPT
    + THEME_SCRIPT
    + AMBIENT_SCRIPT
    + ONBOARDING_SCRIPT
    + TOPICS_SCRIPT
    + WORKSPACE_MENU_SCRIPT
    + LIBRARY_SCRIPT
    + CHAT_SCRIPT
    + CHAT_ACTIONS_SCRIPT
    + STREAM_SCRIPT
    + STUDIO_SCRIPT
    + AGENT_SCRIPT
    + GRAPH_SCRIPT
    + INTERACTION_SCRIPT
    + SCOPE_SCRIPT
    + PRIVACY_SCRIPT
    + COMPLIANCE_SCRIPT
    + ADVISOR_SCRIPT
    + BUDGET_SCRIPT
    + BACKUP_SCRIPT
    + INSTALL_SCRIPT
    + UX_BUNDLE_SCRIPT
    + r"""
function syncChunksToggle(tutorActive) {
  chunksHeader.classList.toggle("hidden", !tutorActive || chunkCount === 0); chunksHeader.classList.toggle("flex", tutorActive && chunkCount > 0);
  chunksTitle.textContent = (chunksCollapsed ? "▸ " : "▾ ") + t("chat_passages_n", { n: chunkCount });
  resultsEl.classList.toggle("hidden", tutorActive && chunksCollapsed);
}
function setLoadingState(loading) {
  promptBox.className = loading ? "is-loading w-full rounded-full bg-[#0B1020] shadow-[inset_0_0_0_1px_#4BB8E8,0_0_20px_rgba(75,184,232,0.22)] flex items-center py-3 px-4 gap-3 transition-all duration-200" : "w-full rounded-full bg-[#0B1020] shadow-[inset_0_0_0_1px_rgba(238,242,248,0.16)] focus-within:shadow-[inset_0_0_0_1px_#4BB8E8] flex items-center py-3 px-4 gap-3 transition-all duration-200";
  if (typeof autoResizeQuery === "function") { autoResizeQuery(); }
  if (!submitBtn) { return; }
  if (loading) {
    submitBtn.type = "button"; submitBtn.innerHTML = STOP_SVG;
    submitBtn.setAttribute("aria-label", t("stop_generating")); submitBtn.title = t("stop_generating");
    submitBtn.className = "w-9 h-9 rounded-full bg-[#04060F] border border-[#4BB8E8] text-[#4BB8E8] hover:bg-[#4BB8E8]/15 active:scale-95 flex items-center justify-center shrink-0 transition";
  } else {
    submitBtn.type = "submit"; submitBtn.textContent = "↑";
    submitBtn.setAttribute("aria-label", t("submit_query")); submitBtn.title = t("submit_query");
    submitBtn.className = "w-9 h-9 rounded-full bg-[#4BB8E8] text-[#04060F] hover:brightness-110 active:scale-95 flex items-center justify-center text-base font-semibold shrink-0 transition";
    if (typeof syncVoiceWaveButtons === "function") { syncVoiceWaveButtons(); }
  }
}
function setViewMode(active, hideDock) {
  if (typeof closeWorkBoardView === "function") { closeWorkBoardView(); }
  if (typeof closeFocusView === "function") { closeFocusView(); }
  if (typeof closeImpactView === "function") { closeImpactView(); }
  if (typeof closeWorkflowsView === "function") { closeWorkflowsView(); }
  if (typeof setAmbientDimmed === "function") { setAmbientDimmed(Boolean(active)); }
  const shell = document.getElementById("workspace-shell"), dock = document.getElementById("search-dock"), stream = document.getElementById("active-stream"), gv = document.getElementById("graph-view"), fv = document.getElementById("center-file-view");
  shell.classList.remove("hidden"); if (gv) { gv.classList.add("hidden"); } if (fv) { fv.hidden = true; }
  queryEl.placeholder = active ? t("ask_followup") : defaultPlaceholder;
  const chatLayout = Boolean(active && !hideDock);
  const applyLayout = function () {
    shell.className = chatLayout ? "flex flex-col w-full h-screen overflow-hidden items-center" : (active ? "flex flex-col w-full flex-1 items-center px-4 sm:px-6" : "flex flex-col w-full flex-1 justify-center items-center px-4 sm:px-6");
    stream.className = chatLayout ? "flex w-full flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 pt-8 pb-10 flex-col items-center gap-8 outline-none chat-scroll-mask" : ((active ? "flex " : "hidden ") + "w-full max-w-3xl flex-1 pt-8 pb-16 flex-col gap-8 outline-none");
    dock.className = chatLayout ? "chat-dock shrink-0 z-30 w-full max-w-3xl px-4 sm:px-6 pb-6 pt-2 flex flex-col items-center" : (active ? "hidden" : "w-full max-w-3xl mx-auto flex flex-col items-center justify-center relative z-30");
    document.getElementById("hero-heading").classList.toggle("hidden", active); document.getElementById("seed-chips").classList.toggle("hidden", active || Boolean(typeof freeChatMode !== "undefined" && freeChatMode));
    if (typeof syncCenterTabbarVisibility === "function") { syncCenterTabbarVisibility(!hideDock); }
  };
  if (isActiveView === active) { applyLayout(); if (typeof updateTopbarContext === "function") { updateTopbarContext(); } return Promise.resolve(); }
  isActiveView = active;
  return withViewTransition(applyLayout, active ? stream : queryEl).finally(function () { if (typeof updateTopbarContext === "function") { updateTopbarContext(); } });
}
async function toggleDictation() {
  if (typeof toggleVoiceCapture === "function") { return toggleVoiceCapture("main"); }
  if (activeRecognition) { activeRecognition.stop(); activeRecognition = null; return; }
  const policyVersion = areaVersion;
  try {
    const response = await areaFetch("/api/workspace");
    if (!response.ok) { throw new Error("Refresh the workspace before starting dictation."); }
    const data = await safeJson(response);
    if (policyVersion !== areaVersion) { return; }
    applyWorkspacePayload(data);
  } catch (error) { areaStatus(error.message); return; }
  if (window.realmLocalSttAvailable && typeof toggleLocalWhisperDictation === "function") { toggleLocalWhisperDictation(); return; }
  if (localOnly()) { areaStatus(t("st_dict_locked")); return; }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { areaStatus(t("st_dict_unavail")); return; }
  const rec = new SR(), version = areaVersion; activeRecognition = rec;
  micBtn.setAttribute("aria-pressed", "true"); micBtn.className = "w-9 h-9 rounded-full text-[#4BB8E8] bg-[#4BB8E8]/15 animate-pulse flex items-center justify-center shrink-0 transition";
  rec.onresult = function (e) { if (version !== areaVersion) { return; } const t = e.results[0] && e.results[0][0] ? e.results[0][0].transcript : ""; if (t) { queryEl.value = (queryEl.value ? queryEl.value + " " : "") + t; if (typeof autoResizeQuery === "function") { autoResizeQuery(); } queryEl.focus(); } };
  rec.onend = function () { activeRecognition = null; micBtn.setAttribute("aria-pressed", "false"); micBtn.className = "w-9 h-9 rounded-full text-[#A0B0C8] hover:text-[#EEF2F8] hover:bg-[#EEF2F8]/10 flex items-center justify-center shrink-0 transition"; if (typeof voiceLoopEnabled !== "undefined" && voiceLoopEnabled && queryEl.value.trim()) { askTutor(); } };
  rec.onerror = function () { activeRecognition = null; micBtn.setAttribute("aria-pressed", "false"); micBtn.className = "w-9 h-9 rounded-full text-[#A0B0C8] hover:text-[#EEF2F8] hover:bg-[#EEF2F8]/10 flex items-center justify-center shrink-0 transition"; };
  rec.start();
}
function syncModelMirrors() {
  if (typeof syncModelSelectWidth === "function") { syncModelSelectWidth(modelEl); }
  for (const id of ["settings-model", "onboarding-model"]) {
    const mirror = document.getElementById(id);
    if (mirror) { mirror.innerHTML = modelEl.innerHTML; if (modelEl.selectedIndex >= 0) { mirror.selectedIndex = modelEl.selectedIndex; } mirror.disabled = modelEl.disabled; }
  }
  if (typeof syncCopilotControls === "function") { syncCopilotControls(); }
}
function selectActiveModel(value, optProvider) {
  if (!value) { return; }
  modelUserSelected = true;
  if (optProvider && optProvider !== providerEl.value && (!localOnly() || isLocalProvider(optProvider))) {
    providerEl.value = optProvider; document.getElementById("onboarding-provider").value = optProvider;
    syncProviderPrivacyUI(optProvider, "settings-privacy-notice", "settings-api-key-group");
    syncProviderPrivacyUI(optProvider, "onboarding-privacy-notice", "onboarding-api-key-group");
    syncKeyStatusUI();
  }
  const prov = providerEl.value;
  const exact = Array.from(modelEl.options).find(function (o) { return o.value === value && o.dataset.provider === prov; });
  if (exact) { modelEl.selectedIndex = exact.index; } else { modelEl.value = value; }
  safeStorageSet("preferred_provider", prov);
  safeStorageSet("preferred_model", value);
  safeStorageSet("preferred_model:" + prov, value);
  if (isLocalProvider(prov)) { safeStorageSet("preferred_local_model", value); }
  if (typeof workspaceConfig === "object" && workspaceConfig) { workspaceConfig.preferred_provider = prov; workspaceConfig.preferred_model = value; }
  if (typeof persistAppearancePatch === "function") { persistAppearancePatch({ preferred_provider: prov, preferred_model: value }); }
  syncModelMirrors(); if (typeof syncOfflineStatusChrome === "function") { syncOfflineStatusChrome(); }
}
async function fetchProviderChatModels(provider) {
  const apiKey = provider === providerEl.value ? getApiKey() : "";
  const res = await areaFetch("/api/models?provider=" + encodeURIComponent(provider), { headers: apiKey ? { "x-api-key": apiKey } : {} });
  if (!res.ok) { return []; }
  const data = await safeJson(res);
  return (data.chat_models || data.models || []).filter(function (m) { return !NON_CHAT_RE.test(m) && (!localOnly() || provider === "builtin" || !/cloud/i.test(m)); });
}
async function loadModels() {
  const op = ++loadModelsOp, version = areaVersion, prevModel = modelUserSelected ? modelEl.value : "";
  const wsProv = (typeof workspaceConfig !== "undefined" && workspaceConfig && workspaceConfig.preferred_provider) || "", wsModel = (typeof workspaceConfig !== "undefined" && workspaceConfig && workspaceConfig.preferred_model) || "";
  const savedProv = wsProv || safeStorageGet("preferred_provider");
  if (!modelUserSelected && savedProv && PROVIDER_ORDER.includes(savedProv) && savedProv !== providerEl.value && (!localOnly() || isLocalProvider(savedProv)) && (isLocalProvider(savedProv) || hasSavedKey(savedProv) || (savedProv === "custom" && Boolean(workspaceConfig && workspaceConfig.custom_base_url)))) {
    providerEl.value = savedProv;
    const obP = document.getElementById("onboarding-provider"); if (obP) { obP.value = savedProv; }
    syncProviderPrivacyUI(savedProv, "settings-privacy-notice", "settings-api-key-group");
    syncProviderPrivacyUI(savedProv, "onboarding-privacy-notice", "onboarding-api-key-group");
  }
  const activeProv = providerEl.value;
  const providers = localOnly() ? (isLocalProvider("custom") ? ["builtin", "ollama", "custom"] : ["builtin", "ollama"]) : PROVIDER_ORDER.filter(function (p) { return isLocalProvider(p) || p === activeProv || hasSavedKey(p); });
  const lists = await Promise.all(providers.map(function (p) { return fetchProviderChatModels(p).catch(function () { return []; }); }));
  if (op !== loadModelsOp || version !== areaVersion) { return; }
  modelEl.replaceChildren();
  const grouped = providers.length > 1;
  let activeModels = [];
  providers.forEach(function (prov, idx) {
    const models = lists[idx] || [];
    if (prov === activeProv) { activeModels = models; }
    if (!models.length) { return; }
    const container = grouped ? document.createElement("optgroup") : modelEl;
    if (grouped) { container.label = PROVIDER_LABELS[prov] || prov; modelEl.appendChild(container); }
    for (const model of models) {
      const opt = document.createElement("option");
      opt.value = model; opt.textContent = (prov === "builtin" && typeof formatBuiltinModelLabel === "function") ? formatBuiltinModelLabel(model) : model; opt.dataset.provider = prov; opt.className = "bg-[#0B1020] text-[#EEF2F8]";
      container.appendChild(opt);
    }
  });
  const pool = activeModels.length ? activeModels : (lists.find(function (l) { return l.length; }) || []);
  const preferred = (wsProv === activeProv && wsModel ? wsModel : null) || safeStorageGet("preferred_model:" + activeProv) || (savedProv === activeProv ? (wsModel || safeStorageGet("preferred_model")) : null) || (isLocalProvider(activeProv) ? safeStorageGet("preferred_local_model") : null);
  const chosen = (prevModel && !NON_CHAT_RE.test(prevModel) && pool.includes(prevModel)) ? prevModel : ((preferred && pool.includes(preferred) ? preferred : null) || pool[0] || "");
  if (!modelEl.options.length) {
    const emptyOpt = document.createElement("option");
    emptyOpt.value = ""; emptyOpt.disabled = true; emptyOpt.selected = true;
    emptyOpt.textContent = typeof t === "function" ? t("no_models_avail") : "No models discovered";
    modelEl.appendChild(emptyOpt);
  } else {
    const match = Array.from(modelEl.options).find(function (o) { return o.value === chosen && o.dataset.provider === activeProv; }) || Array.from(modelEl.options).find(function (o) { return o.value === chosen; });
    if (match) { modelEl.selectedIndex = match.index; }
  }
  syncModelMirrors();
}
function setActiveTag(tag) { selectedTag = tag; renderLibraryTopics(); }
function renderResults(results, tutorActive) {
  resultsEl.innerHTML = ""; chunkCount = (results || []).length; syncChunksToggle(Boolean(tutorActive));
  document.getElementById("stream-divider").classList.toggle("hidden", !tutorEl.innerHTML || chunkCount === 0);
}
function renderTutor(tutor) { if (!tutor) { tutorEl.innerHTML = ""; document.getElementById("stream-divider").classList.add("hidden"); } }
function cancelBackendRequest(reqId) {
  if (!reqId) { return; }
  fetch("/api/requests/" + encodeURIComponent(reqId) + "/cancel", { method: "POST", keepalive: true }).catch(function () {});
}
function abortActiveRequest() {
  ++currentScrollId;
  if (activeRequestId) { cancelBackendRequest(activeRequestId); activeRequestId = null; }
  if (activeController) { activeController.abort(); activeController = null; }
  if (typeof clearWorkingChats === "function") { clearWorkingChats(); }
  setLoadingState(false);
}
function stopActiveRequest() {
  if (!activeController && !activeRequestId) { return; }
  abortActiveRequest();
  let changed = false;
  currentTurns.forEach(function (turn) {
    if (turn.loadingTutor) {
      turn.loadingTutor = false; turn.stopped = true;
      if (turn.streamingText && turn.streamingText.trim()) {
        turn.tutor = { answer: turn.streamingText.trim(), cited_titles: [], knowledge_gap_detected: false, recommended_topics: [] };
      }
      changed = true;
    }
  });
  if (changed) { renderChatStream(); }
  if (queryEl) { queryEl.focus(); }
}
function resetHome() { activeScope = { subfolder: null, doc_id: null }; renderScopeChoices(); if (typeof resetXrayOverrides === "function") { resetXrayOverrides(); } if (typeof clearActiveSlashRecipe === "function") { clearActiveSlashRecipe(); } abortActiveRequest(); if (activeRecognition) { activeRecognition.abort(); activeRecognition = null; } stopActiveAudio(); stopGraphSimulation(); currentChatId = null; currentTurns = []; if (typeof activeAttachedNotes !== "undefined") { activeAttachedNotes = []; lastContextUsage = null; } if (typeof renderAttachedChips === "function") { renderAttachedChips(); } if (typeof restoreDefaultAgent === "function") { restoreDefaultAgent(); } document.getElementById("chat-stream").replaceChildren(); queryEl.value = ""; if (typeof autoResizeQuery === "function") { autoResizeQuery(); } setActiveTag(null); setViewMode(false); renderTutor(null); renderResults([], false); renderRecentChats(); if (typeof syncCenterChatTab === "function") { syncCenterChatTab("", ""); } if (typeof syncInspectorSidebar === "function") { syncInspectorSidebar(); } if (typeof IS_EMBED === "undefined" || !IS_EMBED) { queryEl.focus(); } }
async function runSearch(withTutor, opts) {
  if (typeof consumeVoicePromptFlag === "function") { consumeVoicePromptFlag("main"); } const opt = opts || {}, version = areaVersion, recipe = !opt.instructionPrefix && typeof consumeActiveSlashRecipe === "function" ? consumeActiveSlashRecipe() : null;
  let q = (opt.displayQuery !== undefined ? String(opt.displayQuery) : queryEl.value).trim();
  const effInstr = String(opt.instructionPrefix || (recipe && recipe.prefix) || "").trim();
  if (!q && recipe) {
    q = typeof standaloneRecipeQuery === "function" ? standaloneRecipeQuery(recipe) : "";
    if (!q) { if (typeof setActiveSlashRecipe === "function") { setActiveSlashRecipe(recipe); } queryEl.focus(); return; }
  }
  const effAgentId = opt.agentId || (typeof resolveMentionedAgent === "function" && resolveMentionedAgent(q)) || (typeof activeAgentId !== "undefined" && activeAgentId) || "saga", effAgentName = typeof agentNameById === "function" ? agentNameById(effAgentId) : activeAgentName();
  const useTutor = appliedRunMode !== "search" && (withTutor !== undefined ? withTutor : (askTutorToggle.checked && q.length > 0));
  abortActiveRequest();
  if (areaSwitching) { return; }
  if (!q && !selectedTag) { resetHome(); return; }
  if (!q && selectedTag) { await openLibraryCatalog(selectedTag); return; }
  if (!currentChatId) { currentChatId = newChatId(); }
  const runChatId = currentChatId;
  if (typeof syncCenterChatTab === "function") { syncCenterChatTab(runChatId, q.slice(0, 36)); }
  if (typeof setChatTabActivity === "function") { setChatTabActivity(runChatId, "working"); }
  const controller = new AbortController(), reqId = "req-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8);
  activeController = controller; activeRequestId = reqId; renderTutor(null); renderResults([], false);
  const pendingTurn = { query: q, tag: selectedTag, ask_tutor: Boolean(useTutor), loadingTutor: Boolean(useTutor), agent_id: effAgentId, agent_name: effAgentName, tutor: null, results: [], collapsed: Boolean(useTutor), top_k: ragConfig.top_k, retrieval_mode: ragConfig.retrieval_mode, rrf_k: ragConfig.rrf_k, temperature: ragConfig.temperature };
  currentTurns.push(pendingTurn);
  const turnIdx = currentTurns.length - 1; queryEl.value = ""; if (typeof autoResizeQuery === "function") { autoResizeQuery(); } setViewMode(true); setLoadingState(true); renderChatStream();
  const newTurnEl = document.getElementById("turn-" + turnIdx); if (newTurnEl) { scrollIntoViewAsync(newTurnEl, { behavior: "smooth", block: "start" }); }
  try {
    const apiKey = getApiKey(), headers = Object.assign({ "Content-Type": "application/json", "x-request-id": reqId }, apiKey ? { "x-api-key": apiKey } : {});
    const useWeb = Boolean(typeof webSearchForMessage !== "undefined" && webSearchForMessage && !localOnly() && workspaceConfig && workspaceConfig.web_search_enabled);
    const turnBody = { subfolder: activeScope.subfolder, doc_id: activeScope.doc_id, query: q, tag: selectedTag, ask_tutor: Boolean(useTutor), use_web_search: useWeb, free_chat: Boolean(typeof freeChatMode !== "undefined" && freeChatMode), format_id: (typeof pinnedFormatId !== "undefined" && pinnedFormatId) || null, agent_id: effAgentId, instruction_prefix: effInstr, provider: providerEl.value, model: modelEl.value.trim() || null, api_key: apiKey || null, top_k: ragConfig.top_k, retrieval_mode: ragConfig.retrieval_mode, rrf_k: ragConfig.rrf_k, temperature: ragConfig.temperature, muted_doc_ids: typeof xrayMutedDocs !== "undefined" ? xrayMutedDocs.slice() : [], pinned_doc_ids: typeof xrayPinnedDocs !== "undefined" ? xrayPinnedDocs.slice() : [] };
    if (useTutor && typeof runStreamingTurn === "function") {
      const outcome = await runStreamingTurn(currentChatId, turnBody, headers, controller.signal, pendingTurn, turnIdx, version);
      if (!outcome || !outcome.fallback) { return; }
    }
    const fastParams = new URLSearchParams({ q: q, ask_tutor: "false", use_web_search: String(useWeb), top_k: String(ragConfig.top_k), retrieval_mode: ragConfig.retrieval_mode, rrf_k: String(ragConfig.rrf_k), temperature: String(ragConfig.temperature) });
    for (const [key, value] of Object.entries(activeScope)) { if (value !== null) { fastParams.set(key, value); } }
    if (providerEl.value !== "ollama") { fastParams.set("retrieval_mode", "lexical"); }
    fastParams.set("provider", providerEl.value); fastParams.set("model", modelEl.value); if (selectedTag) { fastParams.set("tag", selectedTag); }
    const fastResponse = await areaFetch("/api/search?" + fastParams.toString(), { headers: headers, signal: controller.signal });
    if (fastResponse.status === 499 || controller.signal.aborted || version !== areaVersion) { return; }
    const fastData = await safeJson(fastResponse);
    if (!fastResponse.ok) { throw new Error(fastData.detail || "Search failed."); }
    if (controller.signal.aborted || version !== areaVersion) { return; }
    pendingTurn.results = fastData.results || []; pendingTurn.router_label = (fastData.rag_config && fastData.rag_config.router_label) || ""; renderChatStream();
    const sessionResponse = await areaFetch("/api/chats/" + encodeURIComponent(currentChatId) + "/turn", { method: "POST", headers: headers, signal: controller.signal, body: JSON.stringify(turnBody) });
    if (sessionResponse.status === 499 || controller.signal.aborted || version !== areaVersion) { return; }
    const session = await safeJson(sessionResponse);
    if (!sessionResponse.ok) { throw new Error(session.detail || "Answer failed."); }
    if (controller.signal.aborted || version !== areaVersion) { return; }
    const rLabel = (session.router_decision && session.router_decision.label) || pendingTurn.router_label || "";
    currentTurns = (session.turns || []).map(function (t, i) { return Object.assign({}, t, { router_label: i === turnIdx ? rLabel : (currentTurns[i] && currentTurns[i].router_label) || "", collapsed: i === turnIdx ? Boolean(t.ask_tutor) : (currentTurns[i] ? currentTurns[i].collapsed : true) }); });
    renderChatStream(); await loadRecentChats(); refreshBudget();
  } catch (err) { if ((err && err.name === "AbortError") || controller.signal.aborted || version !== areaVersion) { return; } pendingTurn.loadingTutor = false; pendingTurn.isError = true; pendingTurn.tutor = { answer: err.message || "Request failed.", cited_titles: [], knowledge_gap_detected: false }; areaStatus(err.message || "Request failed."); renderChatStream(); refreshBudget(); }
  finally {
    if (typeof setChatTabActivity === "function") { setChatTabActivity(runChatId, (controller.signal.aborted || version !== areaVersion) ? "aborted" : "done"); }
    if (activeController === controller) { activeController = null; activeRequestId = null; setLoadingState(false); }
  }
}
async function askTutor() { askTutorToggle.checked = appliedRunMode !== "search"; await runSearch(askTutorToggle.checked); }
function submitQuery() { if (typeof tryExpandInlineSlashSubmit === "function" && tryExpandInlineSlashSubmit()) { return; } const hasRec = typeof activeSlashRecipe !== "undefined" && Boolean(activeSlashRecipe); if (queryEl.value.trim() || selectedTag || hasRec) { runSearch(askTutorToggle.checked && (queryEl.value.trim().length > 0 || hasRec)); } else { queryEl.focus(); } }
document.getElementById("search-form").addEventListener("submit", function (e) { e.preventDefault(); if (activeController) { stopActiveRequest(); return; } submitQuery(); }); document.getElementById("model-refresh").addEventListener("click", loadModels);
if (submitBtn) { submitBtn.addEventListener("click", function (e) { if (activeController) { e.preventDefault(); stopActiveRequest(); } }); }
document.addEventListener("keydown", function (e) { if (e.key === "Escape" && activeController && !document.querySelector("dialog[open]")) { stopActiveRequest(); } });
document.getElementById("chunks-toggle-btn").addEventListener("click", function () { chunksCollapsed = !chunksCollapsed; syncChunksToggle(true); });
document.getElementById("home-browse-btn").addEventListener("click", function () { setActiveTag(null); openLibraryCatalog(null); }); document.getElementById("more-ideas-btn").addEventListener("click", cycleIdeas);
document.getElementById("open-settings-btn").addEventListener("click", function () { openSettings(); }); document.getElementById("close-settings-modal").addEventListener("click", function () { settingsModal.close(); }); document.getElementById("save-workspace-btn").addEventListener("click", saveWorkspace);
document.getElementById("open-onboarding-btn").addEventListener("click", function () { settingsModal.close(); openOnboardingWizard(1); }); document.getElementById("close-onboarding-modal").addEventListener("click", function () { skipOnboardingWizard(); });
document.getElementById("onboarding-start-btn").addEventListener("click", function () { completeOnboarding(false); }); document.getElementById("onboarding-upload-btn").addEventListener("click", function () { completeOnboarding(true); });
const fileIn = document.getElementById("upload-file-input"), folderIn = document.getElementById("upload-folder-input"), dropzone = document.getElementById("upload-dropzone");
document.getElementById("prompt-upload-btn").addEventListener("click", function () { openUploadDialog(); }); document.getElementById("close-upload-modal").addEventListener("click", function () { stageUploadFiles([]); uploadModal.close(); });
document.getElementById("cancel-upload-btn").addEventListener("click", function () { stageUploadFiles([]); uploadModal.close(); }); document.getElementById("confirm-upload-btn").addEventListener("click", function () { uploadFiles(stagedFiles); });
fileIn.addEventListener("change", function () { if (fileIn.files && fileIn.files.length) { stageUploadFiles(fileIn.files); fileIn.value = ""; } });
if (folderIn) { folderIn.addEventListener("change", function () { if (folderIn.files && folderIn.files.length) { stageUploadFiles(folderIn.files); folderIn.value = ""; } }); }
dropzone.addEventListener("dragover", function (e) { e.preventDefault(); dropzone.classList.add("border-[#4BB8E8]"); }); dropzone.addEventListener("dragleave", function () { dropzone.classList.remove("border-[#4BB8E8]"); });
dropzone.addEventListener("drop", async function (e) { e.preventDefault(); dropzone.classList.remove("border-[#4BB8E8]"); const dropped = typeof extractDroppedFiles === "function" ? await extractDroppedFiles(e.dataTransfer) : Array.from((e.dataTransfer && e.dataTransfer.files) || []); if (dropped.length) { stageUploadFiles(dropped); } });
const setRevBtn = document.getElementById("settings-reveal-folder-btn"), setSynBtn = document.getElementById("settings-sync-folder-btn");
if (setRevBtn) { setRevBtn.textContent = revealFolderLabel(); setRevBtn.addEventListener("click", function () { revealWorkspaceFolder(""); }); }
if (setSynBtn) { setSynBtn.addEventListener("click", function () { syncWorkspaceFolder(false); }); }
document.getElementById("cfg-folder-select").addEventListener("change", function (e) { document.getElementById("cfg-knowledge-dir").value = e.target.value; syncFolderHelper(e.target.value, "cfg-folder-helper"); });
document.getElementById("onboarding-folder-select").addEventListener("change", function (e) { document.getElementById("onboarding-folder").value = e.target.value; syncFolderHelper(e.target.value, "onboarding-folder-helper"); });
document.getElementById("cfg-new-folder-btn").addEventListener("click", function () { if (settingsModal && settingsModal.open) { settingsModal.close(); } openNewAreaDialog(); });
document.getElementById("onboarding-new-folder-btn").addEventListener("click", function () { const sel = document.getElementById("onboarding-folder-select"), inp = document.getElementById("onboarding-folder"), creating = inp.classList.contains("hidden"); sel.classList.toggle("hidden", creating); inp.classList.toggle("hidden", !creating); if (creating) { inp.value = ""; syncFolderHelper("", "onboarding-folder-helper"); inp.focus(); } else { inp.value = sel.value; syncFolderHelper(sel.value, "onboarding-folder-helper"); sel.focus(); } });
document.getElementById("cfg-knowledge-dir").addEventListener("input", function (e) { syncFolderHelper(e.target.value, "cfg-folder-helper"); }); document.getElementById("onboarding-folder").addEventListener("input", function (e) { syncFolderHelper(e.target.value, "onboarding-folder-helper"); });
document.getElementById("rag-reset-btn").addEventListener("click", function () { ragConfig = { retrieval_mode: "hybrid", top_k: 5, rrf_k: 60, temperature: 0.2 }; syncRagStudioUI(); });
document.querySelectorAll("[data-retrieval-mode]").forEach(function (btn) { btn.addEventListener("click", function () { ragConfig.retrieval_mode = btn.getAttribute("data-retrieval-mode") || "hybrid"; syncRagStudioUI(); }); });
document.getElementById("rag-top-k").addEventListener("input", function (e) { ragConfig.top_k = Number(e.target.value); syncRagStudioUI(); }); document.getElementById("rag-rrf-k").addEventListener("input", function (e) { ragConfig.rrf_k = Number(e.target.value); syncRagStudioUI(); }); document.getElementById("rag-temperature").addEventListener("input", function (e) { ragConfig.temperature = Number(e.target.value); syncRagStudioUI(); });
document.getElementById("tts-model").addEventListener("change", function (e) { const m = e.target.value; safeStorageSet("preferred_tts_model", m); syncTtsVoices(); const v = (document.getElementById("tts-voice") || {}).value || ""; if (typeof workspaceConfig === "object" && workspaceConfig) { workspaceConfig.preferred_tts_model = m; workspaceConfig.preferred_tts_voice = v; } if (typeof persistAppearancePatch === "function") { persistAppearancePatch({ preferred_tts_model: m, preferred_tts_voice: v }); } }); document.getElementById("tts-voice").addEventListener("change", function (e) { const m = (document.getElementById("tts-model") || {}).value || "", v = e.target.value; safeStorageSet("preferred_tts_voice", v); if (m) { safeStorageSet("preferred_tts_voice:" + m, v); } if (typeof workspaceConfig === "object" && workspaceConfig) { workspaceConfig.preferred_tts_model = m; workspaceConfig.preferred_tts_voice = v; } if (typeof persistAppearancePatch === "function") { persistAppearancePatch({ preferred_tts_model: m, preferred_tts_voice: v }); } }); document.getElementById("tts-test-btn").addEventListener("click", function () { previewVoice(); }); document.getElementById("tts-api-key").addEventListener("input", function () { if (currentTurns.length) { renderChatStream(); } }); micBtn.addEventListener("click", toggleDictation);
bindRunModes(); bindBudgetControls(); bindSettingsTabs(); bindAmbientBackdrop(); bindLanguageControls(); bindAppearanceControls(); bindAllUXBundles(); bindOnboardingTour(); bindWorkspaceMenu(); bindBackupControls(); bindGlobalDrop(); bindWebSearchControls(); bindStudioControls(); bindAgentControls(); bindApiKeyControls(); bindDialogCloseAttr(); bindEmbedMessageBridge();
document.getElementById("download-local-model-btn").addEventListener("click", installRecommendedLocalAI); bindDialogFallbacks(); bindDestination("upload"); bindCardMoveDialog();
document.getElementById("cfg-anonymize-uploads").addEventListener("change", function () { if (stagedFiles.length) { previewUploads(); } });
providerEl.addEventListener("change", function () { modelUserSelected = true; safeStorageSet("preferred_provider", providerEl.value); if (typeof workspaceConfig === "object" && workspaceConfig) { workspaceConfig.preferred_provider = providerEl.value; } if (typeof persistAppearancePatch === "function") { persistAppearancePatch({ preferred_provider: providerEl.value }); } document.getElementById("onboarding-provider").value = providerEl.value; keyReplaceMode = false; onboardingReplaceMode = false; syncProviderPrivacyUI(providerEl.value, "settings-privacy-notice", "settings-api-key-group"); syncProviderPrivacyUI(providerEl.value, "onboarding-privacy-notice", "onboarding-api-key-group"); apiKeyEl.value = ""; setSecretVisibility("api-key", "toggle-api-key-visibility", false); syncKeyStatusUI(); loadModels(); });
document.getElementById("onboarding-provider").addEventListener("change", function (e) { modelUserSelected = true; providerEl.value = e.target.value; safeStorageSet("preferred_provider", providerEl.value); keyReplaceMode = false; onboardingReplaceMode = false; syncProviderPrivacyUI(e.target.value, "onboarding-privacy-notice", "onboarding-api-key-group"); syncProviderPrivacyUI(e.target.value, "settings-privacy-notice", "settings-api-key-group"); syncKeyStatusUI(); loadModels(); });
for (const selId of ["model", "settings-model", "onboarding-model"]) {
  const sel = document.getElementById(selId);
  if (sel) { sel.addEventListener("change", function (e) { const opt = e.target.options[e.target.selectedIndex]; selectActiveModel(e.target.value, opt && opt.dataset ? opt.dataset.provider : null); }); }
}
document.getElementById("save-api-key-btn").addEventListener("click", async function () { if (await saveAppApiKey(providerEl.value, apiKeyEl.value, apiKeyEl)) { await loadModels(); } });
document.getElementById("onboarding-save-key-btn").addEventListener("click", async function () { const inp = document.getElementById("onboarding-api-key"); if (await saveAppApiKey(document.getElementById("onboarding-provider").value, inp.value, inp)) { await loadModels(); } });
document.getElementById("toggle-cloud-access-btn").addEventListener("click", async function () { await setCloudAccess(localOnly()); });
document.getElementById("save-tts-key-btn").addEventListener("click", async function () { const mVal = document.getElementById("tts-model").value, prov = mVal.startsWith("elevenlabs") ? "elevenlabs" : "openai", el = document.getElementById("tts-api-key"); if (await saveAppApiKey(prov, el.value, el) && currentTurns.length) { renderChatStream(); } });
document.querySelectorAll(".seed-chip").forEach(function (chip) { chip.addEventListener("click", function () { queryEl.value = chip.getAttribute("data-seed") || ""; askTutor(); }); });
bindSidebarDrawer();
syncProviderPrivacyUI(providerEl.value, "settings-privacy-notice", "settings-api-key-group"); syncRagStudioUI(); initializeWorkspace();
</script>"""
)
