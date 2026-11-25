"""Client controller for Interactive 9:16 Multi-Track Reels Video Editor (NLE Preview, Clips, Captions & Audio)."""

SOCIAL_REELS_SCRIPT: str = r"""
let reelPostId = "", reelScenes = [], reelActiveIdx = 0, reelAssets = [], reelAudioFile = "", reelAudioVol = 1.0;
let reelCapStyle = "glass_pill", reelCapPos = "bottom", reelBurnCaps = true, reelMuteClips = false;
let reelPlaying = false, reelPlayhead = 0, reelRafId = 0, reelLastTick = 0, reelLoadedVidSrc = "";

function fmtReelTime(sec) {
  const s = Math.max(0, Number(sec || 0)), m = Math.floor(s / 60), rem = (s % 60).toFixed(1).padStart(4, "0");
  return String(m).padStart(2, "0") + ":" + rem;
}
function reelTotalDuration() { return reelScenes.reduce(function (acc, s) { return acc + Math.max(0.5, Number(s.duration || 4)); }, 0); }
function reelAssetByName(name) { return reelAssets.find(function (a) { return a.name === name; }) || null; }

function scenesFromPost(post) {
  if (!post) { return [{ caption: "Hook: Grab attention in 2 seconds", spoken_line: "Start with one sharp visual hook.", media_file: "", duration: 4.0, trim_start: 0, motion: "zoom_in", theme: "obsidian" }]; }
  if (Array.isArray(post.reel_beats) && post.reel_beats.length) {
    return post.reel_beats.map(function (b) { return { caption: b.caption || post.title.slice(0, 80), spoken_line: b.spoken_line || b.visual_cue || "", media_file: "", duration: 4.0, trim_start: 0, motion: "zoom_in", theme: "obsidian" }; });
  }
  if (Array.isArray(post.carousel_slides) && post.carousel_slides.length) {
    return post.carousel_slides.map(function (s) { return { caption: s.heading || post.title.slice(0, 80), spoken_line: s.body || "", media_file: "", duration: 4.0, trim_start: 0, motion: "zoom_in", theme: "obsidian" }; });
  }
  return [{ caption: post.title.slice(0, 90), spoken_line: (post.content || "").slice(0, 260), media_file: "", duration: 5.0, trim_start: 0, motion: "zoom_in", theme: "obsidian" }];
}
function stopReelPlayback() {
  reelPlaying = false;
  if (reelRafId) { cancelAnimationFrame(reelRafId); reelRafId = 0; }
  const btn = document.getElementById("reel-play-btn"); if (btn) { btn.textContent = "▶ Play"; }
  const vid = document.getElementById("reel-vid-layer"); if (vid) { try { vid.pause(); } catch (_e) {} }
  const aud = document.getElementById("reel-audio-el"); if (aud) { try { aud.pause(); } catch (_e) {} }
}
function sceneAtTime(tSec) {
  let acc = 0;
  for (let i = 0; i < reelScenes.length; i++) {
    const dur = Math.max(0.5, Number(reelScenes[i].duration || 4));
    if (tSec < acc + dur || i === reelScenes.length - 1) { return { index: i, scene: reelScenes[i], localT: Math.max(0, tSec - acc), start: acc, dur: dur }; }
    acc += dur;
  }
  return null;
}
function renderReelMonitorAt(tSec) {
  const total = Math.max(0.5, reelTotalDuration());
  reelPlayhead = Math.max(0, Math.min(tSec, total));
  const hit = sceneAtTime(reelPlayhead), scrub = document.getElementById("reel-scrub"), tc = document.getElementById("reel-timecode");
  if (scrub) { scrub.max = String(total.toFixed(1)); scrub.value = String(reelPlayhead.toFixed(1)); }
  if (tc) { tc.textContent = fmtReelTime(reelPlayhead) + " / " + fmtReelTime(total); }
  if (!hit) { return; }
  const sc = hit.scene, asset = sc.media_file ? reelAssetByName(sc.media_file) : null, bv = (socialOverview && socialOverview.brand_voice) || {};
  const card = document.getElementById("reel-card-layer"), img = document.getElementById("reel-img-layer"), vid = document.getElementById("reel-vid-layer");
  const capWrap = document.getElementById("reel-cap-wrap"), capBox = document.getElementById("reel-cap-box");
  if (asset && asset.kind === "video") {
    if (card) { card.hidden = true; } if (img) { img.hidden = true; }
    if (vid) {
      vid.hidden = false; vid.muted = Boolean(reelMuteClips || reelAudioFile);
      if (reelLoadedVidSrc !== asset.url) { reelLoadedVidSrc = asset.url; vid.src = asset.url; }
      const targetT = Math.max(0, Number(sc.trim_start || 0) + hit.localT);
      if (Math.abs((vid.currentTime || 0) - targetT) > 0.35) { try { vid.currentTime = targetT; } catch (_e) {} }
      if (reelPlaying && vid.paused) { vid.play().catch(function () {}); }
      if (!reelPlaying && !vid.paused) { vid.pause(); }
    }
  } else if (asset && asset.kind === "image") {
    if (card) { card.hidden = true; } if (vid) { vid.hidden = true; try { vid.pause(); } catch (_e) {} }
    if (img) {
      img.hidden = false;
      if (img.getAttribute("src") !== asset.url) { img.src = asset.url; }
      const prog = Math.min(1, hit.localT / Math.max(0.5, hit.dur));
      img.style.transform = sc.motion === "zoom_in" ? ("scale(" + (1 + prog * 0.1).toFixed(3) + ")") : (sc.motion === "zoom_out" ? ("scale(" + (1.1 - prog * 0.1).toFixed(3) + ")") : "scale(1)");
    }
  } else {
    if (img) { img.hidden = true; } if (vid) { vid.hidden = true; try { vid.pause(); } catch (_e) {} }
    if (card) {
      card.hidden = false; card.className = "reel-card-layer is-th-" + (sc.theme || "obsidian");
      const br = document.getElementById("reel-card-brand"), hh = document.getElementById("reel-card-h"), sb = document.getElementById("reel-card-sub");
      if (br) { br.textContent = (bv.brand_name || "REALM STUDIO").toUpperCase() + " · " + String(hit.index + 1).padStart(2, "0") + "/" + String(reelScenes.length).padStart(2, "0"); }
      if (hh) { hh.textContent = sc.caption || ("Scene " + (hit.index + 1)); }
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
  if (nextT >= reelTotalDuration()) { stopReelPlayback(); renderReelMonitorAt(0); return; }
  const hit = sceneAtTime(nextT);
  if (hit && hit.index !== reelActiveIdx) { reelActiveIdx = hit.index; renderReelTimeline(); renderReelInspector(); }
  renderReelMonitorAt(nextT);
  reelRafId = requestAnimationFrame(tickReelPlayback);
}
function toggleReelPlayback() {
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
  renderReelMonitorAt(reelPlayhead);
  reelRafId = requestAnimationFrame(tickReelPlayback);
}
function renderReelBin() {
  const list = document.getElementById("reel-bin-list"), cnt = document.getElementById("reel-bin-cnt");
  if (cnt) { cnt.textContent = reelAssets.length + " clip" + (reelAssets.length === 1 ? "" : "s"); }
  if (!list) { return; }
  list.innerHTML = reelAssets.length ? reelAssets.map(function (a) {
    const sub = (a.duration_sec > 0 ? (a.duration_sec + "s · ") : "") + Math.max(1, Math.round((a.size_bytes || 0) / 1024)) + " KB";
    return "<div class='reel-asset-row'><span class='reel-asset-kind'>" + escapeHtml(a.kind) + "</span>"
      + "<div class='reel-asset-meta'><span class='reel-asset-name' title='" + escapeHtml(a.name) + "'>" + escapeHtml(a.name) + "</span><span class='reel-asset-sub'>" + escapeHtml(sub) + "</span></div>"
      + "<button type='button' data-reel-use='" + escapeHtml(a.name) + "' class='wb-btn wb-btn-sm'>" + (a.kind === "audio" ? "Set Audio" : "Use") + "</button>"
      + "<button type='button' data-reel-rm-asset='" + escapeHtml(a.name) + "' aria-label='Remove clip' class='wb-btn wb-btn-sm'>✕</button></div>";
  }).join("") : "<div class='text-xs text-[#738196] py-3 text-center'>No imported media yet — click <strong>+ Import Video / Image / Audio</strong> or <strong>Generate TTS Voiceover</strong> above.</div>";
  list.querySelectorAll("[data-reel-use]").forEach(function (b) {
    b.addEventListener("click", function () {
      const a = reelAssetByName(b.getAttribute("data-reel-use") || "");
      if (!a) { return; }
      if (a.kind === "audio") { reelAudioFile = a.name; renderReelInspector(); renderReelTimeline(); setSocialStatus("Attached audio track: " + a.name); return; }
      if (reelScenes[reelActiveIdx]) {
        reelScenes[reelActiveIdx].media_file = a.name;
        if (a.kind === "video" && a.duration_sec > 0.5) { reelScenes[reelActiveIdx].duration = Math.min(10, Math.round(a.duration_sec * 2) / 2); }
        renderReelInspector(); renderReelTimeline(); jumpToReelScene(reelActiveIdx);
      }
    });
  });
  list.querySelectorAll("[data-reel-rm-asset]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const name = b.getAttribute("data-reel-rm-asset") || "";
      const r = await fetch("/api/social/media/" + encodeURIComponent(name), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d && d.overview) {
        if (reelAudioFile === name) { reelAudioFile = ""; }
        reelScenes.forEach(function (s) { if (s.media_file === name) { s.media_file = ""; } });
        renderSocialStudio(d.overview);
      }
    });
  });
}
function renderReelInspector() {
  if (!reelScenes.length) { return; }
  reelActiveIdx = Math.max(0, Math.min(reelActiveIdx, reelScenes.length - 1));
  const sc = reelScenes[reelActiveIdx], titleEl = document.getElementById("reel-insp-title");
  if (titleEl) { titleEl.textContent = "Scene " + (reelActiveIdx + 1) + " of " + reelScenes.length + " Inspector"; }
  const mSel = document.getElementById("reel-sc-media");
  if (mSel) {
    const visuals = reelAssets.filter(function (a) { return a.kind === "video" || a.kind === "image"; });
    mSel.innerHTML = "<option value=''>Gradient Title Card (No media)</option>" + visuals.map(function (a) { return "<option value='" + escapeHtml(a.name) + "'>" + escapeHtml("[" + a.kind.toUpperCase() + "] " + a.name) + "</option>"; }).join("");
    mSel.value = sc.media_file || "";
  }
  const aSel = document.getElementById("reel-audio-sel");
  if (aSel) {
    const auds = reelAssets.filter(function (a) { return a.kind === "audio"; });
    aSel.innerHTML = "<option value=''>No external audio track</option>" + auds.map(function (a) { return "<option value='" + escapeHtml(a.name) + "'>" + escapeHtml(a.name + (a.duration_sec ? (" (" + a.duration_sec + "s)") : "")) + "</option>"; }).join("");
    aSel.value = reelAudioFile || "";
  }
  const setV = function (id, v) { const el = document.getElementById(id); if (el && document.activeElement !== el) { el.value = v; } };
  setV("reel-sc-dur", String(sc.duration || 4)); setV("reel-sc-trim", String(sc.trim_start || 0));
  setV("reel-sc-cap", sc.caption || ""); setV("reel-sc-spoken", sc.spoken_line || "");
  setV("reel-sc-theme", sc.theme || "obsidian"); setV("reel-cap-style", reelCapStyle); setV("reel-cap-pos", reelCapPos);
}
function renderReelTimeline() {
  const sum = document.getElementById("reel-tl-summary"), scLane = document.getElementById("reel-track-scenes"), cpLane = document.getElementById("reel-track-caps"), auLane = document.getElementById("reel-track-audio");
  if (sum) { sum.textContent = reelScenes.length + " scenes · " + reelTotalDuration().toFixed(1) + "s"; }
  if (scLane) {
    scLane.innerHTML = reelScenes.map(function (s, idx) {
      const a = s.media_file ? reelAssetByName(s.media_file) : null, k = a ? a.kind : "card", flexW = Math.max(1, Number(s.duration || 4));
      return "<button type='button' data-reel-sc='" + idx + "' class='reel-clip is-kind-" + k + (idx === reelActiveIdx ? " is-active" : "") + "' style='flex:" + flexW + " 1 7.2rem'>"
        + "<span class='reel-clip-top'><span>#" + (idx + 1) + " " + k.toUpperCase() + "</span><span>" + Number(s.duration || 4).toFixed(1) + "s</span></span>"
        + "<span class='reel-clip-cap'>" + escapeHtml(s.media_file || s.caption || ("Scene " + (idx + 1))) + "</span></button>";
    }).join("");
    scLane.querySelectorAll("[data-reel-sc]").forEach(function (b) { b.addEventListener("click", function () { jumpToReelScene(Number(b.getAttribute("data-reel-sc") || 0)); }); });
  }
  if (cpLane) {
    cpLane.innerHTML = reelScenes.map(function (s) {
      return "<div class='reel-cap-seg' style='flex:" + Math.max(1, Number(s.duration || 4)) + " 1 7.2rem' title='" + escapeHtml(s.caption || "") + "'>" + escapeHtml(s.caption || "(no caption)") + "</div>";
    }).join("");
  }
  if (auLane) {
    const aObj = reelAudioFile ? reelAssetByName(reelAudioFile) : null;
    auLane.innerHTML = aObj
      ? ("<div class='reel-audio-pill'><span>♫ " + escapeHtml(aObj.name) + (aObj.duration_sec ? (" · " + aObj.duration_sec + "s") : "") + " · Vol " + Math.round(reelAudioVol * 100) + "%</span><button id='reel-clear-aud' type='button' class='wb-btn wb-btn-sm'>Remove</button></div>")
      : "<div class='text-xs text-[#738196] flex items-center px-2'><span>No audio track attached — click <strong>Generate TTS Voiceover</strong> or pick an audio file from the Media Bin.</span></div>";
    const clr = document.getElementById("reel-clear-aud");
    if (clr) { clr.addEventListener("click", function () { reelAudioFile = ""; stopReelPlayback(); renderReelInspector(); renderReelTimeline(); }); }
  }
}
function jumpToReelScene(idx) {
  reelActiveIdx = Math.max(0, Math.min(idx, reelScenes.length - 1));
  let startT = 0;
  for (let i = 0; i < reelActiveIdx; i++) { startT += Math.max(0.5, Number(reelScenes[i].duration || 4)); }
  renderReelInspector(); renderReelTimeline(); renderReelMonitorAt(startT);
}
function syncReelsAndCarousel(ov) {
  if (!ov) { return; }
  const posts = Array.isArray(ov.posts) ? ov.posts : [];
  reelAssets = Array.isArray(ov.media_assets) ? ov.media_assets : [];
  const rSel = document.getElementById("reel-post-sel");
  if (rSel) {
    if (!reelPostId || !posts.some(function (p) { return p.id === reelPostId; })) {
      const pref = posts.find(function (p) { return p.platform === "instagram_reel" || p.platform === "youtube_short"; });
      reelPostId = (pref && pref.id) || (posts[0] && posts[0].id) || "";
    }
    rSel.innerHTML = posts.length ? posts.map(function (p) {
      return "<option value='" + escapeHtml(p.id) + "'" + (p.id === reelPostId ? " selected" : "") + ">" + escapeHtml("[" + socPlatLabel(p.platform) + "] " + p.title) + "</option>";
    }).join("") : "<option value=''>Create or atomize a draft first…</option>";
  }
  const activePost = posts.find(function (p) { return p.id === reelPostId; }) || posts[0] || null;
  if (!reelScenes.length) { reelScenes = scenesFromPost(activePost); }
  renderReelBin(); renderReelInspector(); renderReelTimeline(); renderReelMonitorAt(reelPlayhead);
  const cPost = posts.find(function (p) { return p.id === socialSelectedMediaPost; }) || posts[0] || null;
  if (typeof loadPostIntoCarousel === "function" && !(typeof carDirty !== "undefined" && carDirty)) { loadPostIntoCarousel(cPost); }
  else if (typeof renderCarouselDesigner === "function") { renderCarouselDesigner(); }
}
function buildReelRenderPayload(approved) {
  return {
    seconds_per_slide: 4, audio_file: reelAudioFile, audio_volume: reelAudioVol, mute_clip_audio: reelMuteClips,
    burn_captions: reelBurnCaps, caption_style: reelCapStyle, caption_pos: reelCapPos, fps: 30,
    scenes: reelScenes.map(function (s) {
      return { caption: s.caption || "", spoken_line: s.spoken_line || "", media_file: s.media_file || "", duration: Math.max(0.5, Math.min(30, Number(s.duration || 4))), trim_start: Math.max(0, Number(s.trim_start || 0)), motion: s.motion || "zoom_in", theme: s.theme || "obsidian" };
    }),
    approved: Boolean(approved),
  };
}
function showRenderedReelPreview(url, relPath) {
  const box = document.getElementById("reel-rendered-box"), vid = document.getElementById("reel-rendered-video"), pEl = document.getElementById("reel-rendered-path"), dl = document.getElementById("reel-rendered-dl");
  if (!box || !vid) { return; }
  box.hidden = false; vid.src = url + "?t=" + Date.now();
  if (pEl) { pEl.textContent = relPath || url; }
  if (dl) { dl.href = url; }
}
function bindSocialReelsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const on = function (id, ev, fn) { const el = document.getElementById(id); if (el) { el.addEventListener(ev, fn); } };
  on("reel-post-sel", "change", function (e) {
    stopReelPlayback(); reelPostId = e.target.value || "";
    const p = ((socialOverview && socialOverview.posts) || []).find(function (x) { return x.id === reelPostId; });
    reelScenes = scenesFromPost(p); reelActiveIdx = 0; reelPlayhead = 0;
    renderReelInspector(); renderReelTimeline(); renderReelMonitorAt(0);
  });
  on("reel-play-btn", "click", toggleReelPlayback);
  on("reel-restart-btn", "click", function () { stopReelPlayback(); renderReelMonitorAt(0); });
  on("reel-scrub", "input", function (e) { stopReelPlayback(); renderReelMonitorAt(Number(e.target.value || 0)); });
  on("reel-safe-btn", "click", function (e) {
    const onNow = e.currentTarget.getAttribute("aria-pressed") !== "true";
    e.currentTarget.setAttribute("aria-pressed", String(onNow));
    const sz = document.getElementById("reel-safezone"); if (sz) { sz.hidden = !onNow; }
  });
  on("reel-import-btn", "click", function () { const fi = document.getElementById("reel-file-input"); if (fi) { fi.click(); } });
  on("reel-file-input", "change", async function (e) {
    const f = e.target.files && e.target.files[0]; e.target.value = "";
    if (!f) { return; }
    setSocialStatus("Importing " + f.name + "…");
    const fd = new FormData(); fd.append("file", f);
    const r = await fetch("/api/social/media/upload", { method: "POST", body: fd }), d = await safeJson(r);
    if (!r.ok) { setSocialStatus((d && d.detail) || "Media import failed."); return; }
    if (d && d.overview) { renderSocialStudio(d.overview); }
    setSocialStatus("Imported clip: " + ((d && d.asset && d.asset.name) || f.name));
  });
  on("reel-vo-gen-btn", "click", async function () {
    const script = reelScenes.map(function (s) { return (s.spoken_line || s.caption || "").trim(); }).filter(Boolean).join(". ");
    if (!script) { setSocialStatus("Add spoken lines or captions first to generate voiceover."); return; }
    setSocialStatus("Synthesizing local TTS voiceover…");
    const r = await fetch("/api/social/media/voiceover", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: script, language: typeof activeUiLang !== "undefined" ? activeUiLang : "en", title: "reel-voiceover" }) });
    const d = await safeJson(r);
    if (!r.ok) { setSocialStatus((d && d.detail) || "Voiceover synthesis unavailable."); return; }
    if (d && d.asset && d.asset.name) { reelAudioFile = d.asset.name; }
    if (d && d.overview) { renderSocialStudio(d.overview); }
    setSocialStatus("Voiceover attached to Audio Track.");
  });
  on("reel-sc-media", "change", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].media_file = e.target.value || ""; renderReelTimeline(); renderReelMonitorAt(reelPlayhead); } });
  on("reel-sc-dur", "change", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].duration = Math.max(0.5, Math.min(30, Number(e.target.value || 4))); renderReelTimeline(); renderReelMonitorAt(reelPlayhead); } });
  on("reel-sc-trim", "change", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].trim_start = Math.max(0, Number(e.target.value || 0)); renderReelMonitorAt(reelPlayhead); } });
  on("reel-sc-cap", "input", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].caption = e.target.value; renderReelTimeline(); renderReelMonitorAt(reelPlayhead); } });
  on("reel-sc-spoken", "input", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].spoken_line = e.target.value; renderReelMonitorAt(reelPlayhead); } });
  on("reel-sc-theme", "change", function (e) { if (reelScenes[reelActiveIdx]) { reelScenes[reelActiveIdx].theme = e.target.value || "obsidian"; renderReelMonitorAt(reelPlayhead); } });
  on("reel-cap-style", "change", function (e) { reelCapStyle = e.target.value || "glass_pill"; renderReelMonitorAt(reelPlayhead); });
  on("reel-cap-pos", "change", function (e) { reelCapPos = e.target.value || "bottom"; renderReelMonitorAt(reelPlayhead); });
  on("reel-burn-cap", "change", function (e) { reelBurnCaps = Boolean(e.target.checked); });
  on("reel-mute-clips", "change", function (e) { reelMuteClips = Boolean(e.target.checked); renderReelMonitorAt(reelPlayhead); });
  on("reel-audio-sel", "change", function (e) { reelAudioFile = e.target.value || ""; stopReelPlayback(); renderReelTimeline(); });
  on("reel-audio-vol", "input", function (e) { reelAudioVol = Number(e.target.value || 1); const a = document.getElementById("reel-audio-el"); if (a) { a.volume = Math.min(1, Math.max(0, reelAudioVol)); } renderReelTimeline(); });
  on("reel-add-scene-btn", "click", function () { if (reelScenes.length >= 24) { return; } reelScenes.splice(reelActiveIdx + 1, 0, { caption: "Scene " + (reelScenes.length + 1), spoken_line: "", media_file: "", duration: 4.0, trim_start: 0, motion: "zoom_in", theme: "obsidian" }); jumpToReelScene(reelActiveIdx + 1); });
  on("reel-dup-scene-btn", "click", function () { if (reelScenes.length >= 24 || !reelScenes[reelActiveIdx]) { return; } reelScenes.splice(reelActiveIdx + 1, 0, Object.assign({}, reelScenes[reelActiveIdx])); jumpToReelScene(reelActiveIdx + 1); });
  on("reel-sc-split", "click", function () {
    if (reelScenes.length >= 24 || !reelScenes[reelActiveIdx]) { return; }
    const cur = reelScenes[reelActiveIdx], half = Math.max(0.5, Math.round((Number(cur.duration || 4) / 2) * 10) / 10);
    cur.duration = half;
    reelScenes.splice(reelActiveIdx + 1, 0, Object.assign({}, cur, { trim_start: Number(cur.trim_start || 0) + half }));
    jumpToReelScene(reelActiveIdx + 1);
  });
  on("reel-sc-left", "click", function () { if (reelActiveIdx <= 0) { return; } const x = reelScenes.splice(reelActiveIdx, 1)[0]; reelScenes.splice(reelActiveIdx - 1, 0, x); jumpToReelScene(reelActiveIdx - 1); });
  on("reel-sc-right", "click", function () { if (reelActiveIdx >= reelScenes.length - 1) { return; } const x = reelScenes.splice(reelActiveIdx, 1)[0]; reelScenes.splice(reelActiveIdx + 1, 0, x); jumpToReelScene(reelActiveIdx + 1); });
  on("reel-sc-del", "click", function () { if (reelScenes.length <= 1) { return; } reelScenes.splice(reelActiveIdx, 1); jumpToReelScene(Math.max(0, reelActiveIdx - 1)); });
  on("reel-save-beats-btn", "click", async function () {
    if (!reelPostId || !reelScenes.length) { return; }
    let curT = 0;
    const beats = reelScenes.map(function (s) { const st = fmtReelTime(curT); curT += Number(s.duration || 4); return { timecode: st + "–" + fmtReelTime(curT), visual_cue: s.media_file || s.theme || "card", spoken_line: (s.spoken_line || "").slice(0, 400), caption: (s.caption || "").slice(0, 160) }; });
    const r = await fetch("/api/social/posts/" + encodeURIComponent(reelPostId), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ reel_beats: beats }) });
    if (r.ok) { setSocialStatus("Reel script beats saved to draft."); }
  });
  on("reel-rendered-close", "click", function () { const b = document.getElementById("reel-rendered-box"); if (b) { b.hidden = true; } });
}
"""
