"""Client controller for Opt-In Social, Carousel Designer & 9:16 Reels Video Studio."""

SOCIAL_SCRIPT: str = r"""
let socialOverview = null, socialCalFilter = "all", socialSelectedMediaPost = "", socialPendingReelPost = "";
const SOC_PLAT_I18N = { linkedin: "soc_p_li", x_thread: "soc_p_x", instagram_reel: "soc_p_reel", youtube_short: "soc_p_reel", newsletter: "soc_p_news" };
const SOC_STATUS_I18N = { idea: "soc_st_idea", draft: "soc_st_draft", media_ready: "soc_st_draft", scheduled: "soc_st_sched", posted: "soc_st_pub" };

function setSocialStatus(msg) { const el = document.getElementById("soc-status"); if (el && msg) { el.textContent = msg; } }
function socScoreCls(s) { const n = Number(s || 0); return n >= 75 ? "soc-score-hi" : (n >= 50 ? "soc-score-mid" : "soc-score-lo"); }
function socPlatLabel(p) { return SOC_PLAT_I18N[p] ? t(SOC_PLAT_I18N[p]) : String(p || ""); }
function hideSocReelApproval() { socialPendingReelPost = ""; const b = document.getElementById("soc-reel-approval"); if (b) { b.hidden = true; } }

function setSocialTab(tab) {
  const safe = ["atomize", "calendar", "media", "reels", "voice"].includes(tab) ? tab : "atomize";
  const modal = document.getElementById("social-modal");
  if (modal) { modal.classList.toggle("is-reels-mode", safe === "reels"); }
  if (safe !== "reels" && typeof stopReelPlayback === "function") { stopReelPlayback(); }
  document.querySelectorAll("[data-soc-tab]").forEach(function (btn) {
    const on = btn.getAttribute("data-soc-tab") === safe;
    btn.setAttribute("aria-selected", String(on)); btn.tabIndex = on ? 0 : -1; btn.toggleAttribute("focusgroupstart", on);
  });
  ["atomize", "calendar", "media", "reels", "voice"].forEach(function (n) { const p = document.getElementById("soc-panel-" + n); if (p) { p.hidden = n !== safe; } });
  if ((safe === "media" || safe === "reels") && socialOverview && typeof syncReelsAndCarousel === "function") { syncReelsAndCarousel(socialOverview); }
}

function populateSocialDocs() {
  const sel = document.getElementById("soc-doc-sel");
  if (!sel) { return; }
  const cur = sel.value, list = typeof guidesCatalog !== "undefined" && Array.isArray(guidesCatalog) ? guidesCatalog : [];
  sel.innerHTML = "<option value=''>" + escapeHtml(t("soc_doc_none")) + "</option>" + list.slice(0, 60).map(function (g) {
    const v = g.doc_id || g.title || ""; return "<option value='" + escapeHtml(v) + "'>" + escapeHtml(g.title || v) + "</option>";
  }).join("");
  if (cur) { sel.value = cur; }
}

function renderSocialMediaPreview(posts) {
  const sel = document.getElementById("soc-media-post");
  if (!sel) { return; }
  if (!posts.length) { sel.innerHTML = "<option value=''>" + escapeHtml(t("soc_empty")) + "</option>"; return; }
  if (!socialSelectedMediaPost || !posts.some(function (p) { return p.id === socialSelectedMediaPost; })) { socialSelectedMediaPost = posts[0].id; }
  sel.innerHTML = posts.map(function (p) {
    return "<option value='" + escapeHtml(p.id) + "'" + (p.id === socialSelectedMediaPost ? " selected" : "") + ">" + escapeHtml("[" + socPlatLabel(p.platform) + "] " + p.title) + "</option>";
  }).join("");
}

function renderSocialStudio(ov) {
  if (!ov) { return; }
  socialOverview = ov;
  const posts = Array.isArray(ov.posts) ? ov.posts : [], jobs = Array.isArray(ov.media_jobs) ? ov.media_jobs : [], bv = ov.brand_voice || {};
  const cntEl = document.getElementById("soc-drafts-cnt");
  if (cntEl) { cntEl.textContent = String(posts.length); cntEl.hidden = posts.length <= 0; }
  const ff = document.getElementById("soc-ffmpeg-pill");
  if (ff) { ff.textContent = ov.ffmpeg_available ? t("soc_ff_ready") : t("soc_ff_off"); ff.className = "ch-badge " + (ov.ffmpeg_available ? "ch-badge-ok" : ""); }
  const bvMap = {
    "soc-bv-name": bv.brand_name || "", "soc-bv-aud": bv.audience || "", "soc-bv-tone": bv.tone || "",
    "soc-bv-pillars": (bv.content_pillars || []).join(", "), "soc-bv-cliches": (bv.banned_cliches || []).join(", "), "soc-bv-cta": bv.default_cta || "",
  };
  Object.keys(bvMap).forEach(function (id) { const el = document.getElementById(id); if (el && document.activeElement !== el) { el.value = bvMap[id]; } });

  const dList = document.getElementById("soc-drafts-list");
  if (dList) {
    dList.innerHTML = posts.length ? posts.map(function (p) {
      const notes = (p.lint_notes || []).map(function (n) { return "<span class='ch-badge'>" + escapeHtml(n) + "</span>"; }).join("");
      const stLbl = t(SOC_STATUS_I18N[p.status] || "soc_st_draft");
      return "<article class='mem-card'><div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap'>"
        + "<span class='ch-badge'>" + escapeHtml(socPlatLabel(p.platform)) + "</span><span class='mem-card-title'>" + escapeHtml(p.title) + "</span>"
        + "<span class='ch-badge " + socScoreCls(p.hook_score) + "'>" + escapeHtml(t("soc_hook_lbl", { n: p.hook_score })) + "</span>"
        + "<span class='ch-badge'>" + escapeHtml(stLbl) + "</span></div><div class='flex items-center gap-1.5 flex-wrap'>"
        + "<button type='button' data-soc-copy='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("copy_btn")) + "</button>"
        + "<button type='button' data-soc-media-go='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm'>Carousel</button>"
        + "<button type='button' data-soc-reel-go='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm wb-btn-primary'>Reels Editor</button>"
        + "<button type='button' data-soc-del='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("delete_btn")) + "</button></div></div>"
        + "<pre class='mem-daily-pre' style='max-height:11rem'>" + escapeHtml(p.content) + "</pre>"
        + (notes ? ("<div class='flex items-center gap-1.5 flex-wrap'>" + notes + "</div>") : "") + "</article>";
    }).join("") : ("<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("soc_empty")) + "</p></div>");
  }

  const calList = document.getElementById("soc-cal-list");
  if (calList) {
    const filtered = socialCalFilter === "all" ? posts : posts.filter(function (p) { return p.status === socialCalFilter; });
    calList.innerHTML = filtered.length ? filtered.map(function (p) {
      const opts = ["idea", "draft", "scheduled", "posted"].map(function (st) {
        return "<option value='" + st + "'" + (p.status === st ? " selected" : "") + ">" + escapeHtml(t(SOC_STATUS_I18N[st])) + "</option>";
      }).join("");
      return "<article class='mem-card'><div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap'>"
        + "<span class='ch-badge'>" + escapeHtml(socPlatLabel(p.platform)) + "</span><span class='mem-card-title'>" + escapeHtml(p.title) + "</span>"
        + "<span class='ch-badge " + socScoreCls(p.hook_score) + "'>" + escapeHtml(String(p.hook_score)) + "/100</span></div>"
        + "<div class='flex items-center gap-1.5 flex-wrap'>"
        + "<input type='date' value='" + escapeHtml(p.scheduled_date || "") + "' data-soc-date='" + escapeHtml(p.id) + "' aria-label='Scheduled date' class='fg-inp font-mono' style='width:auto;padding:0.2rem 0.45rem;font-size:0.74rem'/>"
        + "<select data-soc-st='" + escapeHtml(p.id) + "' aria-label='Post status' class='fg-inp' style='width:auto;padding:0.2rem 1.8rem 0.2rem 0.45rem;font-size:0.74rem'>" + opts + "</select>"
        + "<button type='button' data-soc-work='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("soc_push_work")) + "</button></div></div></article>";
    }).join("") : ("<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("soc_cal_empty")) + "</p></div>");
  }

  renderSocialMediaPreview(posts);
  if (typeof syncReelsAndCarousel === "function") { syncReelsAndCarousel(ov); }
  const jList = document.getElementById("soc-jobs-list");
  if (jList) {
    jList.innerHTML = jobs.length ? jobs.slice(0, 12).map(function (j) {
      const fn = String(j.output_path || "").split("/").pop() || "";
      const playBtn = j.kind === "reel_mp4" && fn ? ("<button type='button' data-soc-play-exp='" + escapeHtml(fn) + "' class='wb-btn wb-btn-sm'>▶ Play</button>") : "";
      return "<div class='mem-card' style='padding:0.55rem 0.8rem'><div class='mem-card-top'><div class='flex items-center gap-2 flex-wrap'>"
        + "<span class='ch-badge ch-badge-ok'>" + escapeHtml(j.kind) + "</span><code class='text-xs font-mono text-[#4BB8E8]'>" + escapeHtml(j.output_path) + "</code></div>"
        + "<div class='flex items-center gap-2'><span class='text-2xs text-[#738196]'>" + escapeHtml(j.detail || "") + "</span>" + playBtn + "</div></div></div>";
    }).join("") : ("<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("soc_jobs_empty")) + "</p></div>");
  }
  bindSocialDynamicButtons();
}

function bindSocialDynamicButtons() {
  document.querySelectorAll("[data-soc-copy]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const post = (socialOverview && socialOverview.posts || []).find(function (p) { return p.id === b.getAttribute("data-soc-copy"); });
      if (post && typeof copyTextSafe === "function" && await copyTextSafe(post.content || "")) { setSocialStatus(t("copied_btn")); }
    });
  });
  document.querySelectorAll("[data-soc-media-go]").forEach(function (b) {
    b.addEventListener("click", function () {
      socialSelectedMediaPost = b.getAttribute("data-soc-media-go") || "";
      if (typeof carDirty !== "undefined") { carDirty = false; }
      if (socialOverview) { renderSocialMediaPreview(socialOverview.posts || []); }
      setSocialTab("media");
    });
  });
  document.querySelectorAll("[data-soc-reel-go]").forEach(function (b) {
    b.addEventListener("click", function () {
      const pid = b.getAttribute("data-soc-reel-go") || "";
      if (typeof reelPostId !== "undefined") { reelPostId = pid; }
      const p = ((socialOverview && socialOverview.posts) || []).find(function (x) { return x.id === pid; });
      if (typeof scenesFromPost === "function") { reelScenes = scenesFromPost(p); reelActiveIdx = 0; reelPlayhead = 0; }
      setSocialTab("reels");
    });
  });
  document.querySelectorAll("[data-soc-play-exp]").forEach(function (b) {
    b.addEventListener("click", function () {
      const fn = b.getAttribute("data-soc-play-exp") || "";
      setSocialTab("reels");
      if (typeof showRenderedReelPreview === "function") { showRenderedReelPreview("/api/social/exports/" + encodeURIComponent(fn), "exports/social/" + fn); }
    });
  });
  document.querySelectorAll("[data-soc-del]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await fetch("/api/social/posts/" + encodeURIComponent(b.getAttribute("data-soc-del") || ""), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d && d.overview) { renderSocialStudio(d.overview); setSocialStatus(t("soc_deleted")); }
    });
  });
  const patchPost = async function (id, body) {
    const r = await fetch("/api/social/posts/" + encodeURIComponent(id), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
    if (r.ok && d && d.overview) { renderSocialStudio(d.overview); setSocialStatus(t("soc_saved")); }
  };
  document.querySelectorAll("[data-soc-st]").forEach(function (s) { s.addEventListener("change", function () { patchPost(s.getAttribute("data-soc-st") || "", { status: s.value }); }); });
  document.querySelectorAll("[data-soc-date]").forEach(function (inp) {
    inp.addEventListener("change", function () { patchPost(inp.getAttribute("data-soc-date") || "", inp.value ? { scheduled_date: inp.value, status: "scheduled" } : { scheduled_date: "" }); });
  });
  document.querySelectorAll("[data-soc-work]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await fetch("/api/social/posts/" + encodeURIComponent(b.getAttribute("data-soc-work") || "") + "/push-work", { method: "POST" });
      if (r.ok) { setSocialStatus(t("soc_work_ok")); if (typeof loadWorkBoardSummary === "function") { loadWorkBoardSummary(false); } }
    });
  });
}

async function loadSocialOverview() { try { const r = await fetch("/api/social"), d = await safeJson(r); if (r.ok && d) { renderSocialStudio(d); } } catch (_e) {} }

async function triggerSocialReelRender(postId, approved) {
  const pid = postId || (typeof reelPostId !== "undefined" ? reelPostId : "");
  const hasScenes = typeof reelScenes !== "undefined" && Array.isArray(reelScenes) && reelScenes.length > 0;
  if (!pid && !hasScenes) {
    setSocialStatus("Import a video, photo, or add a title card before exporting.");
    if (typeof showToast === "function") { showToast("Add at least one clip to the timeline first.", 2800); }
    return;
  }
  hideSocReelApproval(); setSocialStatus(t("soc_rendering"));
  const body = typeof buildReelRenderPayload === "function" ? buildReelRenderPayload(approved) : { seconds_per_slide: 4, approved: Boolean(approved) };
  const endpoint = pid ? ("/api/social/posts/" + encodeURIComponent(pid) + "/render-reel") : "/api/social/reels/render";
  const r = await fetch(endpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await safeJson(r);
  if (d && d.needs_approval) {
    socialPendingReelPost = pid || "__standalone__";
    const box = document.getElementById("soc-reel-approval"), cp = document.getElementById("soc-reel-appr-copy");
    if (cp) { cp.textContent = (d.gate && d.gate.reason) || t("soc_reel_t2"); }
    if (box) { box.hidden = false; }
    setSocialStatus(t("soc_reel_t2"));
    return;
  }
  if (!r.ok) {
    const err = (d && d.detail) || "Export failed.";
    setSocialStatus(err);
    if (typeof showToast === "function") { showToast(err, 3800); }
    return;
  }
  if (d && d.overview) { renderSocialStudio(d.overview); }
  if (d && d.url && typeof showRenderedReelPreview === "function") { showRenderedReelPreview(d.url, d.path || ""); }
  setSocialStatus(t("soc_exp_ok") + " " + ((d && d.path) || ""));
  if (typeof showToast === "function") { showToast("MP4 exported successfully.", 2600); }
}

async function openSocialStudio(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("social_studio")) { if (typeof openModulesHub === "function") { openModulesHub(); } return; }
  const modal = document.getElementById("social-modal");
  if (!modal) { return; }
  hideSocReelApproval(); populateSocialDocs(); setSocialTab(tab || "atomize");
  await loadSocialOverview();
  if (!modal.open) { modal.showModal(); }
}

function bindSocialStudioUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-social", mod: "social_studio", label: t("soc_title"), sub: "Carousel Designer, 9:16 Reels Video Editor & Atomizer", kbd: "", run: function () { openSocialStudio("atomize"); } }; });
  const modal = document.getElementById("social-modal"), railBtn = document.getElementById("rail-social-btn");
  if (railBtn) { railBtn.addEventListener("click", function () { openSocialStudio("atomize"); }); }
  ["close-social-modal", "soc-done-btn"].forEach(function (id) { const b = document.getElementById(id); if (b && modal) { b.addEventListener("click", function () { if (typeof stopReelPlayback === "function") { stopReelPlayback(); } modal.close(); }); } });
  const tabs = Array.from(document.querySelectorAll("[data-soc-tab]"));
  tabs.forEach(function (btn, idx) {
    btn.addEventListener("click", function () { setSocialTab(btn.getAttribute("data-soc-tab") || "atomize"); });
    btn.addEventListener("keydown", function (ev) {
      if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") { return; }
      const nxt = tabs[(idx + (ev.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length];
      if (nxt) { nxt.focus(); setSocialTab(nxt.getAttribute("data-soc-tab") || "atomize"); }
    });
  });
  document.querySelectorAll("[data-soc-plat]").forEach(function (b) {
    b.addEventListener("click", function () { const on = b.getAttribute("aria-pressed") === "true"; b.setAttribute("aria-pressed", String(!on)); b.classList.toggle("is-on", !on); });
  });
  document.querySelectorAll("[data-soc-filter]").forEach(function (b) {
    b.addEventListener("click", function () {
      socialCalFilter = b.getAttribute("data-soc-filter") || "all";
      document.querySelectorAll("[data-soc-filter]").forEach(function (x) { x.classList.toggle("is-on", x === b); });
      if (socialOverview) { renderSocialStudio(socialOverview); }
    });
  });
  const ref = document.getElementById("soc-refresh-btn"); if (ref) { ref.addEventListener("click", loadSocialOverview); }
  const atForm = document.getElementById("soc-atomize-form");
  if (atForm) {
    atForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const src = ((document.getElementById("soc-src-ta") || {}).value || "").trim(), docId = ((document.getElementById("soc-doc-sel") || {}).value || "").trim(), goal = ((document.getElementById("soc-goal-inp") || {}).value || "").trim();
      const plats = Array.from(document.querySelectorAll("[data-soc-plat][aria-pressed='true']")).map(function (b) { return b.getAttribute("data-soc-plat"); }).filter(Boolean);
      if (!src && !docId) { setSocialStatus(t("soc_need_src")); return; }
      setSocialStatus(t("soc_atomizing"));
      const r = await fetch("/api/social/atomize", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ source_text: src, source_doc_id: docId, title: goal.slice(0, 140), platforms: plats.length ? plats : ["linkedin"] }) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { renderSocialStudio(d.overview); setSocialStatus(t("soc_atom_ok", { n: (d.created || []).length })); }
      else { setSocialStatus((d && d.detail) || "Atomize failed."); }
    });
  }
  const npForm = document.getElementById("soc-new-post-form");
  if (npForm) {
    npForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const plat = (document.getElementById("soc-np-plat") || {}).value || "linkedin", title = ((document.getElementById("soc-np-title") || {}).value || "").trim(), date = ((document.getElementById("soc-np-date") || {}).value || "").trim(), content = ((document.getElementById("soc-np-content") || {}).value || "").trim();
      if (!title || !content) { return; }
      const r = await fetch("/api/social/posts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ platform: plat, title: title, content: content, scheduled_date: date, status: date ? "scheduled" : "draft" }) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { document.getElementById("soc-np-title").value = ""; document.getElementById("soc-np-content").value = ""; renderSocialStudio(d.overview); setSocialStatus(t("soc_saved")); }
    });
  }
  const mSel = document.getElementById("soc-media-post");
  if (mSel) {
    mSel.addEventListener("change", function () {
      socialSelectedMediaPost = mSel.value;
      if (typeof carDirty !== "undefined") { carDirty = false; }
      if (socialOverview && typeof syncReelsAndCarousel === "function") { syncReelsAndCarousel(socialOverview); }
    });
  }
  const postExport = async function (suffix, body, pidOverride) {
    const pid = pidOverride || socialSelectedMediaPost;
    if (!pid) { return; }
    const r = await fetch("/api/social/posts/" + encodeURIComponent(pid) + suffix, { method: "POST", headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : "{}" }), d = await safeJson(r);
    if (r.ok && d && d.overview) { renderSocialStudio(d.overview); setSocialStatus(t("soc_exp_ok") + " " + (d.path || "")); }
    else { setSocialStatus((d && d.detail) || "Export failed."); }
  };
  const onClk = function (id, fn) { const b = document.getElementById(id); if (b) { b.addEventListener("click", fn); } };
  onClk("soc-exp-pdf-btn", function () { postExport("/export-carousel", null); });
  onClk("soc-exp-png-btn", function () { postExport("/export-graphic", { format_preset: (document.getElementById("soc-gfx-preset") || {}).value || "quote_4x5", dark_style: Boolean((document.getElementById("soc-gfx-dark") || {}).checked), slide_index: typeof carActiveIdx !== "undefined" ? carActiveIdx : 0 }); });
  onClk("soc-exp-srt-btn", function () { postExport("/export-srt", null, (typeof reelPostId !== "undefined" && reelPostId) || socialSelectedMediaPost); });
  onClk("soc-exp-reel-btn", function () { triggerSocialReelRender(typeof reelPostId !== "undefined" ? reelPostId : socialSelectedMediaPost, false); });
  onClk("soc-exp-zip-btn", function () { if (socialSelectedMediaPost) { window.location.href = "/api/social/posts/" + encodeURIComponent(socialSelectedMediaPost) + "/export-pack"; } });
  onClk("soc-reel-appr-cancel", hideSocReelApproval);
  onClk("soc-reel-appr-ok", function () { if (socialPendingReelPost) { triggerSocialReelRender(socialPendingReelPost === "__standalone__" ? "" : socialPendingReelPost, true); } });
  const bvForm = document.getElementById("soc-voice-form");
  if (bvForm) {
    bvForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const csv = function (id) { return (((document.getElementById(id) || {}).value) || "").split(",").map(function (s) { return s.trim(); }).filter(Boolean); };
      const body = {
        brand_name: ((document.getElementById("soc-bv-name") || {}).value || "").trim(), audience: ((document.getElementById("soc-bv-aud") || {}).value || "").trim(),
        tone: ((document.getElementById("soc-bv-tone") || {}).value || "").trim(), content_pillars: csv("soc-bv-pillars"), banned_cliches: csv("soc-bv-cliches"),
        default_cta: ((document.getElementById("soc-bv-cta") || {}).value || "").trim(),
      };
      const r = await fetch("/api/social/brand-voice", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d) { renderSocialStudio(d); setSocialStatus(t("soc_bv_saved")); }
    });
  }
}
"""
