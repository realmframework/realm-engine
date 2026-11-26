"""Client controller for Invisible Trust Pack: Custom OpenAI-Compatible Endpoint, Policy Lock & Audit Log."""

TRUST_PACK_SCRIPT: str = r"""
let adminPolicy = { active: false };

function isProviderPolicyAllowed(p) {
  if (!adminPolicy || !adminPolicy.active || !Array.isArray(adminPolicy.allowed_providers) || !adminPolicy.allowed_providers.length) { return true; }
  return adminPolicy.allowed_providers.map(function (x) { return String(x).toLowerCase(); }).includes(String(p || "").toLowerCase());
}

function isCustomLocalEndpoint() {
  const url = String((workspaceConfig && workspaceConfig.custom_base_url) || "").trim();
  if (adminPolicy && adminPolicy.active && adminPolicy.allow_custom_endpoint_under_local_lock) { return true; }
  return /^https?:\/\/(127\.0\.0\.1|localhost|\[::1\])(:\d+)?(\/|$)/i.test(url);
}

function canPickProvider(p) {
  if (!isProviderPolicyAllowed(p)) { return false; }
  if (!localOnly() || isLocalProvider(p)) { return true; }
  return p === "custom";
}

function syncCustomEndpointBox() {
  const box = document.getElementById("custom-endpoint-box");
  if (!box) { return; }
  const isCustom = providerEl && providerEl.value === "custom";
  box.hidden = !isCustom;
  box.style.display = isCustom ? "flex" : "none";
  const uInp = document.getElementById("custom-base-url"), mInp = document.getElementById("custom-model-name"), sBtn = document.getElementById("save-custom-endpoint-btn");
  if (uInp && document.activeElement !== uInp) { uInp.value = (workspaceConfig && workspaceConfig.custom_base_url) || ""; }
  if (mInp && document.activeElement !== mInp) { mInp.value = (workspaceConfig && workspaceConfig.custom_model) || ""; }
  const locked = Boolean(adminPolicy && adminPolicy.active && adminPolicy.custom_endpoint_locked);
  if (uInp) { uInp.disabled = locked; }
  if (mInp) { mInp.disabled = locked; }
  if (sBtn) { sBtn.disabled = locked; }
}

function syncTrustPackUI(ws) {
  if (ws && ws.policy && typeof ws.policy === "object") { adminPolicy = ws.policy; }
  const active = Boolean(adminPolicy && adminPolicy.active);
  const org = (adminPolicy && adminPolicy.organization_name) || "";
  const msg = org ? t("pol_managed_org", { org: org }) : t("pol_managed_badge");
  ["policy-privacy-banner", "policy-ai-banner"].forEach(function (id) {
    const el = document.getElementById(id);
    if (el) { el.hidden = !active; el.textContent = msg; }
  });
  const lockLocal = active && Boolean(adminPolicy.enforce_local_only);
  const govChk = document.getElementById("governance-local-only");
  const cloudBtn = document.getElementById("toggle-cloud-access-btn");
  if (govChk) {
    if (lockLocal) { govChk.checked = true; }
    govChk.disabled = lockLocal || privacyPolicyPending;
  }
  if (cloudBtn) { cloudBtn.disabled = lockLocal || privacyPolicyPending; cloudBtn.title = lockLocal ? t("pol_locked_local") : ""; }
  if (active && Array.isArray(adminPolicy.allowed_providers) && adminPolicy.allowed_providers.length) {
    const allow = new Set(adminPolicy.allowed_providers.map(function (p) { return String(p).toLowerCase(); }));
    for (const id of ["provider", "onboarding-provider"]) {
      const sel = document.getElementById(id);
      if (sel) { for (const opt of sel.options) { if (!allow.has(opt.value)) { opt.disabled = true; } } }
    }
  }
  syncCustomEndpointBox();
}

async function saveCustomEndpointSettings() {
  const uInp = document.getElementById("custom-base-url"), mInp = document.getElementById("custom-model-name"), st = document.getElementById("custom-endpoint-status");
  const baseUrl = uInp ? uInp.value.trim() : "", modelName = mInp ? mInp.value.trim() : "";
  if (st) { st.textContent = "…"; }
  try {
    const r = await fetch("/api/workspace/appearance", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ custom_base_url: baseUrl, custom_model: modelName }),
    });
    const d = await safeJson(r);
    if (!r.ok) { if (st) { st.textContent = (d && d.detail) || "Invalid endpoint URL."; } return; }
    if (d && d.config) { workspaceConfig = Object.assign({}, workspaceConfig, d.config); }
    if (d && d.policy) { adminPolicy = d.policy; }
    applyLocalPolicy();
    syncCustomEndpointBox();
    if (typeof loadModels === "function") { await loadModels(); }
    if (providerEl.value === "custom") { await syncSelectedProviderPanel("custom", true); }
    if (st) { st.textContent = t("ce_saved"); }
  } catch (err) {
    if (st) { st.textContent = err.message || "Could not save endpoint."; }
  }
}

function downloadAuditLog(fmt) {
  const url = "/api/compliance/audit-log/export?fmt=" + encodeURIComponent(fmt);
  const a = document.createElement("a");
  a.href = url;
  a.download = fmt === "csv" ? "realm-audit-log.csv" : "realm-audit-log.jsonl";
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function bindTrustPackUX() {
  const saveBtn = document.getElementById("save-custom-endpoint-btn");
  if (saveBtn) { saveBtn.addEventListener("click", saveCustomEndpointSettings); }
  if (providerEl) { providerEl.addEventListener("change", syncCustomEndpointBox); }
  const jBtn = document.getElementById("export-audit-jsonl-btn"), cBtn = document.getElementById("export-audit-csv-btn");
  if (jBtn) { jBtn.addEventListener("click", function () { downloadAuditLog("jsonl"); }); }
  if (cBtn) { cBtn.addEventListener("click", function () { downloadAuditLog("csv"); }); }
  syncCustomEndpointBox();
}
"""
