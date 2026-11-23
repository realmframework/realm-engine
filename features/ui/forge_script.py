"""Client controller for AI Engineering & Forge Hub (Skills, MCP Client Hub & A2A Delegation)."""

FORGE_SCRIPT: str = r"""
let forgeActiveTab = "skills";
let forgeSkillsData = null;
let forgeMcpData = null;
let forgeA2AData = null;
let forgePendingApproval = null;

function setForgeTab(tab) {
  const safe = ["skills", "mcp", "a2a", "packs"].includes(tab) ? tab : "skills";
  forgeActiveTab = safe;
  document.querySelectorAll("#forge-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-fg-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    const panel = document.getElementById("fg-panel-" + (btn.getAttribute("data-fg-tab") || ""));
    if (panel) { panel.hidden = !on; }
  });
  const body = document.querySelector("#forge-modal .mem-body"); if (body) { body.scrollTop = 0; }
}
function setForgeStatus(msg) { const el = document.getElementById("fg-status"); if (el && msg) { el.textContent = msg; } }

function hydrateSkillForm(sk) {
  const setV = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v || ""; } };
  setV("fg-sk-name", sk ? sk.name : "");
  setV("fg-sk-slug", sk ? sk.slug : "");
  setV("fg-sk-desc", sk ? sk.description : "");
  setV("fg-sk-triggers", sk && Array.isArray(sk.triggers) ? sk.triggers.join(", ") : "");
  setV("fg-sk-classes", sk && Array.isArray(sk.realm_classes) ? sk.realm_classes.join(", ") : "");
  setV("fg-sk-body", sk ? sk.body : "");
}

function renderForgeSkills(ov) {
  if (!ov) { return; }
  forgeSkillsData = ov;
  const cnt = document.getElementById("fg-skills-cnt");
  if (cnt) { cnt.textContent = String(ov.enabled_count || 0); cnt.hidden = !(ov.enabled_count > 0); }
  const tplBox = document.getElementById("fg-sk-templates");
  if (tplBox) {
    const tpls = Array.isArray(ov.templates) ? ov.templates : [];
    tplBox.innerHTML = tpls.map(function (tp, i) {
      return "<button type='button' data-sk-tpl='" + i + "' class='fg-chip'>+ " + escapeHtml(tp.name) + "</button>";
    }).join("");
    tplBox.querySelectorAll("[data-sk-tpl]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const tp = tpls[Number(btn.getAttribute("data-sk-tpl"))];
        if (tp) { hydrateSkillForm(tp); setForgeStatus(t("fg_sk_tpl_loaded")); }
      });
    });
  }
  const list = document.getElementById("fg-skills-list");
  if (!list) { return; }
  const skills = Array.isArray(ov.skills) ? ov.skills : [];
  if (!skills.length) {
    list.innerHTML = "<div class='mem-card text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("fg_sk_empty")) + "</div>";
    return;
  }
  list.innerHTML = skills.map(function (sk) {
    const badges = (sk.realm_classes || []).map(function (c) { return typeof realmClassBadgeHtml === "function" ? realmClassBadgeHtml(c) : ""; }).join(" ");
    return "<article class='mem-card' data-skill-slug='" + escapeHtml(sk.slug) + "'>"
      + "<div class='mem-card-top'><div class='min-w-0 flex-1'><div class='mem-card-title'>" + escapeHtml(sk.name) + " <span class='text-2xs font-mono text-[#4BB8E8]'>" + escapeHtml(sk.slug) + "</span></div>"
      + "<p class='mem-card-copy mt-0.5'>" + escapeHtml(sk.description || "") + "</p></div>"
      + "<input type='checkbox' switch role='switch' aria-label='" + escapeHtml(sk.name) + "' data-sk-tog='" + escapeHtml(sk.slug) + "'" + (sk.enabled ? " checked" : "") + "/></div>"
      + "<div class='mem-card-foot'><div class='flex items-center gap-1.5 flex-wrap'>" + badges + "</div>"
      + "<div class='flex items-center gap-1.5'><button type='button' data-sk-edit='" + escapeHtml(sk.slug) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_edit")) + "</button>"
      + "<button type='button' data-sk-del='" + escapeHtml(sk.slug) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_delete")) + "</button></div></div></article>";
  }).join("");
  list.querySelectorAll("[data-sk-tog]").forEach(function (el) {
    el.addEventListener("change", function () { forgeMutate("/api/skills/" + encodeURIComponent(el.getAttribute("data-sk-tog") || "") + "/toggle", "PATCH", { enabled: Boolean(el.checked) }, renderForgeSkills, t("fg_sk_saved")); });
  });
  list.querySelectorAll("[data-sk-edit]").forEach(function (btn) {
    btn.addEventListener("click", function () { const sk = skills.find(function (x) { return x.slug === btn.getAttribute("data-sk-edit"); }); if (sk) { hydrateSkillForm(sk); } });
  });
  list.querySelectorAll("[data-sk-del]").forEach(function (btn) {
    btn.addEventListener("click", function () { forgeMutate("/api/skills/" + encodeURIComponent(btn.getAttribute("data-sk-del") || ""), "DELETE", null, renderForgeSkills, t("fg_sk_deleted")); });
  });
}

function renderForgeMcp(ov) {
  if (!ov) { return; }
  forgeMcpData = ov;
  const servers = Array.isArray(ov.servers) ? ov.servers : [];
  const cnt = document.getElementById("fg-mcp-cnt");
  if (cnt) { cnt.textContent = String(servers.length); cnt.hidden = !servers.length; }
  if (typeof renderForgeCreatorMcpPresets === "function") { renderForgeCreatorMcpPresets(ov); }
  const list = document.getElementById("fg-mcp-list");
  if (!list) { return; }
  if (!servers.length) {
    list.innerHTML = "<div class='mem-card text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("fg_mcp_empty")) + "</div>";
    return;
  }
  list.innerHTML = servers.map(function (s) {
    const target = s.transport === "http" ? s.url : (s.command + (s.args && s.args.length ? " " + s.args.join(" ") : ""));
    const stHtml = s.last_error ? ("<span class='fg-err'>" + escapeHtml(s.last_error) + "</span>")
      : (s.last_tested_at ? ("<span class='fg-ok'>" + escapeHtml(t("fg_mcp_ok")) + " (" + (s.discovered_tools || []).length + ")</span>") : "");
    const toolsHtml = (s.discovered_tools || []).map(function (tl) {
      const pol = tl.policy || s.default_policy || "ask";
      return "<div class='fg-tool-row' data-mcp-tool='" + escapeHtml(tl.name) + "'>"
        + "<div class='min-w-0 flex-1'><div class='text-xs font-mono font-semibold text-[#EEF2F8]'>" + escapeHtml(tl.name) + "</div>"
        + "<div class='text-2xs text-[#738196] truncate'>" + escapeHtml(tl.description || "") + "</div></div>"
        + "<div class='flex items-center gap-1.5 shrink-0'>"
        + "<select aria-label='Policy for " + escapeHtml(tl.name) + "' data-pol-srv='" + escapeHtml(s.id) + "' data-pol-tool='" + escapeHtml(tl.name) + "' class='mod-agent-sel'>"
        + "<option value='allow'" + (pol === "allow" ? " selected" : "") + ">Allow</option>"
        + "<option value='ask'" + (pol === "ask" ? " selected" : "") + ">Ask</option>"
        + "<option value='block'" + (pol === "block" ? " selected" : "") + ">Block</option></select>"
        + "<button type='button' data-sch-srv='" + escapeHtml(s.id) + "' data-sch-tool='" + escapeHtml(tl.name) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_mcp_schema_btn")) + "</button>"
        + "<button type='button' data-run-srv='" + escapeHtml(s.id) + "' data-run-tool='" + escapeHtml(tl.name) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_mcp_run")) + "</button>"
        + "</div></div>";
    }).join("");
    return "<article class='mem-card' data-mcp-id='" + escapeHtml(s.id) + "'>"
      + "<div class='mem-card-top'><div class='min-w-0 flex-1'><div class='flex items-center gap-2 flex-wrap'>"
      + "<span class='mod-badge mod-badge-cls'>" + escapeHtml(s.transport) + "</span><span class='mem-card-title'>" + escapeHtml(s.name) + "</span>" + stHtml + "</div>"
      + "<div class='text-2xs font-mono text-[#738196] truncate mt-0.5'>" + escapeHtml(target) + "</div></div>"
      + "<div class='flex items-center gap-1.5 shrink-0'>"
      + "<button type='button' data-mcp-test='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_mcp_test")) + "</button>"
      + "<button type='button' data-mcp-del='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_delete")) + "</button>"
      + "</div></div>" + (toolsHtml ? ("<div class='flex flex-col gap-1.5 mt-1'>" + toolsHtml + "</div>") : "") + "</article>";
  }).join("");
  list.querySelectorAll("[data-mcp-test]").forEach(function (btn) {
    btn.addEventListener("click", function () { forgeMutate("/api/mcp-hub/servers/" + encodeURIComponent(btn.getAttribute("data-mcp-test") || "") + "/test", "POST", null, renderForgeMcp, t("fg_mcp_tested")); });
  });
  list.querySelectorAll("[data-mcp-del]").forEach(function (btn) {
    btn.addEventListener("click", function () { forgeMutate("/api/mcp-hub/servers/" + encodeURIComponent(btn.getAttribute("data-mcp-del") || ""), "DELETE", null, renderForgeMcp, t("fg_mcp_deleted")); });
  });
  list.querySelectorAll("[data-pol-srv]").forEach(function (sel) {
    sel.addEventListener("change", function () { forgeMutate("/api/mcp-hub/servers/" + encodeURIComponent(sel.getAttribute("data-pol-srv") || "") + "/policy", "PATCH", { tool_name: sel.getAttribute("data-pol-tool") || "", policy: sel.value }, renderForgeMcp, t("fg_mcp_pol_saved")); });
  });
  list.querySelectorAll("[data-sch-srv]").forEach(function (btn) { btn.addEventListener("click", function () { if (typeof inspectForgeMcpToolSchema === "function") { inspectForgeMcpToolSchema(btn.getAttribute("data-sch-srv") || "", btn.getAttribute("data-sch-tool") || ""); } }); });
  list.querySelectorAll("[data-run-srv]").forEach(function (btn) { btn.addEventListener("click", function () { callForgeMcpTool(btn.getAttribute("data-run-srv") || "", btn.getAttribute("data-run-tool") || "", false, {}); }); });
}

async function callForgeMcpTool(serverId, toolName, approved, customArgs) {
  const resEl = document.getElementById("fg-mcp-result"), apprBox = document.getElementById("fg-mcp-approval"), apprCopy = document.getElementById("fg-mcp-appr-copy");
  const argsObj = customArgs && typeof customArgs === "object" ? customArgs : {};
  try {
    const res = await fetch("/api/mcp-hub/servers/" + encodeURIComponent(serverId) + "/call", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tool_name: toolName, arguments: argsObj, approved: Boolean(approved) }),
    });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Tool call failed."); }
    if (data && data.status === "approval_required") {
      forgePendingApproval = { serverId: serverId, toolName: toolName, args: argsObj };
      const tierTxt = data.action_tier ? (" [" + String(data.action_tier).replace("_", " ").toUpperCase() + "]") : "";
      if (apprCopy) { apprCopy.textContent = (data.server_name || serverId) + " → " + toolName + "(" + JSON.stringify(argsObj) + ")" + tierTxt + (data.reason ? (" — " + data.reason) : ""); }
      if (apprBox) { apprBox.hidden = false; }
      setForgeStatus(t("fg_mcp_appr_wait"));
      return;
    }
    if (apprBox) { apprBox.hidden = true; }
    forgePendingApproval = null;
    if (resEl) { resEl.hidden = false; resEl.textContent = JSON.stringify(data.result || data, null, 2); }
    setForgeStatus(t("fg_mcp_ran_ok"));
  } catch (err) {
    if (apprBox) { apprBox.hidden = true; }
    setForgeStatus(err.message || "Tool call failed.");
  }
}

function syncA2ARuleCheckbox() {
  const fromEl = document.getElementById("fg-a2a-from"), toEl = document.getElementById("fg-a2a-to"), chk = document.getElementById("fg-a2a-rule-chk");
  if (!fromEl || !toEl || !chk || !forgeA2AData) { return; }
  const rules = Array.isArray(forgeA2AData.rules) ? forgeA2AData.rules : [];
  const hit = rules.find(function (r) { return r.from_agent === fromEl.value && r.to_agent === toEl.value; });
  chk.checked = hit ? Boolean(hit.allowed) : true;
}

function renderForgeA2A(ov) {
  if (!ov) { return; }
  forgeA2AData = ov;
  const cards = Array.isArray(ov.cards) ? ov.cards : [];
  const handoffs = Array.isArray(ov.handoffs) ? ov.handoffs : [];
  const cnt = document.getElementById("fg-a2a-cnt");
  if (cnt) { cnt.textContent = String(handoffs.length); cnt.hidden = !handoffs.length; }
  const fromEl = document.getElementById("fg-a2a-from"), toEl = document.getElementById("fg-a2a-to");
  if (fromEl && toEl && cards.length) {
    const prevF = fromEl.value || cards[0].id, prevT = toEl.value || (cards[1] ? cards[1].id : cards[0].id);
    const opts = cards.map(function (c) {
      return "<option value='" + escapeHtml(c.id) + "'>" + escapeHtml(c.name) + (c.realm_class ? " (" + escapeHtml(c.realm_class) + ")" : "") + "</option>";
    }).join("");
    fromEl.innerHTML = opts; toEl.innerHTML = opts;
    fromEl.value = prevF; toEl.value = prevT === prevF && cards[1] ? cards[1].id : prevT;
    syncA2ARuleCheckbox();
  }
  if (typeof renderForgeA2AMap === "function") { renderForgeA2AMap(ov); }
  const cBox = document.getElementById("fg-a2a-cards");
  if (cBox) {
    cBox.innerHTML = cards.map(function (c, idx) {
      const cls = typeof realmClassBadgeHtml === "function" ? realmClassBadgeHtml(c.realm_class) : "";
      return "<article class='mem-card' data-a2a-card='" + escapeHtml(c.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'>" + cls + "<span class='mem-card-title'>" + escapeHtml(c.name) + "</span></div>"
        + "<button type='button' data-a2a-copy='" + idx + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("copy_btn")) + "</button></div>"
        + "<p class='mem-card-copy'>" + escapeHtml(c.description || "") + "</p>"
        + "<span class='text-2xs font-mono text-[#738196]'>skills: " + (c.skills || []).length + " · id: " + escapeHtml(c.id) + "</span></article>";
    }).join("");
    cBox.querySelectorAll("[data-a2a-copy]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const card = cards[Number(btn.getAttribute("data-a2a-copy"))];
        if (card && navigator.clipboard) { navigator.clipboard.writeText(JSON.stringify(card, null, 2)).catch(function () {}); setForgeStatus(t("fg_a2a_copied")); }
      });
    });
  }
  const tBox = document.getElementById("fg-a2a-traces");
  if (tBox) {
    if (!handoffs.length) {
      tBox.innerHTML = "<div class='mem-card text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("fg_a2a_empty")) + "</div>";
    } else {
      tBox.innerHTML = handoffs.slice(0, 12).map(function (h) {
        const cls = typeof realmClassBadgeHtml === "function" ? realmClassBadgeHtml(h.to_class) : "";
        return "<article class='mem-card' data-a2a-handoff='" + escapeHtml(h.id) + "'><div class='mem-card-top'>"
          + "<div class='flex items-center gap-2 flex-wrap'><span class='mem-card-title'>" + escapeHtml(h.from_agent) + " → " + escapeHtml(h.to_agent) + "</span>" + cls + "</div>"
          + "<span class='mod-pill'>" + escapeHtml(h.status) + "</span></div>"
          + "<p class='mem-card-copy text-[#EEF2F8]'>" + escapeHtml(h.task) + "</p>"
          + "<pre class='mem-daily-pre' style='max-height:9rem'>" + escapeHtml(h.output || "") + "</pre></article>";
      }).join("");
    }
  }
}

async function forgeMutate(url, method, body, renderFn, okMsg) {
  try {
    const res = await fetch(url, { method: method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Request failed."); }
    if (renderFn) { renderFn(data.overview || data); }
    if (okMsg) { setForgeStatus(okMsg); }
    return data;
  } catch (err) {
    setForgeStatus(err.message || "Request failed.");
    return null;
  }
}

async function loadForgeAll() {
  const fetchOne = async function (url, fn) {
    try { const r = await fetch(url); const d = await safeJson(r); if (r.ok && d) { fn(d); } } catch (_e) {}
  };
  await Promise.all([fetchOne("/api/skills", renderForgeSkills), fetchOne("/api/mcp-hub", renderForgeMcp), fetchOne("/api/a2a", renderForgeA2A)]);
  if (typeof loadForgeCreatorExtras === "function") { await loadForgeCreatorExtras(); }
}

async function openForgeHub(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("ai_engineering")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("forge-modal");
  if (!modal) { return; }
  setForgeTab(tab || forgeActiveTab || "skills");
  await loadForgeAll();
  if (!modal.open) { modal.showModal(); }
}

function bindForgeUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const railBtn = document.getElementById("rail-forge-btn"), modal = document.getElementById("forge-modal");
  if (railBtn) { railBtn.addEventListener("click", function () { openForgeHub("skills"); }); }
  const closeBtn = document.getElementById("close-forge-modal"), doneBtn = document.getElementById("fg-done-btn");
  if (closeBtn && modal) { closeBtn.addEventListener("click", function () { modal.close(); }); }
  if (doneBtn && modal) { doneBtn.addEventListener("click", function () { modal.close(); }); }
  document.querySelectorAll("#forge-tablist [role='tab']").forEach(function (btn) { btn.addEventListener("click", function () { setForgeTab(btn.getAttribute("data-fg-tab") || "skills"); }); });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#forge-tablist [role='tab']", function (btn) { setForgeTab(btn.getAttribute("data-fg-tab") || "skills"); }); }
  const newSk = document.getElementById("fg-sk-new-btn");
  if (newSk) { newSk.addEventListener("click", function () { hydrateSkillForm(null); }); }
  const skForm = document.getElementById("fg-sk-form");
  if (skForm) {
    skForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const val = function (id) { const el = document.getElementById(id); return el ? el.value.trim() : ""; };
      const csv = function (s) { return s ? s.split(",").map(function (x) { return x.trim(); }).filter(Boolean) : []; };
      if (!val("fg-sk-name")) { return; }
      await forgeMutate("/api/skills", "POST", {
        name: val("fg-sk-name"), slug: val("fg-sk-slug"), description: val("fg-sk-desc"),
        triggers: csv(val("fg-sk-triggers")), realm_classes: csv(val("fg-sk-classes")), body: val("fg-sk-body"), enabled: true,
      }, renderForgeSkills, t("fg_sk_saved"));
      loadForgeAll();
    });
  }
  const testForm = document.getElementById("fg-sk-test-form");
  if (testForm) {
    testForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const q = (document.getElementById("fg-sk-test-q") || {}).value || "";
      const cls = (document.getElementById("fg-sk-test-cls") || {}).value || "";
      if (!q.trim()) { return; }
      const d = await forgeMutate("/api/skills/test-match", "POST", { query: q.trim(), realm_class: cls }, null, "");
      const out = document.getElementById("fg-sk-test-out");
      if (out && d) {
        out.textContent = "Listed: " + ((d.eligible_slugs || []).join(", ") || "none") + "\nFull-loaded: " + ((d.triggered_slugs || []).join(", ") || "none") + "\nEst. tokens: ~" + (d.estimated_tokens || 0) + "\n\n" + (d.prompt_preview || "(zero tokens — no skills active)");
      }
    });
  }
  const presetBtn = document.getElementById("fg-mcp-preset-btn");
  if (presetBtn) {
    presetBtn.addEventListener("click", async function () {
      const p = forgeMcpData && forgeMcpData.self_preset;
      if (!p) { return; }
      const d = await forgeMutate("/api/mcp-hub/servers", "POST", p, renderForgeMcp, t("fg_mcp_saved"));
      if (d && d.server) { forgeMutate("/api/mcp-hub/servers/" + encodeURIComponent(d.server.id) + "/test", "POST", null, renderForgeMcp, t("fg_mcp_tested")); }
    });
  }
  const impTog = document.getElementById("fg-mcp-json-toggle"), impForm = document.getElementById("fg-mcp-import-form");
  if (impTog && impForm) { impTog.addEventListener("click", function () { impForm.hidden = !impForm.hidden; }); }
  if (impForm) {
    impForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const ta = document.getElementById("fg-mcp-import-ta");
      if (!ta || !ta.value.trim()) { return; }
      const ok = await forgeMutate("/api/mcp-hub/import-json", "POST", { raw_json: ta.value.trim() }, renderForgeMcp, t("fg_mcp_imported"));
      if (ok) { ta.value = ""; impForm.hidden = true; }
    });
  }
  const mcpForm = document.getElementById("fg-mcp-form");
  if (mcpForm) {
    mcpForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const val = function (id) { const el = document.getElementById(id); return el ? el.value.trim() : ""; };
      const tr = val("fg-mcp-transport") || "stdio", tgt = val("fg-mcp-target"), argsStr = val("fg-mcp-args");
      if (!val("fg-mcp-name") || !tgt) { return; }
      const ok = await forgeMutate("/api/mcp-hub/servers", "POST", {
        name: val("fg-mcp-name"), transport: tr, default_policy: val("fg-mcp-policy") || "ask",
        command: tr === "stdio" ? tgt : "", args: tr === "stdio" && argsStr ? argsStr.split(/\s+/).filter(Boolean) : [],
        url: tr === "http" ? tgt : "", enabled: true,
      }, renderForgeMcp, t("fg_mcp_saved"));
      if (ok) { mcpForm.reset(); }
    });
  }
  const apCancel = document.getElementById("fg-mcp-appr-cancel"), apOk = document.getElementById("fg-mcp-appr-ok");
  if (apCancel) { apCancel.addEventListener("click", function () { forgePendingApproval = null; const b = document.getElementById("fg-mcp-approval"); if (b) { b.hidden = true; } }); }
  if (apOk) { apOk.addEventListener("click", function () { if (forgePendingApproval) { callForgeMcpTool(forgePendingApproval.serverId, forgePendingApproval.toolName, true, forgePendingApproval.args || {}); } }); }
  const wkCopy = document.getElementById("fg-a2a-copy-wk");
  if (wkCopy) { wkCopy.addEventListener("click", function () { if (forgeA2AData && forgeA2AData.well_known_card && navigator.clipboard) { navigator.clipboard.writeText(JSON.stringify(forgeA2AData.well_known_card, null, 2)).catch(function () {}); setForgeStatus(t("fg_a2a_copied")); } }); }
  const a2aFrom = document.getElementById("fg-a2a-from"), a2aTo = document.getElementById("fg-a2a-to"), a2aChk = document.getElementById("fg-a2a-rule-chk");
  if (a2aFrom) { a2aFrom.addEventListener("change", function () { syncA2ARuleCheckbox(); if (typeof renderForgeA2AMap === "function" && forgeA2AData) { renderForgeA2AMap(forgeA2AData); } }); }
  if (a2aTo) { a2aTo.addEventListener("change", function () { syncA2ARuleCheckbox(); if (typeof renderForgeA2AMap === "function" && forgeA2AData) { renderForgeA2AMap(forgeA2AData); } }); }
  if (a2aChk && a2aFrom && a2aTo) { a2aChk.addEventListener("change", function () { forgeMutate("/api/a2a/rules", "PATCH", { from_agent: a2aFrom.value, to_agent: a2aTo.value, allowed: Boolean(a2aChk.checked) }, renderForgeA2A, t("fg_a2a_rule_saved")); }); }
  const a2aForm = document.getElementById("fg-a2a-form");
  if (a2aForm) {
    a2aForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const inp = document.getElementById("fg-a2a-task"), modeEl = document.getElementById("fg-a2a-mode");
      if (!inp || !inp.value.trim() || !a2aFrom || !a2aTo) { return; }
      const ok = await forgeMutate("/api/a2a/delegate", "POST", { from_agent: a2aFrom.value, to_agent: a2aTo.value, task: inp.value.trim(), mode: modeEl ? modeEl.value : "dry_run" }, renderForgeA2A, t("fg_a2a_delegated"));
      if (ok) { inp.value = ""; }
    });
  }
}
"""
