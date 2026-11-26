"""Explicit privacy policy controls and cloud/browser speech admission."""

PRIVACY_SCRIPT: str = r"""
let privacyPolicyPending = false;
function localOnly() { return workspaceConfig.strict_local_only !== false; }
function cloudSpeech(model) { return /^(openai|elevenlabs)|cloud/i.test(model); }
function applyLocalPolicy() {
  const locked = localOnly();
  document.getElementById("governance-local-only").checked = locked;
  for (const id of ["provider", "onboarding-provider"]) {
    const select = document.getElementById(id);
    for (const option of select.options) {
      option.disabled = typeof canPickProvider === "function" ? !canPickProvider(option.value) : (locked && !isLocalProvider(option.value));
    }
    const selAllowed = typeof canPickProvider === "function" ? canPickProvider(select.value) : (!locked || isLocalProvider(select.value));
    if (!selAllowed) { select.value = (typeof isBuiltinInstalled === "function" && isBuiltinInstalled()) ? "builtin" : "ollama"; }
  }
  const speech = document.getElementById("tts-model");
  for (const option of speech.options) { option.disabled = locked && cloudSpeech(option.value); }
  if (locked && cloudSpeech(speech.value)) { speech.value = "disabled"; stopActiveAudio(); }
  const localSttOk = Boolean(window.realmLocalSttAvailable);
  const micTip = localSttOk ? t("stt_mic_local") : (locked ? t("stt_mic_locked") : t("stt_mic_browser"));
  micBtn.disabled = locked && !localSttOk;
  micBtn.title = micTip;
  const cpMic = document.getElementById("cp-mic-btn");
  if (cpMic) { cpMic.disabled = locked && !localSttOk; cpMic.title = localSttOk ? t("cp_mic_tip") : micTip; }
  document.getElementById("governance-lock-state").textContent = locked ? t("priv_lock_on") : t("priv_lock_off");
  const cloudBtn = document.getElementById("toggle-cloud-access-btn"), cloudBanner = document.getElementById("cloud-access-banner");
  if (cloudBtn) { cloudBtn.textContent = locked ? t("allow_cloud") : t("lock_local"); }
  if (cloudBanner) { cloudBanner.innerHTML = locked ? t("cloud_banner_locked") : t("cloud_banner_open"); }
  if (typeof renderProviderPills === "function") { renderProviderPills(); }
  if (typeof syncWebSearchUI === "function") { syncWebSearchUI(workspaceConfig); }
  syncProviderPrivacyUI(providerEl.value, "settings-privacy-notice", "settings-api-key-group");
  syncProviderPrivacyUI(document.getElementById("onboarding-provider").value, "onboarding-privacy-notice", "onboarding-api-key-group");
  if (typeof syncTrustPackUI === "function") { syncTrustPackUI(); }
  if (typeof renderAgentVoiceSettings === "function") { renderAgentVoiceSettings(); }
}
async function setCloudAccess(allowCloud) {
  if (privacyPolicyPending) { return; }
  const version = areaVersion;
  privacyPolicyPending = true;
  document.getElementById("governance-lock-feedback").textContent = "";
  syncTrustPackUI();
  try {
    const response = await areaFetch("/api/workspace", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({}, workspaceConfig, { strict_local_only: !allowCloud, run_mode: allowCloud ? "cloud" : "local" })) });
    const data = await safeJson(response);
    if (!response.ok || version !== areaVersion) { if (!response.ok && version === areaVersion) { areaStatus(data.detail || t("st_policy_err")); } return; }
    abortActiveRequest(); stopActiveAudio();
    if (activeRecognition) { activeRecognition.abort(); activeRecognition = null; }
    applyWorkspacePayload(data);
    if (allowCloud && isLocalProvider(providerEl.value)) { providerEl.value = "openai"; document.getElementById("onboarding-provider").value = "openai"; }
    syncProviderPrivacyUI(providerEl.value, "settings-privacy-notice", "settings-api-key-group");
    syncProviderPrivacyUI(document.getElementById("onboarding-provider").value, "onboarding-privacy-notice", "onboarding-api-key-group");
    syncKeyStatusUI(); await loadModels(); await refreshBudget(); invalidateAudit();
  } catch (error) { if (version === areaVersion) { areaStatus(error.message || t("st_policy_err")); } }
  finally { privacyPolicyPending = false; syncTrustPackUI(); }
}
function applyGovernancePolicy(data) {
  if (data.config.strict_local_only !== localOnly()) {
    abortActiveRequest(); stopActiveAudio();
    if (activeRecognition) { activeRecognition.abort(); activeRecognition = null; }
    invalidateAudit();
  }
  applyWorkspacePayload(data);
  loadModels();
  loadBrowserOverview();
}
async function saveGovernancePolicy(event) {
  const toggle = event.currentTarget, enabled = toggle.checked, version = areaVersion;
  const status = document.getElementById("governance-lock-feedback");
  if (privacyPolicyPending) { toggle.checked = localOnly(); return; }
  const hadFocus = document.activeElement === toggle;
  privacyPolicyPending = true;
  syncTrustPackUI();
  status.textContent = t("priv_policy_saving");
  try {
    const response = await areaFetch("/api/workspace", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({}, workspaceConfig, { strict_local_only: enabled })) });
    const data = await safeJson(response);
    if (version !== areaVersion) { return; }
    if (!response.ok || typeof data?.config?.strict_local_only !== "boolean") { throw new Error("Unconfirmed privacy policy"); }
    applyGovernancePolicy(data);
    status.textContent = t(localOnly() === enabled ? "priv_policy_saved" : "priv_policy_error");
  } catch (_error) {
    if (version !== areaVersion) { return; }
    toggle.checked = localOnly();
    status.textContent = t("priv_policy_unknown");
    try {
      const response = await areaFetch("/api/workspace"), data = await safeJson(response);
      if (version === areaVersion && response.ok && typeof data?.config?.strict_local_only === "boolean") {
        applyGovernancePolicy(data);
        status.textContent = t(localOnly() === enabled ? "priv_policy_saved" : "priv_policy_error");
      }
    } catch (_recoveryError) {}
  } finally {
    privacyPolicyPending = false;
    syncTrustPackUI();
    if (version !== areaVersion) { status.textContent = ""; }
    else if (hadFocus && !toggle.disabled && document.activeElement === document.body) { toggle.focus({ preventScroll: true }); }
  }
}
document.getElementById("governance-local-only").addEventListener("change", saveGovernancePolicy);
"""
