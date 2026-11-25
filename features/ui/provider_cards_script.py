"""Scalable Master-Detail AI Provider Directory, Brand Marks, Sub-Views & Scoped Model Picker."""

PROVIDER_CARDS_SCRIPT: str = r"""
const PROV_LOGOS = {
  builtin: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><path d='M12 3l7 4v5c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V7l7-4Z'/><path d='m9 12 2 2 4-4'/></svg>",
  ollama: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><path d='M7 8V4.5a1.5 1.5 0 0 1 3 0V7h4V4.5a1.5 1.5 0 0 1 3 0V8a5 5 0 0 1 2 4v2a6 6 0 0 1-6 6h-2a6 6 0 0 1-6-6v-2a5 5 0 0 1 2-4Z'/><circle cx='9.5' cy='12.5' r='.9' fill='currentColor'/><circle cx='14.5' cy='12.5' r='.9' fill='currentColor'/></svg>",
  custom: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='4' width='18' height='6' rx='2'/><rect x='3' y='14' width='18' height='6' rx='2'/><circle cx='7' cy='7' r='.8' fill='currentColor'/><circle cx='7' cy='17' r='.8' fill='currentColor'/></svg>",
  openai: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.55' stroke-linecap='round' stroke-linejoin='round'><path d='M12 3a4.2 4.2 0 0 1 3.7 2.2A4.2 4.2 0 0 1 20 9.4a4.2 4.2 0 0 1-.8 4.4A4.2 4.2 0 0 1 16 20.5a4.2 4.2 0 0 1-4 .5 4.2 4.2 0 0 1-4-2.2A4.2 4.2 0 0 1 4 14.6a4.2 4.2 0 0 1 .8-4.4A4.2 4.2 0 0 1 8 3.5 4.2 4.2 0 0 1 12 3Z'/><circle cx='12' cy='12' r='2.6'/></svg>",
  gemini: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linejoin='round'><path d='M12 2.5C12.9 7.8 16.2 11.1 21.5 12c-5.3.9-8.6 4.2-9.5 9.5-.9-5.3-4.2-8.6-9.5-9.5 5.3-.9 8.6-4.2 9.5-9.5Z'/></svg>",
  anthropic: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.75' stroke-linecap='round' stroke-linejoin='round'><path d='M4.5 19 10 5h2.2l5.5 14M6.8 14.2h7.6M15.8 5l4.2 14'/></svg>",
  kimi: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'><path d='M6 4v16M6 12l8-8M9.5 10.5 17 20'/><circle cx='18.5' cy='6.5' r='1.7'/></svg>",
  deepseek: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round'><path d='M3.5 13.5c2.2-5 6.8-7.5 12-6.5 2.5.5 4.4 2 5 4.2-1.8.4-3.2 1.2-4.2 2.3-1.4 1.6-3.8 2.8-7.1 2.8-2.4 0-4.4-.9-5.7-2.8Z'/><path d='M19 10.5c1-.8 1.8-1.9 2.2-3.2'/><circle cx='9.5' cy='11.2' r='.9' fill='currentColor'/></svg>",
  xai: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='M5 19 19 5M5 5l5.5 6.5M13.5 14.5 19 19'/></svg>",
  mistral: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linejoin='round'><path d='M4 5h4v4H4zM16 5h4v4h-4zM4 10h8v4H4zM12 10h8v4h-8zM4 15h4v4H4zM10 15h4v4h-4zM16 15h4v4h-4z'/></svg>",
  typesafe: "<svg width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.65' stroke-linecap='round' stroke-linejoin='round'><path d='M4 7h16M12 7v11M7 18h10'/><circle cx='18.5' cy='16.5' r='2'/></svg>"
};

const PROV_INFO = {
  builtin: { grp: "local", region: "100% Local", desc: "Zero-setup private llama.cpp runtime bundled on your device." },
  ollama: { grp: "local", region: "100% Local", desc: "Local Ollama server — chat, embeddings, Phonon TTS & System One decisions." },
  custom: { grp: "local", region: "Gateway", desc: "Connect any OpenAI-compatible gateway, vLLM, LM Studio, or LiteLLM proxy." },
  openai: { grp: "cloud", region: "Cloud · US", desc: "GPT-5, reasoning models, OpenAI TTS & GPT-6 Luna Decisions API." },
  gemini: { grp: "cloud", region: "Cloud · US", desc: "Google Gemini Pro/Flash long-context & Gemini Decisions API." },
  anthropic: { grp: "cloud", region: "Cloud · US", desc: "Claude Opus, Sonnet & Haiku with prompt caching and tool use." },
  kimi: { grp: "cloud", region: "Cloud · Asia", desc: "Moonshot Kimi K2/K3 reasoning, deep coding & web tools." },
  deepseek: { grp: "cloud", region: "Cloud · Asia", desc: "DeepSeek-V3 chat & DeepSeek-R1 reasoning models." },
  xai: { grp: "cloud", region: "Cloud · US", desc: "xAI Grok models for fast analysis and reasoning." },
  mistral: { grp: "cloud", region: "Cloud · EU", desc: "European Mistral Large, Codestral & Ministral models." }
};

let provModelsCache = {}, provModelsFetchOp = 0, provDirFilter = "all", provDirQuery = "", aiActiveSubpane = "providers";

function providerCardMeta(prov) { return PROV_INFO[prov] || { grp: "cloud", region: "Cloud", desc: "AI model provider." }; }
function providerLogoSvg(prov) { return PROV_LOGOS[prov] || PROV_LOGOS.custom; }
function isProviderReady(prov) {
  if (prov === "ollama") { return true; }
  if (prov === "builtin") { return typeof isBuiltinInstalled === "function" && isBuiltinInstalled(); }
  if (prov === "custom") { return Boolean(workspaceConfig && workspaceConfig.custom_base_url); }
  return hasSavedKey(prov);
}

function setAiSubpane(name) {
  aiActiveSubpane = ["providers", "decisions", "routing"].includes(name) ? name : "providers";
  document.querySelectorAll("#ai-subnav [data-ai-sub]").forEach(function (b) {
    b.setAttribute("aria-pressed", String(b.getAttribute("data-ai-sub") === aiActiveSubpane));
  });
  document.querySelectorAll("[data-ai-subpane]").forEach(function (p) {
    p.hidden = p.getAttribute("data-ai-subpane") !== aiActiveSubpane;
  });
  if (aiActiveSubpane === "decisions" && typeof loadDecisionStatus === "function") { loadDecisionStatus(); }
  if (aiActiveSubpane === "routing" && typeof refreshBudget === "function") { refreshBudget(); }
}

function renderProviderCardsGrid(barId, activeProv, locked) {
  const bar = document.getElementById(barId);
  if (!bar) { return false; }
  const isSettings = barId === "saved-keys-bar";
  const pickFn = function (picked) {
    if (!picked || (typeof canPickProvider === "function" ? !canPickProvider(picked) : (localOnly() && !isLocalProvider(picked)))) { return; }
    providerEl.value = picked;
    const obP = document.getElementById("onboarding-provider");
    if (obP) { obP.value = picked; }
    keyReplaceMode = false; onboardingReplaceMode = false;
    apiKeyEl.value = ""; setSecretVisibility("api-key", "toggle-api-key-visibility", false);
    syncProviderPrivacyUI(picked, "settings-privacy-notice", "settings-api-key-group");
    syncProviderPrivacyUI(picked, "onboarding-privacy-notice", "onboarding-api-key-group");
    if (typeof syncCustomEndpointBox === "function") { syncCustomEndpointBox(); }
    syncKeyStatusUI();
    syncSelectedProviderPanel(picked, true);
  };
  if (!isSettings) {
    bar.className = "flex flex-wrap gap-1.5";
    bar.innerHTML = PROVIDER_ORDER.map(function (prov) {
      const saved = isProviderReady(prov), isAct = prov === activeProv, vSt = keyVerifyState[prov], isBad = Boolean(vSt && vSt.status === "invalid");
      const disabled = typeof canPickProvider === "function" ? !canPickProvider(prov) : (locked && !isLocalProvider(prov));
      const cls = isAct ? "border-[#4BB8E8] bg-[#4BB8E8]/15 text-[#EEF2F8] font-medium" : (saved ? (isBad ? "border-[#EF4444]/40 bg-[#04060F] text-[#EEF2F8]" : "border-[#38D399]/40 bg-[#04060F] text-[#EEF2F8]") : "border-[rgba(238,242,248,0.12)] bg-[#04060F] text-[#A0B0C8]");
      const dot = prov === "ollama" ? "" : (saved ? "<span aria-hidden='true' class='w-2 h-2 rounded-full " + (isBad ? "bg-[#EF4444]" : "bg-[#38D399]") + " shrink-0'></span>" : "");
      return "<button type='button' data-pick-provider='" + prov + "' " + (disabled ? "disabled " : "") + "class='inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border text-xs transition " + cls + (disabled ? " opacity-40 cursor-not-allowed" : " hover:border-[#4BB8E8]") + "'>" + dot + "<span>" + escapeHtml(PROVIDER_LABELS[prov]) + "</span></button>";
    }).join("");
    bar.querySelectorAll("[data-pick-provider]").forEach(function (btn) { btn.addEventListener("click", function () { pickFn(btn.getAttribute("data-pick-provider")); }); });
    return true;
  }
  bar.className = "prov-list";
  const q = provDirQuery.trim().toLowerCase();
  const matches = PROVIDER_ORDER.filter(function (prov) {
    const meta = providerCardMeta(prov), saved = isProviderReady(prov);
    if (provDirFilter === "ready" && !saved) { return false; }
    if (provDirFilter === "local" && meta.grp !== "local") { return false; }
    if (provDirFilter === "cloud" && meta.grp !== "cloud") { return false; }
    if (!q) { return true; }
    return ((PROVIDER_LABELS[prov] || prov) + " " + meta.region + " " + meta.desc).toLowerCase().includes(q);
  });
  const renderRow = function (prov) {
    const meta = providerCardMeta(prov), saved = isProviderReady(prov), isAct = prov === activeProv;
    const disabled = typeof canPickProvider === "function" ? !canPickProvider(prov) : (locked && !isLocalProvider(prov));
    const vSt = keyVerifyState[prov], isBad = Boolean(vSt && vSt.status === "invalid");
    const dotCls = isBad ? "is-bad" : (saved ? "is-ok" : "");
    const statusTitle = isBad ? "Invalid key" : (saved ? (meta.grp === "local" ? "Ready locally" : "Connected") : "Not configured");
    return "<button type='button' data-pick-provider='" + prov + "' " + (disabled ? "disabled " : "") + "class='prov-row" + (isAct ? " is-active" : "") + "' aria-pressed='" + String(isAct) + "'>"
      + "<span class='prov-row-logo' aria-hidden='true'>" + providerLogoSvg(prov) + "</span>"
      + "<span class='prov-meta'><span class='prov-top'><span class='prov-name'>" + escapeHtml(PROVIDER_LABELS[prov]) + "</span>"
      + "<span class='prov-dot " + dotCls + "' title='" + escapeHtml(statusTitle) + "'></span></span>"
      + "<span class='prov-desc'>" + escapeHtml(meta.region) + "</span></span></button>";
  };
  const locals = matches.filter(function (p) { return providerCardMeta(p).grp === "local"; });
  const clouds = matches.filter(function (p) { return providerCardMeta(p).grp !== "local"; });
  let html = "";
  if (locals.length) { html += "<span class='prov-grp-lbl'>Local &amp; Gateways</span>" + locals.map(renderRow).join(""); }
  if (clouds.length) { html += "<span class='prov-grp-lbl'>Cloud APIs</span>" + clouds.map(renderRow).join(""); }
  bar.innerHTML = html || "<span class='text-xs text-[#738196] py-3 px-2'>No providers match that filter.</span>";
  bar.querySelectorAll("[data-pick-provider]").forEach(function (btn) { btn.addEventListener("click", function () { pickFn(btn.getAttribute("data-pick-provider")); }); });
  return true;
}

function renderScopedProviderModels(prov, models) {
  const box = document.getElementById("provider-models-list");
  if (!box) { return; }
  const isCloud = !isLocalProvider(prov), configured = isProviderReady(prov);
  if (isCloud && !configured) {
    box.innerHTML = "<span class='text-xs text-[#738196]'>Save your " + escapeHtml(PROVIDER_LABELS[prov] || prov) + " API key above to unlock its models.</span>";
    return;
  }
  if (!models || !models.length) {
    box.innerHTML = "<span class='text-xs text-[#738196]'>" + escapeHtml(prov === "builtin" ? "Install a Built-in Private AI tier above to enable offline models." : (prov === "ollama" ? "No local Ollama chat models detected yet." : "No models loaded yet — click Reload or Test Key.")) + "</span>";
    return;
  }
  const curModel = modelEl ? modelEl.value : "", curOpt = modelEl && modelEl.selectedIndex >= 0 ? modelEl.options[modelEl.selectedIndex] : null;
  const curProv = (curOpt && curOpt.dataset && curOpt.dataset.provider) || providerEl.value;
  box.innerHTML = models.slice(0, 24).map(function (m) {
    const lbl = (prov === "builtin" && typeof formatBuiltinModelLabel === "function") ? formatBuiltinModelLabel(m) : m;
    const isSel = m === curModel && curProv === prov;
    return "<button type='button' data-prov-pick-model='" + escapeHtml(m) + "' data-prov-pick-p='" + escapeHtml(prov) + "' class='prov-model-chip" + (isSel ? " is-selected" : "") + "'>" + escapeHtml(lbl) + "</button>";
  }).join("");
  box.querySelectorAll("[data-prov-pick-model]").forEach(function (btn) {
    btn.addEventListener("click", async function () {
      const m = btn.getAttribute("data-prov-pick-model") || "", p = btn.getAttribute("data-prov-pick-p") || prov;
      if (!m) { return; }
      if (typeof loadModels === "function" && !Array.from(modelEl.options).some(function (o) { return o.value === m && o.dataset.provider === p; })) { await loadModels(); }
      if (typeof selectActiveModel === "function") { selectActiveModel(m, p); }
      renderScopedProviderModels(prov, models);
      if (typeof showToast === "function") { showToast("Active model: " + m, 2000); }
    });
  });
}

async function syncSelectedProviderPanel(prov, fetchModels) {
  const raw = prov || (providerEl ? providerEl.value : "builtin");
  const p = PROVIDER_ORDER.includes(raw) ? raw : (providerEl && PROVIDER_ORDER.includes(providerEl.value) ? providerEl.value : "builtin");
  const logoEl = document.getElementById("prov-detail-logo"), nameEl = document.getElementById("prov-detail-name");
  const regEl = document.getElementById("prov-detail-region"), descEl = document.getElementById("prov-detail-desc");
  const biWrap = document.getElementById("prov-builtin-wrap"), meta = providerCardMeta(p);
  if (logoEl) { logoEl.innerHTML = providerLogoSvg(p); }
  if (nameEl) { nameEl.textContent = PROVIDER_LABELS[p] || p; }
  if (regEl) { regEl.textContent = meta.region; }
  if (descEl) { descEl.textContent = meta.desc; }
  if (biWrap) { biWrap.hidden = p !== "builtin"; }
  const isCloud = !isLocalProvider(p), configured = isProviderReady(p);
  if ((isCloud && !configured) || (localOnly() && isCloud)) { renderScopedProviderModels(p, []); return; }
  if (provModelsCache[p] && !fetchModels) { renderScopedProviderModels(p, provModelsCache[p]); return; }
  const op = ++provModelsFetchOp, box = document.getElementById("provider-models-list");
  if (box && !provModelsCache[p]) { box.innerHTML = "<span class='text-xs text-[#738196]'>Loading " + escapeHtml(PROVIDER_LABELS[p] || p) + " models…</span>"; }
  try {
    const list = typeof fetchProviderChatModels === "function" ? await fetchProviderChatModels(p) : [];
    if (op !== provModelsFetchOp) { return; }
    provModelsCache[p] = list;
    renderScopedProviderModels(p, list);
  } catch (_e) { if (op === provModelsFetchOp) { renderScopedProviderModels(p, provModelsCache[p] || []); } }
}

function bindProviderCardsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  document.querySelectorAll("#ai-subnav [data-ai-sub]").forEach(function (b) {
    b.addEventListener("click", function () { setAiSubpane(b.getAttribute("data-ai-sub") || "providers"); });
  });
  document.querySelectorAll("#prov-filter-bar [data-prov-filter]").forEach(function (b) {
    b.addEventListener("click", function () {
      provDirFilter = b.getAttribute("data-prov-filter") || "all";
      document.querySelectorAll("#prov-filter-bar [data-prov-filter]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      renderProviderCardsGrid("saved-keys-bar", providerEl ? providerEl.value : "builtin", localOnly());
    });
  });
  const srch = document.getElementById("prov-search-inp");
  if (srch) {
    srch.addEventListener("input", function () {
      provDirQuery = srch.value || "";
      renderProviderCardsGrid("saved-keys-bar", providerEl ? providerEl.value : "builtin", localOnly());
    });
  }
  const refBtn = document.getElementById("prov-models-refresh");
  if (refBtn) {
    refBtn.addEventListener("click", async function () {
      const p = providerEl ? providerEl.value : "builtin";
      delete provModelsCache[p];
      await syncSelectedProviderPanel(p, true);
      if (typeof loadModels === "function") { await loadModels(); }
    });
  }
  setAiSubpane("providers");
  syncSelectedProviderPanel(providerEl ? providerEl.value : "builtin", false);
}
"""
