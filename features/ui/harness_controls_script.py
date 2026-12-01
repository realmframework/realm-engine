"""Settings, Global Shortcuts Guard, Engine Inspector Workspace Rules & Lifecycle Hooks controller."""

HARNESS_CONTROLS_SCRIPT: str = r"""
let harnessStatus = null;

function syncHarnessSettingsUI() {
  const cfg = typeof workspaceConfig !== "undefined" && workspaceConfig ? workspaceConfig : {};
  const kbd = document.getElementById("cfg-shortcuts-toggle");
  if (kbd) { kbd.checked = cfg.shortcuts_enabled !== false; }
  const up = document.getElementById("cfg-util-provider"), um = document.getElementById("cfg-util-model");
  if (up) { up.value = cfg.utility_provider || ""; }
  if (um) { um.value = cfg.utility_model || ""; }
}

async function saveHarnessAppearancePatch(patch) {
  const r = await areaFetch("/api/workspace/appearance", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
  if (!r.ok) { return false; }
  const d = await safeJson(r);
  if (d && d.config) { workspaceConfig = d.config; }
  syncHarnessSettingsUI();
  return true;
}

async function loadHarnessStatus() {
  try {
    const r = await areaFetch("/api/harness/status");
    if (!r.ok) { return null; }
    const d = await safeJson(r);
    if (!d) { return null; }
    harnessStatus = d;
    const wtWrap = document.getElementById("hr-worktree-wrap"), sbxWrap = document.getElementById("hr-sandbox-wrap"), spWrap = document.getElementById("hr-specs-wrap");
    const toolsOn = typeof cpHarnessMode !== "undefined" && cpHarnessMode === "agent";
    if (wtWrap) { wtWrap.hidden = !toolsOn || !Boolean(d.is_git_repo); }
    const sbx = d.sandbox || {};
    if (sbxWrap) {
      sbxWrap.hidden = !toolsOn || !Boolean(sbx.available);
      const sd = document.getElementById("hr-sandbox-desc");
      if (sd && sbx.default_driver) { sd.textContent = "Run checks via " + String(sbx.default_driver) + " (--network=none)"; }
    }
    const sp = d.specs || {};
    if (spWrap) {
      spWrap.hidden = !toolsOn || !(Number(sp.total || 0) > 0);
      const spd = document.getElementById("hr-specs-desc");
      if (spd && sp.total) { spd.textContent = "Verify against " + String(sp.total) + " active REQ specs"; }
    }
    const rwBtn = document.getElementById("hr-rewind-last-btn");
    const cps = Array.isArray(d.checkpoints) ? d.checkpoints : [];
    if (rwBtn) {
      rwBtn.hidden = !cps.length;
      rwBtn.dataset.cpId = cps.length ? cps[0].id : "";
      rwBtn.title = cps.length ? (cps[0].summary || cps[0].id) : "";
    }
    renderHarnessHooks(Array.isArray(d.hooks) ? d.hooks : []);
    if (typeof syncInspectorSidebar === "function" && typeof wbLayout !== "undefined" && wbLayout.rightOpen && wbLayout.rightTab === "inspector") {
      syncInspectorSidebar();
    }
    return d;
  } catch (_e) { return null; }
}

function appendHarnessInspectorCard(body) {
  if (!body) { return; }
  if (!harnessStatus) { loadHarnessStatus(); return; }
  const rules = harnessStatus.rules || {};
  const card = document.createElement("div");
  card.id = "inspector-harness-rules";
  card.className = "rounded-xl bg-[#04060F] border border-white/10 p-3 flex flex-col gap-2 text-xs";
  const badge = rules.found
    ? ("<span class='ch-badge " + (rules.trusted ? "ch-badge-ok" : "ch-badge-pend") + "'>" + escapeHtml(rules.trusted ? t("hr_rules_active") : t("hr_rules_untrusted")) + "</span>")
    : "";
  const info = rules.found
    ? ("<div class='font-mono text-[#EEF2F8]'>" + escapeHtml(rules.filename) + " · " + fmtTokens(rules.approx_tokens || rules.tokens || 0) + " tok</div>")
    : ("<div class='text-[#738196]'>" + escapeHtml(t("hr_rules_none")) + "</div>");
  const trustBtn = (rules.found && rules.is_linked)
    ? ("<button id='hr-trust-rules-btn' type='button' class='wb-btn wb-btn-sm self-start'>" + escapeHtml(rules.trusted ? t("hr_rules_untrust_btn") : t("hr_rules_trust_btn")) + "</button>")
    : "";
  card.innerHTML = "<div class='flex items-center justify-between gap-2'><span class='font-mono uppercase tracking-wider text-[#738196]'>" + escapeHtml(t("hr_rules_h")) + "</span>" + badge + "</div>" + info + trustBtn;
  body.appendChild(card);
  const tb = card.querySelector("#hr-trust-rules-btn");
  if (tb) {
    tb.addEventListener("click", async function () {
      const r = await areaFetch("/api/harness/rules/trust", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ area: harnessStatus.area || "", trusted: !Boolean(rules.trusted) }),
      });
      if (r.ok) {
        await loadHarnessStatus();
        if (typeof syncInspectorSidebar === "function") { syncInspectorSidebar(); }
      }
    });
  }
}

function renderHarnessHooks(hooks) {
  const list = document.getElementById("hr-hooks-list");
  if (!list) { return; }
  if (!hooks || !hooks.length) {
    list.innerHTML = "<div class='text-xs text-[#738196]'>" + escapeHtml(t("hr_hk_empty")) + "</div>";
    return;
  }
  list.innerHTML = hooks.map(function (h) {
    const meta = [h.event, h.action, h.tool_pattern, h.path_pattern, h.preset_id].filter(Boolean).join(" · ");
    const delBtn = !h.builtin
      ? ("<button type='button' data-hk-del='" + escapeHtml(h.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("delete_btn")) + "</button>")
      : ("<span class='ch-badge'>" + escapeHtml(t("hr_hk_builtin")) + "</span>");
    return "<div class='flex items-center justify-between gap-2 flex-wrap rounded-lg border border-white/10 px-3 py-2 text-xs'>"
      + "<label class='flex items-center gap-2.5 min-w-0 cursor-pointer'><input type='checkbox' data-hk-tog='" + escapeHtml(h.id) + "'" + (h.enabled ? " checked" : "") + "/>"
      + "<span class='min-w-0'><strong class='block text-[#EEF2F8]'>" + escapeHtml(h.label) + "</strong><span class='block font-mono text-2xs text-[#738196]'>" + escapeHtml(meta) + "</span></span></label>"
      + "<div class='flex items-center gap-1.5'>" + delBtn + "</div></div>";
  }).join("");
  list.querySelectorAll("[data-hk-tog]").forEach(function (inp) {
    inp.addEventListener("change", async function () {
      const r = await areaFetch("/api/harness/hooks/" + encodeURIComponent(inp.getAttribute("data-hk-tog") || ""), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: Boolean(inp.checked) }),
      });
      const d = await safeJson(r);
      if (r.ok && d && d.hooks) { renderHarnessHooks(d.hooks); if (typeof setProgStatus === "function") { setProgStatus(t("hr_hk_saved")); } }
    });
  });
  list.querySelectorAll("[data-hk-del]").forEach(function (btn) {
    btn.addEventListener("click", async function () {
      const r = await areaFetch("/api/harness/hooks/" + encodeURIComponent(btn.getAttribute("data-hk-del") || ""), { method: "DELETE" });
      const d = await safeJson(r);
      if (r.ok && d && d.hooks) { renderHarnessHooks(d.hooks); if (typeof setProgStatus === "function") { setProgStatus(t("hr_hk_saved")); } }
    });
  });
}

function bindGlobalShortcutsGuard() {
  window.addEventListener("keydown", function (e) {
    if (typeof workspaceConfig === "undefined" || !workspaceConfig || workspaceConfig.shortcuts_enabled !== false) { return; }
    if (e.altKey || (e.target && e.target.closest && e.target.closest(".xterm"))) { return; }
    const k = String(e.key || "").toLowerCase();
    if (k === "escape" || k === "enter" || k === "tab" || k.startsWith("arrow")) { return; }
    if ((e.metaKey || e.ctrlKey) && (k === "c" || k === "v" || k === "x" || k === "a" || k === "z" || k === "y")) { return; }
    if (((e.metaKey || e.ctrlKey) && (k === "k" || k === "p" || k === "j" || k === "i" || k === "b" || k === "s" || k === "/"))
      || (e.ctrlKey && !e.metaKey && (k === "`" || e.code === "Backquote"))) {
      e.stopImmediatePropagation();
    }
  }, true);
}

function bindHarnessControlsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  bindGlobalShortcutsGuard();
  const hkForm = document.getElementById("hr-hook-form");
  if (hkForm) {
    hkForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const val = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
      if (!val("hr-hk-label")) { return; }
      const r = await areaFetch("/api/harness/hooks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          label: val("hr-hk-label"),
          event: val("hr-hk-event") || "pre_tool",
          action: val("hr-hk-action") || "warn",
          tool_pattern: val("hr-hk-tool") || "*",
          path_pattern: val("hr-hk-path"),
          preset_id: val("hr-hk-preset"),
          enabled: true,
        }),
      });
      const d = await safeJson(r);
      if (r.ok && d && d.hooks) {
        document.getElementById("hr-hk-label").value = "";
        document.getElementById("hr-hk-path").value = "";
        document.getElementById("hr-hk-preset").value = "";
        renderHarnessHooks(d.hooks);
        if (typeof setProgStatus === "function") { setProgStatus(t("hr_hk_added")); }
      }
    });
  }
  const kbd = document.getElementById("cfg-shortcuts-toggle"), bgSt = document.getElementById("desk-bg-status");
  if (kbd) {
    kbd.addEventListener("change", async function () {
      if (await saveHarnessAppearancePatch({ shortcuts_enabled: Boolean(kbd.checked) })) {
        if (bgSt) { bgSt.textContent = t("desk_saved_ok"); }
        showToast(kbd.checked ? t("hr_kbd_saved_on") : t("hr_kbd_saved_off"));
      }
    });
  }
  const uSave = document.getElementById("cfg-util-save-btn"), uSt = document.getElementById("hr-util-status");
  if (uSave) {
    uSave.addEventListener("click", async function () {
      const up = ((document.getElementById("cfg-util-provider") || {}).value || "").trim();
      const um = ((document.getElementById("cfg-util-model") || {}).value || "").trim();
      if (await saveHarnessAppearancePatch({ utility_provider: up, utility_model: um })) {
        if (uSt) { uSt.textContent = t("desk_saved_ok"); }
        showToast(t("hr_util_saved"));
      }
    });
  }
  const setBtn = document.getElementById("open-settings-btn");
  if (setBtn) { setBtn.addEventListener("click", syncHarnessSettingsUI); }
  syncHarnessSettingsUI();
  loadHarnessStatus();
}
"""
