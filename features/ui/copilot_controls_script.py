"""Copilot Agent, Model & Output Format Selectors + Live Pane Accent Sync (True-DRY Reuse)."""

COPILOT_CONTROLS_SCRIPT: str = r"""
let cpAgentId = "", cpModelOverride = safeStorageGet("preferred_copilot_model", "") || "", cpProviderOverride = safeStorageGet("preferred_copilot_provider", "") || "", cpFormatId = "", cpFormatManual = false, cpFormatsRequested = false;
let cpAutonomyState = null;
const CP_TIER_SHORT = { review_all: "Ask", tier_1_only: "T1", tier_1_2: "T1–2", tier_1_3_patched: "T1–3" };
const CP_TIER_NAMES = { review_all: "Review All", tier_1_only: "Tier 1 Auto", tier_1_2: "Tier 1–2 Standard", tier_1_3_patched: "Tier 1–3 Patched" };

function cpEffectiveTier() {
  const ag = cpSelectedAgent(), aid = ((ag && ag.id) || cpAgentId || "").toLowerCase();
  if (!cpAutonomyState) { return "tier_1_2"; }
  const map = cpAutonomyState.agent_ceilings || {};
  return (aid && map[aid]) || cpAutonomyState.workspace_ceiling || "tier_1_2";
}

function syncCopilotTierUI() {
  const tier = cpEffectiveTier();
  const sel = document.getElementById("cp-tier-select"), badge = document.getElementById("cp-tier-badge");
  if (sel && sel.value !== tier) { sel.value = tier; }
  if (badge) {
    badge.textContent = CP_TIER_SHORT[tier] || "T1–2";
    badge.title = "Autonomy Tier: " + (CP_TIER_NAMES[tier] || tier) + " — click to change";
    badge.classList.toggle("is-ask", tier === "review_all");
    badge.classList.toggle("is-full", tier === "tier_1_3_patched");
  }
}

async function loadCopilotAutonomyTier() {
  try {
    const r = await fetch("/api/autonomy"), d = await safeJson(r);
    if (r.ok && d) { cpAutonomyState = d; syncCopilotTierUI(); }
  } catch (_e) {}
}

async function setCopilotAutonomyTier(nextTier) {
  const ag = cpSelectedAgent(), aid = ((ag && ag.id) || cpAgentId || "").toLowerCase();
  const scope = aid ? ("agent:" + aid) : "workspace";
  try {
    const r = await fetch("/api/autonomy/patch", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scope: scope, new_ceiling: nextTier, evidence: "Player adjusted Copilot autonomy tier from Copilot Options", note: "Switched in Copilot Options" }),
    });
    const d = await safeJson(r);
    if (!r.ok) {
      if (typeof showToast === "function") { showToast((d && d.detail) || "Could not change Autonomy Tier.", 3400); }
      syncCopilotTierUI(); return;
    }
    if (d && d.autonomy) { cpAutonomyState = d.autonomy; }
    syncCopilotTierUI();
    if (typeof showToast === "function") { showToast("Autonomy Tier (" + ((ag && ag.name) || "Workspace") + "): " + (CP_TIER_NAMES[nextTier] || nextTier), 2600); }
  } catch (_e) { syncCopilotTierUI(); }
}

function cpSelectedAgent() {
  const list = typeof agentTeam !== "undefined" && Array.isArray(agentTeam) && agentTeam.length ? agentTeam : [];
  const wanted = cpAgentId || (typeof activeAgentId !== "undefined" && activeAgentId) || (typeof defaultAgentId !== "undefined" && defaultAgentId) || "saga";
  return list.find(function (a) { return a.id === wanted; }) || list[0] || null;
}

function syncCopilotPaneAccent() {
  const pane = document.getElementById("right-panel-copilot");
  const aside = document.getElementById("inspector-sidebar");
  const dot = document.getElementById("cp-agent-dot");
  if (!pane) { return; }
  const syncOn = typeof syncAgentPalette === "undefined" || syncAgentPalette;
  const ag = syncOn ? cpSelectedAgent() : null;
  const pal = ag && typeof paletteColorsFor === "function" ? paletteColorsFor(ag.palette) : null;
  const onCopilot = typeof wbLayout === "undefined" || wbLayout.rightTab !== "inspector";
  if (pal && pal.accent) {
    const glow = pal.glow || pal.accent;
    pane.style.setProperty("--accent-seed", pal.accent);
    pane.style.setProperty("--accent", pal.accent);
    pane.style.setProperty("--accent-glow", glow);
    pane.style.setProperty("--cp-accent", pal.accent);
    pane.style.setProperty("--cp-glow", glow);
    if (dot) { dot.style.background = pal.accent; dot.style.boxShadow = "0 0 10px " + pal.accent; }
    if (aside) {
      aside.classList.toggle("has-cp-aura", onCopilot);
      if (onCopilot) { aside.style.setProperty("--cp-accent", pal.accent); aside.style.setProperty("--cp-glow", glow); }
      else { aside.style.removeProperty("--cp-accent"); aside.style.removeProperty("--cp-glow"); }
    }
  } else {
    ["--accent-seed", "--accent", "--accent-glow", "--cp-accent", "--cp-glow"].forEach(function (k) { pane.style.removeProperty(k); });
    if (dot) { dot.style.background = ""; dot.style.boxShadow = ""; }
    if (aside) { aside.classList.remove("has-cp-aura"); aside.style.removeProperty("--cp-accent"); aside.style.removeProperty("--cp-glow"); }
  }
}

function syncCopilotControls() {
  const agSel = document.getElementById("cp-agent-select");
  if (agSel && typeof populateAgentSelect === "function") {
    const wanted = cpAgentId || (typeof activeAgentId !== "undefined" && activeAgentId) || (typeof defaultAgentId !== "undefined" && defaultAgentId) || "saga";
    cpAgentId = populateAgentSelect(agSel, wanted);
  }
  const ag = cpSelectedAgent();
  const mdlSel = document.getElementById("cp-model-select");
  if (mdlSel) {
    const pinnedProv = ag && ag.model_provider ? String(ag.model_provider).trim().toLowerCase() : "";
    const pinnedModel = ag && ag.model_name ? String(ag.model_name).trim() : "";
    if (pinnedProv && pinnedModel) {
      const label = (pinnedProv === "builtin" && typeof formatBuiltinModelLabel === "function") ? formatBuiltinModelLabel(pinnedModel) : pinnedModel;
      mdlSel.innerHTML = "<option value='" + escapeHtml(pinnedModel) + "' data-provider='" + escapeHtml(pinnedProv) + "' selected>" + escapeHtml(t("cp_pinned_prefix") + label) + "</option>";
      mdlSel.disabled = true;
      mdlSel.title = t("cp_model_pinned_tip", { agent: (ag && ag.name) || "Agent" });
    } else if (typeof modelEl !== "undefined" && modelEl) {
      mdlSel.innerHTML = modelEl.innerHTML;
      mdlSel.disabled = modelEl.disabled;
      mdlSel.title = t("cp_model_aria");
      const opts = Array.from(mdlSel.options);
      const saved = cpModelOverride
        ? (opts.find(function (o) { return o.value === cpModelOverride && (!cpProviderOverride || o.dataset.provider === cpProviderOverride); }) || opts.find(function (o) { return o.value === cpModelOverride; }))
        : null;
      if (saved) { mdlSel.selectedIndex = saved.index; }
      else if (modelEl.selectedIndex >= 0 && modelEl.selectedIndex < opts.length) { mdlSel.selectedIndex = modelEl.selectedIndex; }
    }
  }
  const fmtSel = document.getElementById("cp-format-select");
  if (fmtSel) {
    const fmts = typeof availableFormats !== "undefined" && Array.isArray(availableFormats) ? availableFormats : [];
    if (!fmts.length && !cpFormatsRequested && typeof loadOutputFormats === "function") {
      cpFormatsRequested = true;
      loadOutputFormats().then(function () { syncCopilotControls(); });
    }
    if (!cpFormatManual) {
      cpFormatId = [ag?.default_format, workspaceConfig.default_answer_format].find(id => fmts.some(f => f.id === id)) || "";
    }
    const activeFmt = fmts.some(function (f) { return f.id === cpFormatId; }) ? cpFormatId : "";
    fmtSel.innerHTML = "<option value=''>" + escapeHtml(t("cp_fmt_default")) + "</option>" + fmts.map(function (f) {
      return "<option value='" + escapeHtml(f.id) + "'" + (f.id === activeFmt ? " selected" : "") + ">" + escapeHtml(f.name) + "</option>";
    }).join("");
    fmtSel.value = activeFmt;
    fmtSel.title = t("cp_format_aria");
  }
  syncCopilotPaneAccent();
  if (typeof syncCopilotVerbosityUI === "function") { syncCopilotVerbosityUI(); }
}

function cpResolveRequestConfig() {
  const ag = cpSelectedAgent();
  const agentId = (ag && ag.id) || cpAgentId || (typeof activeAgentId !== "undefined" && activeAgentId) || "saga";
  const mdlSel = document.getElementById("cp-model-select");
  const opt = mdlSel && mdlSel.selectedIndex >= 0 ? mdlSel.options[mdlSel.selectedIndex] : null;
  const prov = (opt && opt.dataset && opt.dataset.provider) || cpProviderOverride || (typeof providerEl !== "undefined" && providerEl && providerEl.value) || "ollama";
  const model = (opt && opt.value) || cpModelOverride || (typeof modelEl !== "undefined" && modelEl && modelEl.value.trim()) || "";
  const fmtSel = document.getElementById("cp-format-select");
  const formatId = (fmtSel && fmtSel.value) || cpFormatId || "";
  const fmtObj = formatId && typeof availableFormats !== "undefined" && Array.isArray(availableFormats)
    ? availableFormats.find(function (f) { return f.id === formatId; }) : null;
  const agCls = ag && ag.realm_class && typeof realmClassLabel === "function" ? realmClassLabel(ag.realm_class) : "";
  return {
    agentId: agentId,
    agentName: (ag && ag.name) || agentId,
    agentClass: agCls,
    provider: prov,
    model: model || null,
    formatId: cpFormatManual ? formatId : null,
    formatName: fmtObj ? fmtObj.name : "",
  };
}

function cpMsgMetaHtml(meta) {
  const parts = meta ? [meta.agent_name, meta.model, meta.format_name].filter(Boolean) : [];
  return parts.length ? ("<div class='cp-msg-meta'>" + escapeHtml(parts.join(" · ")) + "</div>") : "";
}

function cpCopyBtnHtml(key, extraCls) {
  const ico = typeof COPY_SVG !== "undefined" ? COPY_SVG : "⧉";
  return "<button type='button' data-cp-copy='" + escapeHtml(key) + "' class='cp-icon-btn" + (extraCls ? (" " + extraCls) : "") + "' title='" + escapeHtml(t("copy_btn")) + "' aria-label='" + escapeHtml(t("copy_btn")) + "'>" + ico + "</button>";
}

function cpBindCopyButtons(box, resolveText) {
  if (!box) { return; }
  box.querySelectorAll("[data-cp-copy]").forEach(function (btn) {
    btn.addEventListener("click", async function () {
      const txt = resolveText(btn.getAttribute("data-cp-copy") || "");
      if (!txt) { return; }
      const ok = typeof copyTextSafe === "function" ? await copyTextSafe(txt) : false;
      if (ok) {
        const orig = btn.innerHTML;
        btn.innerHTML = typeof CHECK_SVG !== "undefined" ? CHECK_SVG : "✓";
        btn.classList.add("is-copied");
        setTimeout(function () { if (btn.isConnected) { btn.innerHTML = orig; btn.classList.remove("is-copied"); } }, 1500);
      }
    });
  });
}

async function cpJsonReq(url, method, body, useArea) {
  const fn = useArea ? areaFetch : fetch;
  const res = await fn(url, { method: method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await safeJson(res);
  if (!res.ok) { throw new Error((data && data.detail) || "Action failed."); }
  return data;
}

async function cpSyncDocUi(docId, nextText, data) {
  const tab = typeof centerChatTabs !== "undefined" ? centerChatTabs.find(function (tb) { return tb.kind === "file" && tb.docId === docId; }) : null;
  if (tab) { tab.rawContent = nextText; tab.dirty = false; if (activeCenterTabId === tab.id && typeof renderCenterFileTab === "function") { renderCenterFileTab(tab); } }
  if (typeof applyWorkspacePayload === "function") { applyWorkspacePayload(data); }
  if (typeof loadGuidesCatalog === "function") { await loadGuidesCatalog(null); }
  if (typeof renderCenterChatTabs === "function") { renderCenterChatTabs(); }
}

async function cpSyncWorkUi() {
  if (typeof loadWorkBoardSummary === "function") { await loadWorkBoardSummary(true); }
  if (typeof wbViewOpen !== "undefined" && wbViewOpen && typeof renderWorkBoardAll === "function") { renderWorkBoardAll(); }
  if (typeof broadcastToEmbedFrames === "function") { broadcastToEmbedFrames({ type: "realm:sync-area" }); }
}

function bindCopilotControlsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const agSel = document.getElementById("cp-agent-select");
  const mdlSel = document.getElementById("cp-model-select");
  const fmtSel = document.getElementById("cp-format-select");
  if (agSel) {
    agSel.addEventListener("change", function () {
      cpAgentId = agSel.value;
      cpFormatManual = false;
      syncCopilotControls();
      syncCopilotTierUI();
    });
  }
  const tierSel = document.getElementById("cp-tier-select");
  if (tierSel) { tierSel.addEventListener("change", function () { setCopilotAutonomyTier(tierSel.value); }); }
  loadCopilotAutonomyTier();
  if (mdlSel) {
    mdlSel.addEventListener("change", function () {
      const opt = mdlSel.selectedOptions && mdlSel.selectedOptions[0];
      cpModelOverride = mdlSel.value || "";
      cpProviderOverride = (opt && opt.dataset && opt.dataset.provider) || "";
      safeStorageSet("preferred_copilot_model", cpModelOverride);
      safeStorageSet("preferred_copilot_provider", cpProviderOverride);
    });
  }
  if (fmtSel) {
    fmtSel.addEventListener("change", function () {
      cpFormatId = fmtSel.value || "";
      cpFormatManual = true;
    });
  }
  syncCopilotControls();
}
"""
