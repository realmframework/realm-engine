"""Client controller for System One Decision Models (TypeSafe Jev, OpenAI Luna, Gemini, Ollama)."""

DECISIONS_SCRIPT: str = r"""
let decisionState = null;
let decSelectedProv = "ollama";
let decTypesafeReplace = false;
const DEC_DEFAULT_MODELS = { ollama: "nimble", typesafe: "jev-latest", openai: "gpt-6-luna", gemini: "gemini-decision-1" };

function syncDecisionSettingsUI() {
  const grid = document.getElementById("dec-providers-grid");
  if (!grid || !decisionState) { return; }
  const locked = typeof localOnly === "function" ? localOnly() : true;
  const provs = Array.isArray(decisionState.providers) ? decisionState.providers : [];
  const badge = document.getElementById("dec-active-badge");
  const cfg = decisionState.config || { provider: "ollama", model: "nimble" };
  if (badge) { badge.textContent = cfg.provider + " · " + cfg.model; }
  grid.innerHTML = provs.map(function (p) {
    const isAct = p.id === decSelectedProv;
    const keyOk = p.local ? Boolean(p.configured) : (typeof hasSavedKey === "function" ? hasSavedKey(p.id) : Boolean(p.configured));
    const disabled = locked && !p.local;
    const logo = typeof providerLogoSvg === "function" ? providerLogoSvg(p.id) : "";
    const sub = p.local ? (keyOk ? ((p.models || []).slice(0, 2).join(", ") || "Local") : "Local · pull nimble") : (keyOk ? "Key ready" : (p.id === "typesafe" ? "Needs Jev key" : ("Uses " + p.id + " key")));
    return "<button type='button' data-dec-prov='" + escapeHtml(p.id) + "'" + (disabled ? " disabled" : "")
      + " class='prov-card" + (isAct ? " is-active" : "") + "' aria-pressed='" + String(isAct) + "'>"
      + "<span class='prov-logo' aria-hidden='true'>" + logo + "</span>"
      + "<span class='prov-meta'><span class='prov-top'><span class='prov-name'>" + escapeHtml(p.name) + "</span>"
      + "<span class='prov-dot " + (keyOk ? "is-ok" : "") + "'></span></span>"
      + "<span class='prov-desc'>" + escapeHtml(sub) + "</span></span></button>";
  }).join("");
  grid.querySelectorAll("[data-dec-prov]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const pid = btn.getAttribute("data-dec-prov") || "ollama";
      decSelectedProv = pid;
      decTypesafeReplace = false;
      const mIn = document.getElementById("dec-model-input");
      if (mIn) {
        const hit = provs.find(function (x) { return x.id === pid; });
        mIn.value = (cfg.provider === pid && cfg.model) ? cfg.model : ((hit && hit.models && hit.models[0]) || DEC_DEFAULT_MODELS[pid] || "");
      }
      syncDecisionSettingsUI();
    });
  });
  const tsBox = document.getElementById("dec-typesafe-key-box");
  if (tsBox) {
    tsBox.hidden = decSelectedProv !== "typesafe";
    const hasKeyMap = typeof appKeyStatus === "object" && appKeyStatus && Object.prototype.hasOwnProperty.call(appKeyStatus, "typesafe");
    const tsInfo = hasKeyMap ? appKeyStatus.typesafe : null;
    const tsProv = provs.find(function (x) { return x.id === "typesafe"; });
    const tsSaved = hasKeyMap ? Boolean(tsInfo && tsInfo.configured) : Boolean(tsProv && tsProv.configured);
    const conn = document.getElementById("dec-typesafe-connected"), entry = document.getElementById("dec-typesafe-entry"), mask = document.getElementById("dec-typesafe-mask");
    if (conn) { conn.hidden = !(tsSaved && !decTypesafeReplace); }
    if (entry) { entry.hidden = tsSaved && !decTypesafeReplace; }
    if (mask && tsInfo) { mask.textContent = typeof formatMaskedKey === "function" ? formatMaskedKey(tsInfo.hint) : "••••"; }
  }
  const olHint = document.getElementById("dec-ollama-hint");
  if (olHint) {
    const ol = provs.find(function (x) { return x.id === "ollama"; });
    olHint.hidden = decSelectedProv !== "ollama" || Boolean(ol && ol.configured);
  }
}

async function loadDecisionStatus() {
  try {
    const r = await fetch("/api/decisions/status");
    if (!r.ok) { return; }
    decisionState = await safeJson(r);
    if (decisionState && decisionState.config) {
      decSelectedProv = decisionState.config.provider || "ollama";
      const mIn = document.getElementById("dec-model-input");
      if (mIn) { mIn.value = decisionState.config.model || DEC_DEFAULT_MODELS[decSelectedProv] || ""; }
    }
    syncDecisionSettingsUI();
  } catch (_e) {}
}

async function runDecisionTestPlayground() {
  const resBox = document.getElementById("dec-test-result"), runBtn = document.getElementById("dec-test-run-btn");
  if (!resBox || !runBtn) { return; }
  const kind = (document.getElementById("dec-test-kind") || {}).value || "choice";
  const optsRaw = (document.getElementById("dec-test-options") || {}).value || "";
  const instr = ((document.getElementById("dec-test-instr") || {}).value || "").trim();
  const state = ((document.getElementById("dec-test-state") || {}).value || "").trim();
  const mdl = ((document.getElementById("dec-model-input") || {}).value || "").trim();
  if (!instr || !state) { return; }
  runBtn.disabled = true; resBox.hidden = false; resBox.innerHTML = "<span class='text-[#738196]'>Evaluating…</span>";
  try {
    const r = await fetch("/api/decisions/evaluate", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ state: state, instructions: instr, kind: kind, options: optsRaw.split(",").map(function (s) { return s.trim(); }).filter(Boolean), provider: decSelectedProv, model: mdl }),
    });
    const d = await safeJson(r);
    if (!r.ok) { throw new Error((d && d.detail) || "Decision test failed."); }
    const probs = d.probabilities || {};
    const bars = Object.keys(probs).map(function (k) {
      const pct = Math.max(0, Math.min(100, Math.round(Number(probs[k] || 0) * 100)));
      return "<div class='dec-prob-row'><span class='font-mono text-2xs truncate text-[#EEF2F8]' style='width:6rem'>" + escapeHtml(k) + "</span><div class='dec-prob-bar'><div class='dec-prob-fill' style='width:" + pct + "%'></div></div><span class='font-mono text-2xs text-[#4BB8E8] text-right' style='width:2.5rem'>" + pct + "%</span></div>";
    }).join("");
    resBox.innerHTML = "<div class='flex items-center justify-between gap-2 flex-wrap'><strong class='text-[#38D399]'>Decision: " + escapeHtml(String(d.answer)) + "</strong><span class='font-mono text-2xs text-[#738196]'>" + escapeHtml(d.provider + "/" + d.model + " · " + (d.latency_ms || 0) + " ms · " + Math.round(Number(d.confidence || 0) * 100) + "% conf") + "</span></div>" + bars;
  } catch (err) {
    resBox.innerHTML = "<span class='text-[#FCA5A5]'>" + escapeHtml((err && err.message) || "Decision test failed.") + "</span>";
  } finally { runBtn.disabled = false; }
}

function bindDecisionsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const saveBtn = document.getElementById("dec-save-btn"), stEl = document.getElementById("dec-status");
  if (saveBtn) {
    saveBtn.addEventListener("click", async function () {
      const mdl = ((document.getElementById("dec-model-input") || {}).value || "").trim();
      const r = await fetch("/api/decisions/config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ provider: decSelectedProv, model: mdl }) });
      const d = await safeJson(r);
      if (r.ok && d && d.status) { decisionState = d.status; syncDecisionSettingsUI(); if (stEl) { stEl.textContent = "Saved"; } }
      else if (stEl) { stEl.textContent = (d && d.detail) || "Save failed."; }
    });
  }
  const tsSave = document.getElementById("dec-typesafe-save-btn"), tsIn = document.getElementById("dec-typesafe-key");
  if (tsSave && tsIn) {
    tsSave.addEventListener("click", async function () {
      if (!tsIn.value.trim()) { return; }
      if (typeof saveAppApiKey === "function" && await saveAppApiKey("typesafe", tsIn.value, tsIn)) {
        decTypesafeReplace = false; await loadDecisionStatus();
      }
    });
  }
  const tsRep = document.getElementById("dec-typesafe-replace-btn"), tsRem = document.getElementById("dec-typesafe-remove-btn");
  if (tsRep) { tsRep.addEventListener("click", function () { decTypesafeReplace = true; syncDecisionSettingsUI(); if (tsIn) { tsIn.focus(); } }); }
  if (tsRem) { tsRem.addEventListener("click", async function () { if (typeof removeAppApiKey === "function") { await removeAppApiKey("typesafe"); await loadDecisionStatus(); } }); }
  const cpBtn = document.getElementById("dec-copy-pull-btn");
  if (cpBtn) { cpBtn.addEventListener("click", async function () { if (typeof copyTextSafe === "function" && await copyTextSafe("ollama pull nimble")) { showToast(t("copied_btn")); } }); }
  const testBtn = document.getElementById("dec-test-run-btn");
  if (testBtn) { testBtn.addEventListener("click", runDecisionTestPlayground); }
  const openSet = document.getElementById("open-settings-btn");
  if (openSet) { openSet.addEventListener("click", loadDecisionStatus); }
  loadDecisionStatus();
}
"""
