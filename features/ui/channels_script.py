"""Client controller for Opt-In Messaging Channels Bridge (Shortcuts/Webhook, Telegram & Inbox)."""

CHANNELS_SCRIPT: str = r"""
let channelsOverview = null;
let channelsLastToken = "";
let chPendingReply = null;

function setChannelsStatus(msg) {
  const el = document.getElementById("ch-status");
  if (el && msg) { el.textContent = msg; }
}

function setChannelsTab(tab) {
  const safe = ["inbox", "webhook", "telegram"].includes(tab) ? tab : "inbox";
  document.querySelectorAll("[data-ch-tab]").forEach(function (btn) {
    const on = btn.getAttribute("data-ch-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    btn.toggleAttribute("focusgroupstart", on);
  });
  ["inbox", "webhook", "telegram"].forEach(function (name) {
    const p = document.getElementById("ch-panel-" + name);
    if (p) { p.hidden = name !== safe; }
  });
}

function chSnippetText(url, tok) {
  const showTok = tok || "<YOUR_BEARER_TOKEN>";
  return 'curl -X POST "' + url + '" \\\n'
    + '  -H "Authorization: Bearer ' + showTok + '" \\\n'
    + '  -H "Content-Type: application/json" \\\n'
    + '  -d \'{"channel":"webhook","sender":"iPhone","text":"78.2kg, 500ml water"}\'';
}

function chTargetBadge(target) {
  if (target === "health") { return t("ch_tgt_health"); }
  if (target === "work_task") { return t("ch_tgt_task"); }
  return t("ch_tgt_note");
}

function hideChApproval() {
  chPendingReply = null;
  const box = document.getElementById("ch-tg-approval");
  if (box) { box.hidden = true; }
}

function syncDownstreamAfterApply() {
  if (typeof loadHealthOverview === "function") { loadHealthOverview(); }
  if (typeof loadWorkBoardSummary === "function") { loadWorkBoardSummary(false); }
  if (typeof renderWorkspaceFilesTree === "function") { renderWorkspaceFilesTree(); }
  if (typeof loadGuidesCatalog === "function") { loadGuidesCatalog(); }
}

function renderChannelsHub(ov) {
  if (!ov) { return; }
  channelsOverview = ov;
  const cfg = ov.config || {};
  const pend = Number(ov.pending_count || 0);
  ["ch-pend-cnt", "ch-pend-pill"].forEach(function (id) {
    const el = document.getElementById(id);
    if (el) { el.textContent = id === "ch-pend-pill" ? (pend + " " + t("ch_st_pending")) : String(pend); el.hidden = pend <= 0; }
  });
  const autoChk = document.getElementById("ch-auto-chk"); if (autoChk) { autoChk.checked = Boolean(cfg.auto_apply_captures); }
  const whChk = document.getElementById("ch-wh-chk"); if (whChk) { whChk.checked = Boolean(cfg.webhook_enabled); }
  const subInp = document.getElementById("ch-sub-inp");
  if (subInp && document.activeElement !== subInp) { subInp.value = cfg.inbox_subfolder || "inbox"; }
  const urlEl = document.getElementById("ch-wh-url");
  const whUrl = ov.webhook_url || (window.location.origin + "/api/channels/webhook");
  if (urlEl) { urlEl.textContent = whUrl; }
  const hintEl = document.getElementById("ch-wh-hint"); if (hintEl) { hintEl.textContent = ov.webhook_token_hint || "—"; }
  const snipEl = document.getElementById("ch-wh-snippet"); if (snipEl) { snipEl.textContent = chSnippetText(whUrl, channelsLastToken); }

  const lockEl = document.getElementById("ch-tg-lock");
  if (lockEl) { lockEl.hidden = !ov.local_only; }
  const tgHint = document.getElementById("ch-tg-tok-hint");
  if (tgHint) {
    tgHint.textContent = ov.telegram_configured ? (t("ch_tg_set") + " (" + (ov.telegram_token_hint || "••••") + ")") : t("ch_tg_unset");
    tgHint.className = "ch-badge " + (ov.telegram_configured ? "ch-badge-ok" : "");
  }
  const idsInp = document.getElementById("ch-tg-ids");
  if (idsInp && document.activeElement !== idsInp) { idsInp.value = (cfg.telegram_allowed_chat_ids || []).join(", "); }
  const repChat = document.getElementById("ch-tg-rep-chat");
  if (repChat && !repChat.value && (cfg.telegram_allowed_chat_ids || []).length) { repChat.value = cfg.telegram_allowed_chat_ids[0]; }
  const pollBtn = document.getElementById("ch-tg-poll-btn");
  if (pollBtn) { pollBtn.disabled = Boolean(ov.local_only); }

  const list = document.getElementById("ch-inbox-list");
  if (!list) { return; }
  const items = Array.isArray(ov.items) ? ov.items : [];
  if (!items.length) {
    list.innerHTML = "<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("ch_inbox_empty")) + "</p></div>";
    return;
  }
  list.innerHTML = items.map(function (it) {
    const stCls = it.status === "applied" ? "ch-badge-ok" : (it.status === "pending" ? "ch-badge-pend" : "");
    const stLbl = it.status === "applied" ? t("ch_st_applied") : (it.status === "dismissed" ? t("ch_st_dismissed") : t("ch_st_pending"));
    const acts = (it.parsed_actions || []).map(function (a) {
      return "<span class='ch-badge'>" + escapeHtml(chTargetBadge(a.target)) + ": " + escapeHtml(a.summary) + "</span>";
    }).join("");
    const btns = it.status === "pending"
      ? ("<div class='flex items-center gap-2'><button type='button' data-ch-approve='" + escapeHtml(it.id) + "' class='px-2.5 py-1 rounded-lg bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition'>" + escapeHtml(t("ch_approve")) + "</button>"
        + "<button type='button' data-ch-dismiss='" + escapeHtml(it.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("ch_dismiss")) + "</button></div>")
      : ("<span class='text-xs text-[#738196]'>" + escapeHtml(it.result_note || "") + "</span>");
    return "<article class='mem-card" + (it.status === "pending" ? " is-unread" : "") + "'>"
      + "<div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap'><span class='mem-card-title'>" + escapeHtml(it.sender || it.channel) + "</span>"
      + "<span class='ch-badge'>" + escapeHtml(it.channel) + "</span><span class='ch-badge " + stCls + "'>" + escapeHtml(stLbl) + "</span></div>"
      + "<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml((it.created_at || "").slice(0, 16).replace("T", " ")) + "</span></div>"
      + "<p class='text-xs text-[#EEF2F8] leading-relaxed'>" + escapeHtml(it.raw_text) + "</p>"
      + "<div class='flex items-center gap-1.5 flex-wrap'>" + acts + "</div>"
      + "<div class='mem-card-foot'>" + btns + "</div></article>";
  }).join("");
  list.querySelectorAll("[data-ch-approve]").forEach(function (btn) {
    btn.addEventListener("click", async function () {
      const id = btn.getAttribute("data-ch-approve") || "";
      const r = await fetch("/api/channels/items/" + encodeURIComponent(id) + "/approve", { method: "POST" });
      const d = await safeJson(r);
      if (r.ok && d && d.overview) {
        renderChannelsHub(d.overview);
        setChannelsStatus((d.item && d.item.result_note) || t("ch_applied_ok"));
        syncDownstreamAfterApply();
      } else { setChannelsStatus((d && d.detail) || "Failed."); }
    });
  });
  list.querySelectorAll("[data-ch-dismiss]").forEach(function (btn) {
    btn.addEventListener("click", async function () {
      const id = btn.getAttribute("data-ch-dismiss") || "";
      const r = await fetch("/api/channels/items/" + encodeURIComponent(id) + "/dismiss", { method: "POST" });
      const d = await safeJson(r);
      if (r.ok && d && d.overview) { renderChannelsHub(d.overview); setChannelsStatus(t("ch_dismissed_ok")); }
    });
  });
}

async function loadChannelsOverview() {
  try {
    const r = await fetch("/api/channels"), d = await safeJson(r);
    if (r.ok && d) { renderChannelsHub(d); }
  } catch (_e) {}
}

async function patchChannelsConfig(patch, okMsg) {
  const r = await fetch("/api/channels/config", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(patch) });
  const d = await safeJson(r);
  if (r.ok && d) { renderChannelsHub(d); setChannelsStatus(okMsg || t("ch_cfg_saved")); }
  else { setChannelsStatus((d && d.detail) || "Could not save settings."); }
}

async function sendTelegramReply(chatId, text, approved) {
  hideChApproval();
  const r = await fetch("/api/channels/telegram/reply", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, text: text, approved: Boolean(approved) }),
  });
  const d = await safeJson(r);
  if (d && d.needs_approval) {
    chPendingReply = { chat_id: chatId, text: text };
    const box = document.getElementById("ch-tg-approval"), cp = document.getElementById("ch-tg-appr-copy");
    if (cp) { cp.textContent = t("ch_tg_appr_msg") + " (" + chatId + ")"; }
    if (box) { box.hidden = false; }
    setChannelsStatus(t("ch_tg_appr_msg"));
    return;
  }
  if (!r.ok) { setChannelsStatus((d && d.detail) || "Reply blocked."); return; }
  setChannelsStatus(t("ch_tg_rep_ok"));
  const ti = document.getElementById("ch-tg-rep-text"); if (ti) { ti.value = ""; }
}

async function openChannelsHub(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("channels_bridge")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("channels-modal");
  if (!modal) { return; }
  hideChApproval();
  setChannelsTab(tab || "inbox");
  await loadChannelsOverview();
  if (!modal.open) { modal.showModal(); }
}

function bindChannelsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-channels", mod: "channels_bridge", label: t("ch_title"), sub: "Cleric · Shortcuts, Webhook & Telegram", kbd: "", run: function () { openChannelsHub("inbox"); } }; });
  const modal = document.getElementById("channels-modal");
  const railBtn = document.getElementById("rail-channels-btn"); if (railBtn) { railBtn.addEventListener("click", function () { openChannelsHub("inbox"); }); }
  ["close-channels-modal", "ch-done-btn"].forEach(function (id) { const b = document.getElementById(id); if (b && modal) { b.addEventListener("click", function () { modal.close(); }); } });
  if (modal && !("closedBy" in HTMLDialogElement.prototype)) {
    let downOut = false;
    const isOut = function (ev) { const r = modal.getBoundingClientRect(); return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom; };
    modal.addEventListener("pointerdown", function (ev) { downOut = isOut(ev); });
    modal.addEventListener("pointerup", function (ev) { if (downOut && isOut(ev)) { modal.close(); } downOut = false; });
  }
  const tabButtons = Array.from(document.querySelectorAll("[data-ch-tab]"));
  tabButtons.forEach(function (btn, idx) {
    btn.addEventListener("click", function () { setChannelsTab(btn.getAttribute("data-ch-tab") || "inbox"); });
    btn.addEventListener("keydown", function (ev) {
      if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") { return; }
      const next = tabButtons[(idx + (ev.key === "ArrowRight" ? 1 : -1) + tabButtons.length) % tabButtons.length];
      if (next) { next.focus(); setChannelsTab(next.getAttribute("data-ch-tab") || "inbox"); }
    });
  });
  document.querySelectorAll("[data-ch-sample]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const inp = document.getElementById("ch-sim-text");
      if (inp) { inp.value = btn.getAttribute("data-ch-sample") || ""; inp.focus(); }
    });
  });
  const refBtn = document.getElementById("ch-refresh-btn"); if (refBtn) { refBtn.addEventListener("click", loadChannelsOverview); }
  const autoChk = document.getElementById("ch-auto-chk");
  if (autoChk) { autoChk.addEventListener("change", function () { patchChannelsConfig({ auto_apply_captures: autoChk.checked }); }); }
  const simForm = document.getElementById("ch-sim-form");
  if (simForm) {
    simForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const inp = document.getElementById("ch-sim-text");
      const txt = inp ? inp.value.trim() : "";
      if (!txt) { return; }
      const r = await fetch("/api/channels/capture", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: txt, channel: "simulator", sender: "Quick Capture" }) });
      const d = await safeJson(r);
      if (r.ok && d && d.overview) {
        if (inp) { inp.value = ""; }
        renderChannelsHub(d.overview);
        const applied = d.item && d.item.status === "applied";
        setChannelsStatus(applied ? ((d.item.result_note) || t("ch_applied_ok")) : t("ch_queued_ok"));
        if (applied) { syncDownstreamAfterApply(); }
      } else { setChannelsStatus((d && d.detail) || "Capture failed."); }
    });
  }
  const whForm = document.getElementById("ch-wh-cfg-form");
  if (whForm) {
    whForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const chk = document.getElementById("ch-wh-chk"), sub = document.getElementById("ch-sub-inp");
      patchChannelsConfig({ webhook_enabled: Boolean(chk && chk.checked), inbox_subfolder: (sub && sub.value.trim()) || "inbox" });
    });
  }
  const rotBtn = document.getElementById("ch-wh-rot-btn");
  if (rotBtn) {
    rotBtn.addEventListener("click", async function () {
      const r = await fetch("/api/channels/webhook-token/rotate", { method: "POST" }), d = await safeJson(r);
      if (r.ok && d && d.token) {
        channelsLastToken = d.token;
        const box = document.getElementById("ch-wh-new-tok"), val = document.getElementById("ch-wh-new-val");
        if (val) { val.textContent = d.token; }
        if (box) { box.hidden = false; }
        if (d.overview) { renderChannelsHub(d.overview); }
        setChannelsStatus(t("ch_wh_rot_ok"));
      }
    });
  }
  const copyBtn = document.getElementById("ch-wh-copy-btn");
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      const pre = document.getElementById("ch-wh-snippet");
      if (pre && navigator.clipboard) { navigator.clipboard.writeText(pre.textContent || "").then(function () { setChannelsStatus(t("copied_btn")); }).catch(function () {}); }
    });
  }
  const tokForm = document.getElementById("ch-tg-tok-form");
  if (tokForm) {
    tokForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const inp = document.getElementById("ch-tg-tok-inp"), val = inp ? inp.value.trim() : "";
      if (!val) { return; }
      const r = await fetch("/api/channels/telegram/token", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ bot_token: val }) });
      const d = await safeJson(r);
      if (r.ok && d) { if (inp) { inp.value = ""; } renderChannelsHub(d); setChannelsStatus(t("ch_tg_tok_ok")); }
      else { setChannelsStatus((d && d.detail) || "Invalid token."); }
    });
  }
  const tgCfgForm = document.getElementById("ch-tg-cfg-form");
  if (tgCfgForm) {
    tgCfgForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const raw = (document.getElementById("ch-tg-ids") || {}).value || "";
      const ids = raw.split(/[\s,;]+/).map(function (s) { return s.trim(); }).filter(Boolean);
      patchChannelsConfig({ telegram_allowed_chat_ids: ids }, t("ch_tg_ids_ok"));
    });
  }
  const pollBtn = document.getElementById("ch-tg-poll-btn");
  if (pollBtn) {
    pollBtn.addEventListener("click", async function () {
      setChannelsStatus(t("ch_tg_polling"));
      const r = await fetch("/api/channels/telegram/poll", { method: "POST" }), d = await safeJson(r);
      if (r.ok && d && d.overview) { renderChannelsHub(d.overview); setChannelsStatus(t("ch_tg_polled", { n: d.received || 0 })); }
      else { setChannelsStatus((d && d.detail) || "Poll blocked."); }
    });
  }
  const repForm = document.getElementById("ch-tg-reply-form");
  if (repForm) {
    repForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const cid = ((document.getElementById("ch-tg-rep-chat") || {}).value || "").trim();
      const txt = ((document.getElementById("ch-tg-rep-text") || {}).value || "").trim();
      if (cid && txt) { sendTelegramReply(cid, txt, false); }
    });
  }
  const apCan = document.getElementById("ch-tg-appr-cancel"); if (apCan) { apCan.addEventListener("click", hideChApproval); }
  const apOk = document.getElementById("ch-tg-appr-ok");
  if (apOk) { apOk.addEventListener("click", function () { const p = chPendingReply; if (p) { sendTelegramReply(p.chat_id, p.text, true); } }); }
}
"""
