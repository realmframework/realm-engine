"""Client controller for Full-Bleed Pro NLE Reels Video Editor (Drag-Drop MP4, Trim, Split, Filters, Audio)."""

SOCIAL_REELS_SCRIPT: str = r"""
let reelPostId = "", reelScenes = [], reelActiveIdx = 0, reelAssets = [], reelAudioFile = "", reelAudioVol = 1.0;
let reelAspect = "9:16", reelCapStyle = "glass_pill", reelCapPos = "bottom", reelBurnCaps = true, reelMuteClips = false;
let reelInspTab = "clip", reelPlaying = false, reelPlayhead = 0, reelRafId = 0, reelLastTick = 0, reelLoadedVidSrc = "";

function makeReelScene(over) {
  return Object.assign({ caption: "", spoken_line: "", media_file: "", duration: 4.0, trim_start: 0, speed: 1, fit_mode: "cover", color_filter: "none", theme: "obsidian" }, over || {});
}
function fmtReelTime(sec) {
  const s = Math.max(0, Number(sec || 0)), m = Math.floor(s / 60), rem = (s % 60).toFixed(1).padStart(4, "0");
  return String(m).padStart(2, "0") + ":" + rem;
}
function reelTotalDuration() { return reelScenes.reduce(function (a, s) { return a + Math.max(0.5, Number(s.duration || 4)); }, 0); }
function reelAssetByName(name) { return reelAssets.find(function (a) { return a.name === name; }) || null; }
function reelToast(msg, ms) { if (typeof showToast === "function") { showToast(msg, ms || 2600); } }

function scenesFromPost(post) {
  if (!post) { return []; }
  if (Array.isArray(post.reel_beats) && post.reel_beats.length) {
    return post.reel_beats.map(function (b) { return makeReelScene({ caption: b.caption || post.title.slice(0, 80), spoken_line: b.spoken_line || b.visual_cue || "" }); });
  }
  if (Array.isArray(post.carousel_slides) && post.carousel_slides.length) {
    return post.carousel_slides.map(function (s) { return makeReelScene({ caption: s.heading || post.title.slice(0, 80), spoken_line: s.body || "" }); });
  }
  return [makeReelScene({ caption: post.title.slice(0, 90), spoken_line: (post.content || "").slice(0, 240), duration: 5.0 })];
}
function stopReelPlayback() {
  reelPlaying = false;
  if (reelRafId) { cancelAnimationFrame(reelRafId); reelRafId = 0; }
  const btn = document.getElementById("reel-play-btn"); if (btn) { btn.textContent = "▶ Play"; }
  ["reel-vid-layer", "reel-vid-bg", "reel-audio-el"].forEach(function (id) { const el = document.getElementById(id); if (el) { try { el.pause(); } catch (_e) {} } });
}
function sceneAtTime(tSec) {
  for (let i = 0, acc = 0; i < reelScenes.length; i++) {
    const dur = Math.max(0.5, Number(reelScenes[i].duration || 4));
    if (tSec < acc + dur || i === reelScenes.length - 1) { return { index: i, scene: reelScenes[i], localT: Math.max(0, tSec - acc), start: acc, dur: dur }; }
    acc += dur;
  }
  return null;
}
function setReelInspectorTab(tab) {
  reelInspTab = ["clip", "captions", "audio"].includes(tab) ? tab : "clip";
  document.querySelectorAll("[data-insp-tab]").forEach(function (b) { b.setAttribute("aria-selected", String(b.getAttribute("data-insp-tab") === reelInspTab)); });
  const hasClip = reelScenes.length > 0, emp = document.getElementById("reel-insp-empty");
  ["clip", "captions", "audio"].forEach(function (t0) { const p = document.getElementById("reel-insp-" + t0); if (p) { p.hidden = !(t0 === reelInspTab && (hasClip || t0 === "audio")); } });
  if (emp) { emp.hidden = hasClip || reelInspTab === "audio"; }
}
function syncVideoLayer(el, targetT, rate, driftTol) {
  if (!el || el.hidden) { return; }
  el.playbackRate = rate;
  if (Math.abs((el.currentTime || 0) - targetT) > driftTol) { try { el.currentTime = targetT; } catch (_e) {} }
  if (reelPlaying && el.paused) { el.play().catch(function () {}); }
  if (!reelPlaying && !el.paused) { el.pause(); }
}
function syncReelMonitor(tSec) {
  const total = reelTotalDuration(), vp = document.getElementById("reel-viewport");
  if (vp) { vp.className = "reel-viewport" + (reelAspect === "1:1" ? " is-ar-1_1" : (reelAspect === "16:9" ? " is-ar-16_9" : "")); }
  reelPlayhead = total > 0 ? Math.max(0, Math.min(tSec, total)) : 0;
  const scrub = document.getElementById("reel-scrub"), tc = document.getElementById("reel-timecode"), dot = document.getElementById("reel-playhead-dot");
  if (scrub) { scrub.max = String(Math.max(0.5, total).toFixed(2)); scrub.value = String(reelPlayhead.toFixed(2)); scrub.disabled = total <= 0; }
  if (tc) { tc.textContent = fmtReelTime(reelPlayhead) + " / " + fmtReelTime(total); }
  if (dot) { dot.style.left = (total > 0 ? Math.min(100, (reelPlayhead / total) * 100) : 0).toFixed(2) + "%"; }
  const emp = document.getElementById("reel-empty-stage"), card = document.getElementById("reel-card-layer"), img = document.getElementById("reel-img-layer"), imgBg = document.getElementById("reel-img-bg"), vid = document.getElementById("reel-vid-layer"), vidBg = document.getElementById("reel-vid-bg"), capWrap = document.getElementById("reel-cap-wrap"), capBox = document.getElementById("reel-cap-box");
  if (!reelScenes.length) {
    if (emp) { emp.hidden = false; }
    [card, img, imgBg, vid, vidBg, capWrap].forEach(function (el) { if (el) { el.hidden = true; } });
    return;
  }
  if (emp) { emp.hidden = true; }
  const hit = sceneAtTime(reelPlayhead); if (!hit) { return; }
  const sc = hit.scene, asset = sc.media_file ? reelAssetByName(sc.media_file) : null, bv = (socialOverview && socialOverview.brand_voice) || {};
  const fltCls = sc.color_filter && sc.color_filter !== "none" ? (" reel-flt-" + sc.color_filter) : "";
  const fitCls = sc.fit_mode === "blur_fit" ? " is-fit-blur" : "";
  if (asset && asset.kind === "video") {
    [card, img, imgBg].forEach(function (el) { if (el) { el.hidden = true; } });
    const rate = Math.max(0.5, Math.min(2.0, Number(sc.speed || 1))), targetT = Math.max(0, Number(sc.trim_start || 0) + hit.localT * rate);
    if (vid) {
      vid.hidden = false; vid.className = "reel-media-el" + fitCls + fltCls;
      vid.muted = Boolean(reelMuteClips || reelAudioFile);
      if (reelLoadedVidSrc !== asset.url) { reelLoadedVidSrc = asset.url; vid.src = asset.url; if (vidBg) { vidBg.src = asset.url; } }
      syncVideoLayer(vid, targetT, rate, 0.35);
    }
    if (vidBg) { vidBg.hidden = sc.fit_mode !== "blur_fit"; syncVideoLayer(vidBg, targetT, rate, 0.45); }
  } else if (asset && asset.kind === "image") {
    [card, vid, vidBg].forEach(function (el) { if (el) { el.hidden = true; if (el.pause) { try { el.pause(); } catch (_e) {} } } });
    if (img) { img.hidden = false; img.className = "reel-media-el" + fitCls + fltCls; if (img.getAttribute("src") !== asset.url) { img.src = asset.url; } }
    if (imgBg) { imgBg.hidden = sc.fit_mode !== "blur_fit"; if (!imgBg.hidden && imgBg.getAttribute("src") !== asset.url) { imgBg.src = asset.url; } }
  } else {
    [img, imgBg, vid, vidBg].forEach(function (el) { if (el) { el.hidden = true; if (el.pause) { try { el.pause(); } catch (_e) {} } } });
    if (card) {
      card.hidden = false; card.className = "reel-card-layer is-th-" + (sc.theme || "obsidian") + fltCls;
      const br = document.getElementById("reel-card-brand"), hh = document.getElementById("reel-card-h"), sb = document.getElementById("reel-card-sub");
      if (br) { br.textContent = (bv.brand_name || "").toUpperCase(); }
      if (hh) { hh.textContent = sc.caption || "Title Card"; }
      if (sb) { sb.textContent = sc.spoken_line || ""; }
    }
  }
  if (capWrap && capBox) {
    const showCap = Boolean(reelCapStyle !== "none" && (sc.caption || "").trim() && asset && (asset.kind === "video" || asset.kind === "image"));
    capWrap.hidden = !showCap; capWrap.className = "reel-cap-wrap is-pos-" + reelCapPos;
    capBox.className = "reel-cap-box is-cap-" + reelCapStyle; capBox.textContent = sc.caption || "";
  }
}
function tickReelPlayback(now) {
  if (!reelPlaying) { return; }
  const dt = Math.min(0.25, Math.max(0, (now - reelLastTick) / 1000));
  reelLastTick = now;
  const nextT = reelPlayhead + dt;
  if (nextT >= reelTotalDuration()) { stopReelPlayback(); syncReelMonitor(0); return; }
  const hit = sceneAtTime(nextT);
  if (hit && hit.index !== reelActiveIdx) { reelActiveIdx = hit.index; renderReelTimeline(); renderReelInspector(); }
  syncReelMonitor(nextT);
  reelRafId = requestAnimationFrame(tickReelPlayback);
}
function toggleReelPlayback() {
  if (!reelScenes.length) { return; }
  if (reelPlaying) { stopReelPlayback(); return; }
  if (reelPlayhead >= reelTotalDuration() - 0.05) { reelPlayhead = 0; }
  reelPlaying = true; reelLastTick = performance.now();
  const btn = document.getElementById("reel-play-btn"); if (btn) { btn.textContent = "❚❚ Pause"; }
  const aud = document.getElementById("reel-audio-el"), aObj = reelAudioFile ? reelAssetByName(reelAudioFile) : null;
  if (aud && aObj) {
    if (aud.getAttribute("src") !== aObj.url) { aud.src = aObj.url; }
    aud.volume = Math.min(1, Math.max(0, reelAudioVol));
    try { aud.currentTime = reelPlayhead; } catch (_e) {}
    aud.play().catch(function () {});
  }
  syncReelMonitor(reelPlayhead);
  reelRafId = requestAnimationFrame(tickReelPlayback);
}
function appendAssetToTimeline(asset) {
  if (!asset) { return; }
  if (asset.kind === "audio") {
    reelAudioFile = asset.name; renderReelInspector(); renderReelTimeline();
    setSocialStatus("Attached audio track: " + asset.name); reelToast("Audio track attached: " + asset.name, 2200);
    return;
  }
  if (reelScenes.length >= 24) { return; }
  const dur = asset.kind === "video" && asset.duration_sec > 0.5 ? Math.min(60, Math.round(asset.duration_sec * 10) / 10) : 4.0;
  reelScenes.push(makeReelScene({ media_file: asset.name, duration: dur }));
  jumpToReelScene(reelScenes.length - 1);
  reelToast("Added " + asset.name + " to timeline", 2000);
}
function renderReelBin() {
  const list = document.getElementById("reel-bin-list"), cnt = document.getElementById("reel-bin-cnt");
  if (cnt) { cnt.textContent = reelAssets.length + " clip" + (reelAssets.length === 1 ? "" : "s"); }
  if (!list) { return; }
  list.innerHTML = reelAssets.length ? reelAssets.map(function (a) {
    const thumb = a.kind === "video" ? ("<video src='" + escapeHtml(a.url) + "#t=0.1' preload='metadata' muted playsinline></video>") : (a.kind === "image" ? ("<img src='" + escapeHtml(a.url) + "' alt=''/>") : "<span class='text-lg text-[#38D399]'>♫</span>");
    const badge = a.duration_sec > 0 ? (a.duration_sec.toFixed(1) + "s") : a.kind.toUpperCase();
    return "<div class='nle-asset-card' data-reel-add-asset='" + escapeHtml(a.name) + "' title='Click to add " + escapeHtml(a.name) + " to timeline'><div class='nle-asset-thumb'>" + thumb + "<span class='nle-asset-badge'>" + escapeHtml(badge) + "</span><button type='button' data-reel-rm-asset='" + escapeHtml(a.name) + "' aria-label='Remove " + escapeHtml(a.name) + "' class='nle-asset-rm'>✕</button></div><div class='nle-asset-foot'><span>" + escapeHtml(a.name) + "</span><span class='text-[#4BB8E8] font-bold'>+</span></div></div>";
  }).join("") : "<div class='text-xs text-[#738196] py-4 text-center' style='grid-column:1/-1'>Your imported clips appear here with live thumbnails.</div>";
  list.querySelectorAll("[data-reel-add-asset]").forEach(function (c) { c.addEventListener("click", function (ev) { if (!ev.target || !ev.target.closest("[data-reel-rm-asset]")) { appendAssetToTimeline(reelAssetByName(c.getAttribute("data-reel-add-asset") || "")); } }); });
  list.querySelectorAll("[data-reel-rm-asset]").forEach(function (b) {
    b.addEventListener("click", async function (ev) {
      ev.stopPropagation();
      const name = b.getAttribute("data-reel-rm-asset") || "", r = await fetch("/api/social/media/" + encodeURIComponent(name), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d && d.overview) { if (reelAudioFile === name) { reelAudioFile = ""; } reelScenes = reelScenes.filter(function (s) { return s.media_file !== name; }); renderSocialStudio(d.overview); }
    });
  });
}
function renderReelInspector() {
  const titleEl = document.getElementById("reel-insp-title"), aSel = document.getElementById("reel-audio-sel");
  setReelInspectorTab(reelInspTab);
  if (aSel) {
    const auds = reelAssets.filter(function (a) { return a.kind === "audio"; });
    aSel.innerHTML = "<option value=''>No external audio track</option>" + auds.map(function (a) { return "<option value='" + escapeHtml(a.name) + "'>" + escapeHtml(a.name + (a.duration_sec ? (" (" + a.duration_sec + "s)") : "")) + "</option>"; }).join("");
    aSel.value = reelAudioFile || "";
  }
  if (!reelScenes.length) { if (titleEl) { titleEl.textContent = "Inspector"; } return; }
  reelActiveIdx = Math.max(0, Math.min(reelActiveIdx, reelScenes.length - 1));
  const sc = reelScenes[reelActiveIdx], setV = function (id, v) { const el = document.getElementById(id); if (el && document.activeElement !== el) { el.value = v; } };
  if (titleEl) { titleEl.textContent = "Clip " + (reelActiveIdx + 1) + " / " + reelScenes.length; }
  setV("reel-sc-dur", String(sc.duration || 4)); setV("reel-sc-trim", String(sc.trim_start || 0)); setV("reel-sc-cap", sc.caption || ""); setV("reel-sc-spoken", sc.spoken_line || "");
  setV("reel-sc-theme", sc.theme || "obsidian"); setV("reel-cap-style", reelCapStyle); setV("reel-cap-pos", reelCapPos);
  const thRow = document.getElementById("reel-card-theme-row"); if (thRow) { thRow.hidden = Boolean(sc.media_file); }
  [["data-reel-fit", sc.fit_mode || "cover"], ["data-reel-spd", String(sc.speed || 1)], ["data-reel-flt", sc.color_filter || "none"]].forEach(function (pair) {
    document.querySelectorAll("[" + pair[0] + "]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute(pair[0]) === pair[1])); });
  });
}
function renderReelTimeline() {
  const sum = document.getElementById("reel-tl-summary"), scLane = document.getElementById("reel-track-scenes"), cpLane = document.getElementById("reel-track-caps"), auLane = document.getElementById("reel-track-audio");
  const total = reelTotalDuration(), rMid = document.getElementById("reel-r-mid"), rEnd = document.getElementById("reel-r-end");
  if (sum) { sum.textContent = reelScenes.length + " clip" + (reelScenes.length === 1 ? "" : "s") + " · " + total.toFixed(1) + "s"; }
  if (rMid) { rMid.textContent = total > 0 ? (total / 2).toFixed(1) + "s" : ""; }
  if (rEnd) { rEnd.textContent = total.toFixed(1) + "s"; }
  if (scLane) {
    scLane.innerHTML = reelScenes.length ? reelScenes.map(function (s, idx) {
      const a = s.media_file ? reelAssetByName(s.media_file) : null, k = a ? a.kind : "card", spdTag = Number(s.speed || 1) !== 1 ? (" · " + s.speed + "×") : "";
      return "<button type='button' data-reel-sc='" + idx + "' class='reel-clip is-kind-" + k + (idx === reelActiveIdx ? " is-active" : "") + "' style='flex:" + Math.max(1, Number(s.duration || 4)) + " 1 7.5rem'>"
        + "<span class='reel-clip-top'><span>#" + (idx + 1) + " " + k.toUpperCase() + spdTag + "</span><span>" + Number(s.duration || 4).toFixed(1) + "s</span></span>"
        + "<span class='reel-clip-cap'>" + escapeHtml(s.media_file || s.caption || ("Title Card " + (idx + 1))) + "</span></button>";
    }).join("") : "<div class='text-xs text-[#738196] flex items-center px-2'><span>Drop or import a video clip above to start your timeline.</span></div>";
    scLane.querySelectorAll("[data-reel-sc]").forEach(function (b) { b.addEventListener("click", function () { jumpToReelScene(Number(b.getAttribute("data-reel-sc") || 0)); }); });
  }
  if (cpLane) {
    cpLane.innerHTML = reelScenes.length ? reelScenes.map(function (s) {
      return "<div class='reel-cap-seg' style='flex:" + Math.max(1, Number(s.duration || 4)) + " 1 7.5rem' title='" + escapeHtml(s.caption || "") + "'>" + escapeHtml(s.caption || "—") + "</div>";
    }).join("") : "<div class='text-xs text-[#738196] flex items-center px-2'><span>Optional captions appear synced under each clip.</span></div>";
  }
  if (auLane) {
    const aObj = reelAudioFile ? reelAssetByName(reelAudioFile) : null;
    auLane.innerHTML = aObj
      ? ("<div class='reel-audio-pill'><span>♫ " + escapeHtml(aObj.name) + (aObj.duration_sec ? (" · " + aObj.duration_sec + "s") : "") + " · Vol " + Math.round(reelAudioVol * 100) + "%</span><button id='reel-clear-aud' type='button' class='wb-btn wb-btn-sm'>Remove</button></div>")
      : "<div class='text-xs text-[#738196] flex items-center px-2'><span>Original video audio plays automatically, or import music / generate TTS voiceover in Audio tab.</span></div>";
    const clr = document.getElementById("reel-clear-aud");
    if (clr) { clr.addEventListener("click", function () { reelAudioFile = ""; stopReelPlayback(); renderReelInspector(); renderReelTimeline(); }); }
  }
}
function jumpToReelScene(idx) {
  if (!reelScenes.length) { syncReelMonitor(0); return; }
  reelActiveIdx = Math.max(0, Math.min(idx, reelScenes.length - 1));
  let startT = 0;
  for (let i = 0; i < reelActiveIdx; i++) { startT += Math.max(0.5, Number(reelScenes[i].duration || 4)); }
  renderReelInspector(); renderReelTimeline(); syncReelMonitor(startT);
}
async function uploadReelMediaFiles(fileList) {
  const files = Array.from(fileList || []);
  for (let i = 0; i < files.length; i++) {
    const f = files[i], fd = new FormData(); fd.append("file", f);
    setSocialStatus("Uploading " + f.name + "…");
    try {
      const r = await fetch("/api/social/media/upload", { method: "POST", body: fd }), d = await safeJson(r);
      if (!r.ok) { const msg = (d && d.detail) || ("Upload failed (HTTP " + r.status + ")."); setSocialStatus(msg); reelToast(msg, 4200); continue; }
      if (d && d.overview) { renderSocialStudio(d.overview); }
      if (d && d.asset) { appendAssetToTimeline(d.asset); }
      setSocialStatus("Imported: " + ((d && d.asset && d.asset.name) || f.name));
    } catch (_err) { setSocialStatus("Could not upload " + f.name + "."); reelToast("Could not upload " + f.name, 3600); }
  }
}
function syncReelsAndCarousel(ov) {
  if (!ov) { return; }
  const posts = Array.isArray(ov.posts) ? ov.posts : [];
  reelAssets = Array.isArray(ov.media_assets) ? ov.media_assets : [];
  const rSel = document.getElementById("reel-post-sel");
  if (rSel) {
    rSel.innerHTML = "<option value=''>From draft (optional)…</option>" + posts.map(function (p) {
      return "<option value='" + escapeHtml(p.id) + "'" + (p.id === reelPostId ? " selected" : "") + ">" + escapeHtml("[" + socPlatLabel(p.platform) + "] " + p.title) + "</option>";
    }).join("");
  }
  renderReelBin(); renderReelInspector(); renderReelTimeline(); syncReelMonitor(reelPlayhead);
  const cPost = posts.find(function (p) { return p.id === socialSelectedMediaPost; }) || posts[0] || null;
  if (typeof loadPostIntoCarousel === "function" && !(typeof carDirty !== "undefined" && carDirty)) { loadPostIntoCarousel(cPost); }
  else if (typeof renderCarouselDesigner === "function") { renderCarouselDesigner(); }
}
function buildReelRenderPayload(approved) {
  const ttl = ((document.getElementById("reel-title-inp") || {}).value || "").trim() || "My Reel";
  return {
    title: ttl, aspect_ratio: reelAspect, seconds_per_slide: 4, audio_file: reelAudioFile, audio_volume: reelAudioVol,
    mute_clip_audio: reelMuteClips, burn_captions: reelBurnCaps, caption_style: reelCapStyle, caption_pos: reelCapPos, fps: 30,
    scenes: reelScenes.map(function (s) { return { caption: s.caption || "", spoken_line: s.spoken_line || "", media_file: s.media_file || "", duration: Math.max(0.5, Math.min(120, Number(s.duration || 4))), trim_start: Math.max(0, Number(s.trim_start || 0)), speed: Math.max(0.5, Math.min(2, Number(s.speed || 1))), fit_mode: s.fit_mode || "cover", color_filter: s.color_filter || "none", motion: "none", theme: s.theme || "obsidian" }; }),
    approved: Boolean(approved),
  };
}
function showRenderedReelPreview(url, relPath) {
  const box = document.getElementById("reel-rendered-box"), vid = document.getElementById("reel-rendered-video"), pEl = document.getElementById("reel-rendered-path"), dl = document.getElementById("reel-rendered-dl");
  if (!box || !vid) { return; }
  box.hidden = false; vid.src = url + "?t=" + Date.now() + "#t=0.1";
  if (pEl) { pEl.textContent = relPath || url; }
  if (dl) { dl.href = url; }
}
function bindSocialReelsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const on = function (id, ev, fn) { const el = document.getElementById(id); if (el) { el.addEventListener(ev, fn); } };
  const openPicker = function () { const fi = document.getElementById("reel-file-input"); if (fi) { fi.click(); } };
  const moveScene = function (d) { const nxt = reelActiveIdx + d; if (nxt < 0 || nxt >= reelScenes.length) { return; } const x = reelScenes.splice(reelActiveIdx, 1)[0]; reelScenes.splice(nxt, 0, x); jumpToReelScene(nxt); };
  ["reel-import-btn", "reel-stage-import-btn", "reel-tl-add-media", "reel-aud-imp-btn"].forEach(function (id) { on(id, "click", openPicker); });
  on("reel-file-input", "change", function (e) { uploadReelMediaFiles(e.target.files).finally(function () { e.target.value = ""; }); });
  ["reel-import-btn", "reel-stage-drop"].forEach(function (id) {
    const el = document.getElementById(id); if (!el) { return; }
    el.addEventListener("dragover", function (e) { e.preventDefault(); el.classList.add("is-drag"); });
    el.addEventListener("dragleave", function () { el.classList.remove("is-drag"); });
    el.addEventListener("drop", function (e) { e.preventDefault(); el.classList.remove("is-drag"); if (e.dataTransfer && e.dataTransfer.files) { uploadReelMediaFiles(e.dataTransfer.files); } });
  });
  const addCard = function () { if (reelScenes.length >= 24) { return; } reelScenes.splice(reelScenes.length ? reelActiveIdx + 1 : 0, 0, makeReelScene({ caption: "Title Card" })); jumpToReelScene(reelScenes.length === 1 ? 0 : reelActiveIdx + 1); };
  on("reel-add-scene-btn", "click", addCard); on("reel-stage-card-btn", "click", addCard);
  on("reel-post-sel", "change", function (e) {
    const pid = e.target.value || ""; if (!pid) { return; }
    stopReelPlayback(); reelPostId = pid;
    const p = ((socialOverview && socialOverview.posts) || []).find(function (x) { return x.id === pid; });
    if (p) { const ti = document.getElementById("reel-title-inp"); if (ti) { ti.value = p.title.slice(0, 80); } reelScenes = scenesFromPost(p); jumpToReelScene(0); }
  });
  document.querySelectorAll("[data-reel-ar]").forEach(function (b) { b.addEventListener("click", function () { reelAspect = b.getAttribute("data-reel-ar") || "9:16"; document.querySelectorAll("[data-reel-ar]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); }); syncReelMonitor(reelPlayhead); }); });
  document.querySelectorAll("[data-insp-tab]").forEach(function (b) { b.addEventListener("click", function () { setReelInspectorTab(b.getAttribute("data-insp-tab") || "clip"); }); });
  [["data-reel-fit", "fit_mode", false], ["data-reel-spd", "speed", true], ["data-reel-flt", "color_filter", false]].forEach(function (cfg) {
    document.querySelectorAll("[" + cfg[0] + "]").forEach(function (b) {
      b.addEventListener("click", function () { if (!reelScenes[reelActiveIdx]) { return; } reelScenes[reelActiveIdx][cfg[1]] = cfg[2] ? Number(b.getAttribute(cfg[0]) || 1) : (b.getAttribute(cfg[0]) || ""); renderReelInspector(); if (cfg[2]) { renderReelTimeline(); } syncReelMonitor(reelPlayhead); });
    });
  });
  on("reel-play-btn", "click", toggleReelPlayback);
  on("reel-restart-btn", "click", function () { stopReelPlayback(); syncReelMonitor(0); });
  on("reel-scrub", "input", function (e) { stopReelPlayback(); syncReelMonitor(Number(e.target.value || 0)); });
  on("reel-ruler", "pointerdown", function (e) {
    const total = reelTotalDuration(), r = e.currentTarget.getBoundingClientRect(); if (total <= 0) { return; }
    stopReelPlayback();
    const t = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width))) * total, hit = sceneAtTime(t);
    if (hit) { reelActiveIdx = hit.index; renderReelInspector(); renderReelTimeline(); }
    syncReelMonitor(t);
  });
  on("reel-safe-btn", "click", function (e) { const onNow = e.currentTarget.getAttribute("aria-pressed") !== "true"; e.currentTarget.setAttribute("aria-pressed", String(onNow)); const sz = document.getElementById("reel-safezone"); if (sz) { sz.hidden = !onNow; } });
  on("reel-sc-split", "click", function () {
    if (!reelScenes.length || reelScenes.length >= 24) { return; }
    const hit = sceneAtTime(reelPlayhead) || { index: reelActiveIdx, localT: Number(reelScenes[reelActiveIdx].duration || 4) / 2 }, cur = reelScenes[hit.index], dur = Number(cur.duration || 4);
    const cut = (hit.localT > 0.4 && hit.localT < dur - 0.4) ? Math.round(hit.localT * 10) / 10 : Math.round((dur / 2) * 10) / 10;
    if (cut < 0.5 || dur - cut < 0.5) { return; }
    cur.duration = cut;
    reelScenes.splice(hit.index + 1, 0, Object.assign({}, cur, { duration: Math.round((dur - cut) * 10) / 10, trim_start: Math.round((Number(cur.trim_start || 0) + cut * Number(cur.speed || 1)) * 10) / 10 }));
    jumpToReelScene(hit.index + 1);
  });
  on("reel-vo-gen-btn", "click", async function () {
    const script = reelScenes.map(function (s) { return (s.spoken_line || s.caption || "").trim(); }).filter(Boolean).join(". ");
    if (!script) { setSocialStatus("Add caption or script text first for TTS voiceover."); reelToast("Add caption or script text first for TTS voiceover.", 2800); return; }
    setSocialStatus("Synthesizing local TTS voiceover…");
    const r = await fetch("/api/social/media/voiceover", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: script, language: typeof activeUiLang !== "undefined" ? activeUiLang : "en", title: "reel-voiceover" }) }), d = await safeJson(r);
    if (!r.ok) { setSocialStatus((d && d.detail) || "Voiceover synthesis unavailable."); return; }
    if (d && d.asset && d.asset.name) { reelAudioFile = d.asset.name; }
    if (d && d.overview) { renderSocialStudio(d.overview); }
    setSocialStatus("Voiceover attached to Audio Track.");
  });
  on("reel-sc-dur", "change", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].duration = Math.max(0.5, Math.min(120, Number(e.target.value || 4))); renderReelTimeline(); syncReelMonitor(reelPlayhead); } });
  on("reel-sc-trim", "change", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].trim_start = Math.max(0, Number(e.target.value || 0)); syncReelMonitor(reelPlayhead); } });
  [["reel-sc-cap", "input", "caption", true], ["reel-sc-spoken", "input", "spoken_line", false], ["reel-sc-theme", "change", "theme", false]].forEach(function (c) {
    on(c[0], c[1], function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx][c[2]] = e.target.value || (c[2] === "theme" ? "obsidian" : ""); if (c[3]) { renderReelTimeline(); } syncReelMonitor(reelPlayhead); } });
  });
  on("reel-cap-style", "change", function (e) { reelCapStyle = e.target.value || "glass_pill"; syncReelMonitor(reelPlayhead); });
  on("reel-cap-pos", "change", function (e) { reelCapPos = e.target.value || "bottom"; syncReelMonitor(reelPlayhead); });
  on("reel-burn-cap", "change", function (e) { reelBurnCaps = Boolean(e.target.checked); });
  on("reel-mute-clips", "change", function (e) { reelMuteClips = Boolean(e.target.checked); syncReelMonitor(reelPlayhead); });
  on("reel-audio-sel", "change", function (e) { reelAudioFile = e.target.value || ""; stopReelPlayback(); renderReelTimeline(); });
  on("reel-audio-vol", "input", function (e) { reelAudioVol = Number(e.target.value || 1); const a = document.getElementById("reel-audio-el"); if (a) { a.volume = Math.min(1, Math.max(0, reelAudioVol)); } renderReelTimeline(); });
  on("reel-dup-scene-btn", "click", function () { if (reelScenes[reelActiveIdx] && reelScenes.length < 24) { reelScenes.splice(reelActiveIdx + 1, 0, Object.assign({}, reelScenes[reelActiveIdx])); jumpToReelScene(reelActiveIdx + 1); } });
  on("reel-sc-left", "click", function () { moveScene(-1); }); on("reel-sc-right", "click", function () { moveScene(1); });
  on("reel-sc-del", "click", function () { if (reelScenes.length) { reelScenes.splice(reelActiveIdx, 1); stopReelPlayback(); jumpToReelScene(Math.max(0, reelActiveIdx - 1)); } });
  on("reel-save-beats-btn", "click", async function () {
    if (!reelPostId || !reelScenes.length) { reelToast("Pick a draft in the top selector to save script beats.", 2400); return; }
    let curT = 0;
    const beats = reelScenes.map(function (s) { const st = fmtReelTime(curT); curT += Number(s.duration || 4); return { timecode: st + "–" + fmtReelTime(curT), visual_cue: s.media_file || s.theme || "card", spoken_line: (s.spoken_line || "").slice(0, 400), caption: (s.caption || "").slice(0, 160) }; });
    const r = await fetch("/api/social/posts/" + encodeURIComponent(reelPostId), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reel_beats: beats }) });
    if (r.ok) { setSocialStatus("Saved script beats to draft."); }
  });
  on("reel-rendered-close", "click", function () { const b = document.getElementById("reel-rendered-box"); if (b) { b.hidden = true; } });
}
"""
