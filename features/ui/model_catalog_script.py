"""Model pickers read one server-side catalog, without contacting providers."""

MODEL_CATALOG_SCRIPT: str = r"""
async function loadModels() {
  const op = ++loadModelsOp, version = areaVersion, prevModel = modelUserSelected ? modelEl.value : "";
  const wsProv = (typeof workspaceConfig !== "undefined" && workspaceConfig && workspaceConfig.preferred_provider) || "", wsModel = (typeof workspaceConfig !== "undefined" && workspaceConfig && workspaceConfig.preferred_model) || "";
  const savedProv = wsProv || safeStorageGet("preferred_provider");
  const browsingProviders = settingsModal.open && !document.getElementById("settings-panel-ai").hidden;
  if (!browsingProviders && !modelUserSelected && savedProv && PROVIDER_ORDER.includes(savedProv) && savedProv !== providerEl.value && (!localOnly() || isLocalProvider(savedProv)) && (isLocalProvider(savedProv) || hasSavedKey(savedProv) || (savedProv === "custom" && Boolean(workspaceConfig && workspaceConfig.custom_base_url)))) {
    providerEl.value = savedProv;
    const obP = document.getElementById("onboarding-provider"); if (obP) { obP.value = savedProv; }
    syncProviderPrivacyUI(savedProv, "settings-privacy-notice", "settings-api-key-group");
    syncProviderPrivacyUI(savedProv, "onboarding-privacy-notice", "onboarding-api-key-group");
  }
  const currentProvider = modelEl.selectedOptions[0]?.dataset.provider;
  const keepCurrent = browsingProviders || currentProvider === savedProv;
  const activeProv = (keepCurrent && (currentProvider || savedProv)) || providerEl.value;
  const providers = localOnly() ? (isLocalProvider("custom") ? ["builtin", "ollama", "custom"] : ["builtin", "ollama"]) : PROVIDER_ORDER.filter(function (p) { return isLocalProvider(p) || p === activeProv || hasSavedKey(p); });
  let catalog;
  try { catalog = await readModelCatalog(); } catch (_error) { return; }
  const lists = providers.map(p => usableModels(catalog[p], p));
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
  const localFallback = providers.find((provider, idx) => isLocalProvider(provider) && lists[idx].length);
  const pool = activeModels.length ? activeModels : (localFallback ? lists[providers.indexOf(localFallback)] : []);
  const preferred = (wsProv === activeProv && wsModel ? wsModel : null) || safeStorageGet("preferred_model:" + activeProv) || (savedProv === activeProv ? (wsModel || safeStorageGet("preferred_model")) : null) || (isLocalProvider(activeProv) ? safeStorageGet("preferred_local_model") : null);
  const chosen = (prevModel && !NON_CHAT_RE.test(prevModel) && pool.includes(prevModel)) ? prevModel : ((preferred && pool.includes(preferred) ? preferred : null) || pool[0] || "");
  if (!chosen) {
    const emptyOpt = document.createElement("option");
    emptyOpt.value = ""; emptyOpt.disabled = true; emptyOpt.selected = true;
    emptyOpt.textContent = typeof t === "function" ? t("no_models_avail") : "No models discovered";
    modelEl.appendChild(emptyOpt);
  } else {
    const matchedProvider = activeModels.length ? activeProv : localFallback;
    const match = Array.from(modelEl.options).find(o => o.value === chosen && o.dataset.provider === matchedProvider);
    if (match) { modelEl.selectedIndex = match.index; }
  }
  syncModelMirrors();
}
let modelCatalogRead = null;

async function readModelCatalog() {
  const version = areaVersion;
  if (!modelCatalogRead || modelCatalogRead.version !== version) {
    const pending = { version, promise: null };
    pending.promise = (async function () {
      const res = await areaFetch("/api/model-catalog");
      if (!res.ok) { throw new Error("Could not read saved models."); }
      return await safeJson(res);
    })().finally(function () { if (modelCatalogRead === pending) { modelCatalogRead = null; } });
    modelCatalogRead = pending;
  }
  return modelCatalogRead.promise;
}

function usableModels(entry, provider) {
  return (entry?.models || []).filter(row => row.enabled && row.available &&
    (!localOnly() || provider !== "ollama" || !/cloud/i.test(row.id))).map(row => row.id);
}

async function fetchProviderChatModels(provider) {
  return usableModels((await readModelCatalog())[provider], provider);
}

function catalogProviderUrl(provider, action) {
  return "/api/model-catalog" + (action || "") + "?provider=" + encodeURIComponent(provider);
}

async function readProviderCatalog(provider) {
  const res = await areaFetch(catalogProviderUrl(provider));
  if (!res.ok) { throw new Error("Could not read this provider’s saved models."); }
  return (await safeJson(res))[provider];
}

async function refreshModelInventory(provider) {
  const res = await areaFetch(catalogProviderUrl(provider, "/refresh"), { method: "POST" });
  if (!res.ok) { throw new Error("Model updates are unavailable for this provider."); }
  modelCatalogRead = null;
  return await safeJson(res);
}

function providerForCurrentModel() {
  return modelEl.selectedOptions[0]?.dataset.provider || providerEl.value;
}

function explicitKeyFor(provider) {
  return provider === providerEl.value ? getApiKey() : "";
}

function startModelCatalogUpdates() {
  function syncVisibleCatalog() {
    if (document.hidden) { return; }
    loadModels();
    if (settingsModal.open && !document.getElementById("provider-models-list").closest("[hidden]")) {
      syncSelectedProviderPanel(providerEl.value, true);
    }
  }
  window.setTimeout(syncVisibleCatalog, 3500);
  window.setInterval(syncVisibleCatalog, 60000);
  document.addEventListener("visibilitychange", syncVisibleCatalog);
}
"""
