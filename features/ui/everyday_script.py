"""Client controller for Everyday Power Pack (Tray/Login, Offline Whisper Mic, Calendar Feeds & Companion)."""

EVERYDAY_SCRIPT: str = r"""
let localSttRecorder = null;
let localSttChunks = [];

async function syncCompanionUI() {
  const cfg = typeof workspaceConfig !== "undefined" && workspaceConfig ? workspaceConfig : {};
  const tog = document.getElementById("cfg-companion-toggle"), box = document.getElementById("cmp-pair-panel");
  if (tog) { tog.checked = Boolean(cfg.mobile_companion_enabled); }
  if (!box) { return; }
  if (!cfg.mobile_companion_enabled) { box.hidden = true; return; }
  try {
    const r = await fetch("/api/companion/status"), d = r.ok ? await safeJson(r) : null;
    if (!d || !d.enabled) { box.hidden = true; return; }
    const qr = document.getElementById("cmp-qr-box"), u = document.getElementById("cmp-lan-url"), tk = document.getElementById("cmp-lan-tok"), note = document.getElementById("cmp-tls-notice");
    if (qr) { qr.innerHTML = d.qr_svg || ""; qr.hidden = !d.qr_svg; }
    if (u) { u.textContent = d.companion_url || ""; }
    if (tk) { tk.textContent = d.pairing_token || ""; }
    if (note) { note.textContent = d.tls_notice || ""; note.hidden = !d.tls_notice; }
    box.hidden = false;
  } catch (_e) { box.hidden = true; }
}

function syncEverydaySettingsUI() {
  const cfg = typeof workspaceConfig !== "undefined" && workspaceConfig ? workspaceConfig : {};
  const tray = document.getElementById("cfg-tray-toggle"), login = document.getElementById("cfg-login-toggle");
  if (tray) {
    tray.checked = Boolean(cfg.minimize_to_tray);
    const row = tray.closest("label");
    if (row) { row.hidden = !/mac/i.test(navigator.platform || navigator.userAgent || ""); }
  }
  if (login) { login.checked = Boolean(cfg.launch_at_login); }
  if (typeof syncCompanionUI === "function") { syncCompanionUI(); }
}

async function loadLocalSttStatus() {
  try {
    const r = await areaFetch("/api/audio/status"), d = r.ok ? await safeJson(r) : null;
    if (!d) { return; }
    const info = d.stt_info || {};
    window.realmLocalSttAvailable = Boolean(d.whisper_available);
    window.realmLocalSttInfo = info;
    const b = document.getElementById("stt-engine-badge"), row = document.getElementById("stt-install-row"), cmd = document.getElementById("stt-install-cmd");
    if (b) {
      b.textContent = d.whisper_available ? (t("stt_ready") + " · " + (info.engine || "whisper")) : t("stt_optional");
      b.className = "ch-badge " + (d.whisper_available ? "ch-badge-ok" : "");
    }
    if (cmd && info.install_hint) { cmd.textContent = info.install_hint; }
    if (row) { row.hidden = Boolean(d.whisper_available) || !info.install_hint; }
    if (typeof applyLocalPolicy === "function") { applyLocalPolicy(); }
  } catch (_e) {}
}

async function toggleLocalWhisperDictation() {
  if (localSttRecorder && localSttRecorder.state === "recording") {
    localSttRecorder.stop();
    return;
  }
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
    areaStatus(t("st_dict_unavail"));
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    localSttChunks = [];
    const rec = new MediaRecorder(stream);
    localSttRecorder = rec;
    micBtn.setAttribute("aria-pressed", "true");
    micBtn.className = "w-9 h-9 rounded-full text-[#4BB8E8] bg-[#4BB8E8]/15 animate-pulse flex items-center justify-center shrink-0 transition";
    areaStatus(t("stt_listening"));
    rec.ondataavailable = function (ev) { if (ev.data && ev.data.size > 0) { localSttChunks.push(ev.data); } };
    rec.onstop = async function () {
      stream.getTracks().forEach(function (tr) { tr.stop(); });
      localSttRecorder = null;
      micBtn.setAttribute("aria-pressed", "false");
      micBtn.className = "w-9 h-9 rounded-full text-[#A0B0C8] hover:text-[#EEF2F8] hover:bg-[#EEF2F8]/10 flex items-center justify-center shrink-0 transition";
      const mime = rec.mimeType || "audio/webm";
      const ext = mime.includes("mp4") ? "mp4" : mime.includes("ogg") ? "ogg" : mime.includes("wav") ? "wav" : "webm";
      const blob = new Blob(localSttChunks, { type: mime });
      if (!blob.size) { return; }
      areaStatus(t("stt_transcribing"));
      const fd = new FormData();
      fd.append("file", blob, "dictation." + ext);
      fd.append("language", typeof activeLanguage === "string" ? activeLanguage : "en");
      const r = await areaFetch("/api/audio/transcribe", { method: "POST", body: fd });
      const d = await safeJson(r);
      if (r.ok && d && d.text) {
        queryEl.value = (queryEl.value ? queryEl.value + " " : "") + d.text.trim();
        if (typeof autoResizeQuery === "function") { autoResizeQuery(); }
        queryEl.focus();
        areaStatus("");
        if (typeof voiceLoopEnabled !== "undefined" && voiceLoopEnabled && queryEl.value.trim()) { askTutor(); }
      } else { areaStatus(t("stt_empty")); }
    };
    rec.start();
  } catch (_err) { areaStatus(t("st_dict_unavail")); }
}

function renderCalFeeds(feedsList) {
  const box = document.getElementById("wb-feeds-list");
  if (!box) { return; }
  const items = Array.isArray(feedsList) ? feedsList : ((typeof wbState !== "undefined" && wbState && Array.isArray(wbState.feeds)) ? wbState.feeds : []);
  if (!items.length) {
    box.innerHTML = "<span class='text-2xs text-[#738196]'>" + escapeHtml(t("cal_feeds_empty")) + "</span>";
    return;
  }
  box.innerHTML = items.map(function (f) {
    return "<div class='flex items-center justify-between gap-2 flex-wrap rounded-lg border border-white/10 px-2.5 py-1.5'>"
      + "<div class='min-w-0'><strong class='text-[#EEF2F8]'>" + escapeHtml(f.name) + "</strong> "
      + "<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(f.last_synced_at ? f.last_synced_at.slice(0, 16).replace("T", " ") : t("cal_feed_never")) + "</span></div>"
      + "<div class='flex items-center gap-1.5'><button type='button' data-feed-sync='" + escapeHtml(f.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("cal_feed_sync")) + "</button>"
      + "<button type='button' data-feed-del='" + escapeHtml(f.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("delete_btn")) + "</button></div></div>";
  }).join("");
  box.querySelectorAll("[data-feed-sync]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await areaFetch("/api/work-board/calendar/feeds/" + encodeURIComponent(b.getAttribute("data-feed-sync") || "") + "/sync", { method: "POST" });
      const d = await safeJson(r);
      if (r.ok && d) { if (typeof applyWorkBoardPayload === "function") { applyWorkBoardPayload(d); } renderCalFeeds(d.feeds); showToast(t("cal_feed_synced", { n: d.synced_count || 0 })); }
      else { showToast((d && d.detail) || "Sync blocked."); }
    });
  });
  box.querySelectorAll("[data-feed-del]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await areaFetch("/api/work-board/calendar/feeds/" + encodeURIComponent(b.getAttribute("data-feed-del") || ""), { method: "DELETE" });
      const d = await safeJson(r);
      if (r.ok && d) { if (typeof applyWorkBoardPayload === "function") { applyWorkBoardPayload(d); } renderCalFeeds(d.feeds); showToast(t("cal_feed_removed")); }
    });
  });
}

function bindEverydayUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const st = document.getElementById("desk-bg-status");
  const saveImmediate = async function (patch) {
    const r = await areaFetch("/api/workspace/appearance", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(patch) });
    if (r.ok) { const d = await safeJson(r); if (d && d.config) { workspaceConfig = d.config; } return true; }
    return false;
  };
  const bindToggle = function (id, key) {
    const el = document.getElementById(id);
    if (!el) { return; }
    el.addEventListener("change", async function () {
      const patch = {}; patch[key] = Boolean(el.checked);
      if (await saveImmediate(patch) && st) { st.textContent = t("desk_saved_ok"); }
    });
  };
  bindToggle("cfg-tray-toggle", "minimize_to_tray");
  bindToggle("cfg-login-toggle", "launch_at_login");
  const cmpTog = document.getElementById("cfg-companion-toggle"), cmpSt = document.getElementById("cmp-settings-status");
  if (cmpTog) {
    cmpTog.addEventListener("change", async function () {
      const ok = await saveImmediate({ mobile_companion_enabled: Boolean(cmpTog.checked) });
      if (ok && cmpSt) { cmpSt.textContent = t("desk_saved_ok"); }
      await syncCompanionUI();
    });
  }
  const cmpRot = document.getElementById("cmp-rotate-btn");
  if (cmpRot) {
    cmpRot.addEventListener("click", async function () {
      const r = await fetch("/api/companion/rotate", { method: "POST" });
      if (r.ok) { if (cmpSt) { cmpSt.textContent = t("cmp_rotated_ok"); } syncCompanionUI(); }
    });
  }
  const copyHint = document.getElementById("stt-copy-hint-btn");
  if (copyHint) {
    copyHint.addEventListener("click", async function () {
      const c = document.getElementById("stt-install-cmd");
      if (c && typeof copyTextSafe === "function" && await copyTextSafe(c.textContent || "")) { showToast(t("copied_btn")); }
    });
  }
  const feedDet = document.getElementById("wb-feeds-details");
  if (feedDet) { feedDet.addEventListener("toggle", function () { if (feedDet.open) { renderCalFeeds(); } }); }
  const feedForm = document.getElementById("wb-feed-form");
  if (feedForm) {
    feedForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const name = ((document.getElementById("wb-feed-name") || {}).value || "").trim(), url = ((document.getElementById("wb-feed-url") || {}).value || "").trim();
      if (!name || !url) { return; }
      const r = await areaFetch("/api/work-board/calendar/feeds", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: name, url: url }) });
      const d = await safeJson(r);
      if (r.ok && d) {
        document.getElementById("wb-feed-name").value = ""; document.getElementById("wb-feed-url").value = "";
        if (typeof applyWorkBoardPayload === "function") { applyWorkBoardPayload(d); }
        renderCalFeeds(d.feeds);
        showToast(t("cal_feed_added"));
      } else { showToast((d && d.detail) || "Invalid feed URL."); }
    });
  }
  const setBtn = document.getElementById("open-settings-btn");
  if (setBtn) { setBtn.addEventListener("click", function () { syncEverydaySettingsUI(); loadLocalSttStatus(); }); }
  syncEverydaySettingsUI();
  loadLocalSttStatus();
}
"""
