"""Client controller for Interactive Visual Carousel Designer (4:5 / 1:1 / 16:9 Live Slide Studio)."""

SOCIAL_CAROUSEL_SCRIPT: str = r"""
let carSlides = [], carActiveIdx = 0, carTheme = "obsidian", carDirty = false;

function slidesFromPost(post) {
  if (!post) { return [{ heading: "Headline Slide", body: "Write or atomize a draft to start designing your visual carousel.", footer_tag: "REALM Studio" }]; }
  if (Array.isArray(post.carousel_slides) && post.carousel_slides.length) {
    return post.carousel_slides.map(function (s) { return { heading: s.heading || "", body: s.body || "", footer_tag: s.footer_tag || "" }; });
  }
  const paras = String(post.content || "").split(/\n\n+/).map(function (p) { return p.trim(); }).filter(Boolean).slice(0, 6);
  if (!paras.length) { return [{ heading: post.title || "Slide 1", body: "", footer_tag: "1/1" }]; }
  return paras.map(function (p, i) { return { heading: i === 0 ? post.title : ("Key Point " + i), body: p.slice(0, 360), footer_tag: (i + 1) + "/" + paras.length }; });
}

function loadPostIntoCarousel(post) {
  carSlides = slidesFromPost(post);
  carActiveIdx = 0; carDirty = false;
  renderCarouselDesigner();
}

function renderCarouselDesigner() {
  if (!carSlides.length) { carSlides = [{ heading: "New Slide", body: "", footer_tag: "" }]; }
  carActiveIdx = Math.max(0, Math.min(carActiveIdx, carSlides.length - 1));
  const sl = carSlides[carActiveIdx], bv = (socialOverview && socialOverview.brand_voice) || {};
  const cv = document.getElementById("car-canvas"), preset = (document.getElementById("soc-gfx-preset") || {}).value || "quote_4x5";
  if (cv) { cv.className = "car-canvas is-th-" + carTheme + (preset === "square_1x1" ? " is-sq" : (preset === "thumb_16x9" ? " is-wide" : "")); }
  const setT = function (id, v) { const el = document.getElementById(id); if (el) { el.textContent = v; } };
  setT("car-cv-brand", (bv.brand_name || "REALM STUDIO").toUpperCase());
  setT("car-cv-num", String(carActiveIdx + 1).padStart(2, "0") + " / " + String(carSlides.length).padStart(2, "0"));
  setT("car-cv-head", sl.heading || "Untitled Slide");
  setT("car-cv-body", sl.body || "");
  setT("car-cv-foot", sl.footer_tag || bv.brand_name || "Swipe →");
  setT("car-nav-lbl", "Slide " + (carActiveIdx + 1) + " of " + carSlides.length);
  const dn = document.getElementById("car-dirty-note");
  if (dn) { dn.textContent = carDirty ? "Unsaved edits — click Save Slides before PDF export" : "Slides synced with draft"; }
  const setV = function (id, v) { const el = document.getElementById(id); if (el && document.activeElement !== el) { el.value = v || ""; } };
  setV("car-ed-head", sl.heading); setV("car-ed-body", sl.body); setV("car-ed-foot", sl.footer_tag);
  const strip = document.getElementById("soc-slide-preview");
  if (strip) {
    strip.innerHTML = carSlides.map(function (s, idx) {
      return "<button type='button' data-car-idx='" + idx + "' class='car-thumb" + (idx === carActiveIdx ? " is-active" : "") + "'>"
        + "<span class='car-thumb-n'>Slide " + (idx + 1) + "</span><span class='car-thumb-t'>" + escapeHtml(s.heading || "Untitled") + "</span></button>";
    }).join("");
    strip.querySelectorAll("[data-car-idx]").forEach(function (b) {
      b.addEventListener("click", function () { carActiveIdx = Number(b.getAttribute("data-car-idx") || 0); renderCarouselDesigner(); });
    });
  }
}

async function saveCarouselSlides() {
  if (!socialSelectedMediaPost || !carSlides.length) { return; }
  const clean = carSlides.map(function (s, i) { return { heading: (s.heading || ("Slide " + (i + 1))).slice(0, 120), body: (s.body || "").slice(0, 500), footer_tag: (s.footer_tag || "").slice(0, 60) }; });
  const r = await fetch("/api/social/posts/" + encodeURIComponent(socialSelectedMediaPost), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ carousel_slides: clean }) });
  const d = await safeJson(r);
  if (r.ok && d && d.overview) { carDirty = false; renderSocialStudio(d.overview); setSocialStatus("Carousel slides saved."); }
}

function bindSocialCarouselUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const on = function (id, ev, fn) { const el = document.getElementById(id); if (el) { el.addEventListener(ev, fn); } };
  on("car-prev-btn", "click", function () { if (carActiveIdx > 0) { carActiveIdx--; renderCarouselDesigner(); } });
  on("car-next-btn", "click", function () { if (carActiveIdx < carSlides.length - 1) { carActiveIdx++; renderCarouselDesigner(); } });
  on("car-add-slide-btn", "click", function () { if (carSlides.length >= 12) { return; } carSlides.splice(carActiveIdx + 1, 0, { heading: "New Slide " + (carSlides.length + 1), body: "", footer_tag: "" }); carActiveIdx++; carDirty = true; renderCarouselDesigner(); });
  on("car-dup-slide-btn", "click", function () { if (carSlides.length >= 12 || !carSlides[carActiveIdx]) { return; } carSlides.splice(carActiveIdx + 1, 0, Object.assign({}, carSlides[carActiveIdx])); carActiveIdx++; carDirty = true; renderCarouselDesigner(); });
  on("car-mv-left-btn", "click", function () { if (carActiveIdx <= 0) { return; } const x = carSlides.splice(carActiveIdx, 1)[0]; carSlides.splice(--carActiveIdx, 0, x); carDirty = true; renderCarouselDesigner(); });
  on("car-mv-right-btn", "click", function () { if (carActiveIdx >= carSlides.length - 1) { return; } const x = carSlides.splice(carActiveIdx, 1)[0]; carSlides.splice(++carActiveIdx, 0, x); carDirty = true; renderCarouselDesigner(); });
  on("car-del-slide-btn", "click", function () { if (carSlides.length <= 1) { return; } carSlides.splice(carActiveIdx, 1); carActiveIdx = Math.max(0, carActiveIdx - 1); carDirty = true; renderCarouselDesigner(); });
  on("car-ed-head", "input", function (e) { if (carSlides[carActiveIdx]) { carSlides[carActiveIdx].heading = e.target.value; carDirty = true; renderCarouselDesigner(); } });
  on("car-ed-body", "input", function (e) { if (carSlides[carActiveIdx]) { carSlides[carActiveIdx].body = e.target.value; carDirty = true; renderCarouselDesigner(); } });
  on("car-ed-foot", "input", function (e) { if (carSlides[carActiveIdx]) { carSlides[carActiveIdx].footer_tag = e.target.value; carDirty = true; renderCarouselDesigner(); } });
  on("car-theme-sel", "change", function (e) { carTheme = e.target.value || "obsidian"; renderCarouselDesigner(); });
  on("soc-gfx-preset", "change", renderCarouselDesigner);
  on("car-save-slides-btn", "click", saveCarouselSlides);
  on("car-open-reels-btn", "click", function () {
    if (typeof reelPostId !== "undefined") { reelPostId = socialSelectedMediaPost; }
    const p = ((socialOverview && socialOverview.posts) || []).find(function (x) { return x.id === socialSelectedMediaPost; });
    if (typeof scenesFromPost === "function") { reelScenes = scenesFromPost(p); reelActiveIdx = 0; reelPlayhead = 0; }
    if (socialOverview && typeof syncReelsAndCarousel === "function") { syncReelsAndCarousel(socialOverview); }
    setSocialTab("reels");
  });
}
"""
