"""Scheduling, shared pointer input and media state for ambient canvases."""

AMBIENT_SCRIPT = r"""
let ambientEnabled = true, ambientPausedByGraph = false, ambientHiddenByBrowser = false, ambientDimmed = false;
let ambientScene = null, ambientPreview = null, ambientRaf = null, ambientLastTs = 0;
const ambientFrameMs = 1000 / 24;
const reducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
let ambientAudioCtx = null, ambientAudioSrc = null, ambientAnalyser = null, ambientAudioData = null, ambientVoiceLevel = 0, ambientVoiceActive = false;

function unlockAmbientAudio() {
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { return; }
    if (!ambientAudioCtx) { ambientAudioCtx = new AC(); }
    if (ambientAudioCtx.state === "suspended") { ambientAudioCtx.resume().catch(function () {}); }
  } catch (_e) {}
}
function connectAmbientAudio(audioEl) {
  disconnectAmbientAudio();
  const stage = ambientStageEl();
  ambientVoiceActive = Boolean(audioEl);
  if (stage) { stage.classList.toggle("is-speaking", ambientVoiceActive); }
  if (!audioEl || (typeof prefersReducedMotion === "function" ? prefersReducedMotion() : reducedMotionQuery.matches)) { return; }
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) { return; }
    if (!ambientAudioCtx) { ambientAudioCtx = new AC(); }
    if (ambientAudioCtx.state === "suspended") { ambientAudioCtx.resume().catch(function () {}); }
    if (ambientAudioCtx.state !== "running") { return; }
    const src = ambientAudioCtx.createMediaElementSource(audioEl);
    const analyser = ambientAudioCtx.createAnalyser();
    analyser.fftSize = 256; analyser.smoothingTimeConstant = 0.82;
    src.connect(analyser); analyser.connect(ambientAudioCtx.destination);
    ambientAudioSrc = src;
    ambientAnalyser = analyser;
    ambientAudioData = new Uint8Array(analyser.frequencyBinCount);
    if (ambientShouldAnimate() && !ambientRaf) { startAmbientLoop(); }
  } catch (_e) { ambientAudioSrc = null; ambientAnalyser = null; }
}
function disconnectAmbientAudio() {
  ambientVoiceActive = false;
  if (ambientAudioSrc) { try { ambientAudioSrc.disconnect(); } catch (_e) {} ambientAudioSrc = null; }
  if (ambientAnalyser) { try { ambientAnalyser.disconnect(); } catch (_e) {} ambientAnalyser = null; }
  ambientAudioData = null;
  const stage = ambientStageEl();
  if (stage) { stage.classList.remove("is-speaking"); }
}
function sampleVoiceEnergy(dt) {
  let target = 0;
  if (ambientVoiceActive && ambientAnalyser && ambientAudioData) {
    ambientAnalyser.getByteFrequencyData(ambientAudioData);
    let sum = 0;
    for (let i = 2; i < 28 && i < ambientAudioData.length; i++) { sum += ambientAudioData[i]; }
    const avg = sum / 26;
    target = Math.min(1, Math.pow(avg / 108, 0.85));
  }
  const rate = target > ambientVoiceLevel ? 10.5 : 4.8;
  ambientVoiceLevel += (target - ambientVoiceLevel) * (1 - Math.exp(-rate * Math.max(0.001, dt)));
  if (ambientVoiceLevel < 0.002 && !ambientVoiceActive) { ambientVoiceLevel = 0; }
  return ambientVoiceLevel;
}

function parseHexRgb(hex, fallback) {
  const clean = /^#[0-9a-f]{6}$/i.test(hex || "") ? hex : fallback;
  return [parseInt(clean.slice(1, 3), 16), parseInt(clean.slice(3, 5), 16), parseInt(clean.slice(5, 7), 16)];
}
function rgbaStr(rgb, a) {
  return "rgba(" + rgb[0] + "," + rgb[1] + "," + rgb[2] + "," + Math.max(0, Math.min(1, a)).toFixed(3) + ")";
}
function mixRgb(a, b, t) {
  return [Math.round(a[0] + (b[0] - a[0]) * t), Math.round(a[1] + (b[1] - a[1]) * t), Math.round(a[2] + (b[2] - a[2]) * t)];
}
function computeAmbientPalette(colors) {
  const styles = getComputedStyle(document.documentElement);
  const accent = parseHexRgb(colors?.accent || styles.getPropertyValue("--accent-seed").trim(), "#4BB8E8");
  const glow = parseHexRgb(colors?.glow || styles.getPropertyValue("--accent-glow").trim(), "#6366F1");
  const meta = document.querySelector('meta[name="color-scheme"]');
  const mode = meta ? meta.content : "light dark";
  const isDark = mode === "dark" || (mode !== "light" && systemDarkQuery.matches);
  const core = mixRgb(accent, [255, 255, 255], isDark ? 0.42 : 0.25);
  return {
    accent: accent, glow: glow, core: core, isDark: isDark,
    dotRgb: isDark ? "238,242,248" : "15,23,42"
  };
}
function ambientStageEl() { return document.getElementById("ambient-stage"); }
function getAmbientPalette() { return ambientScene?.palette || computeAmbientPalette(); }
function createAmbientScene(root, aura, surface, compact) {
  const signal = {
    pointer: { x: 0, y: 0 }, smoothPointer: { x: 0, y: 0 }, pointerStrength: 0,
    pointerVx: 0, pointerVy: 0, targetVx: 0, targetVy: 0, tapOrigin: { x: 0, y: 0 },
    tapAge: 3, active: false, lastMove: 0,
  };
  return { root, aura, surface, compact, signal, width: 0, height: 0, dpr: 1, points: [],
    clock: 4.2, atmosphere: "none", touch: "none", palette: computeAmbientPalette(),
    auraContext: aura.getContext("2d"), surfaceContext: surface.getContext("2d"), needsPaint: true };
}
function stopAmbientPointer(signal) {
  signal.active = false;
  signal.lastMove = 0;
}
function bindAmbientPointer(scene, target, controller) {
  const { signal, compact, root } = scene;
  const options = { passive: true, signal: controller?.signal };
  function move(event, tap) {
    if (!compact && ambientPreview) { return; }
    const rect = compact ? root.getBoundingClientRect() : { left: 0, top: 0 };
    const x = event.clientX - rect.left, y = event.clientY - rect.top;
    const now = performance.now(), elapsed = now - signal.lastMove;
    if (!signal.active && signal.pointerStrength < 0.02) { signal.smoothPointer = { x, y }; }
    if (signal.lastMove && elapsed < 150) {
      const scale = 40 / Math.max(elapsed, 8);
      signal.targetVx = Math.max(-90, Math.min(90, (x - signal.pointer.x) * scale));
      signal.targetVy = Math.max(-90, Math.min(90, (y - signal.pointer.y) * scale));
    }
    signal.pointer = { x, y };
    signal.lastMove = now;
    signal.active = true;
    if (tap) { signal.tapOrigin = { x, y }; signal.tapAge = 0; }
  }
  const stop = () => stopAmbientPointer(signal);
  target.addEventListener("pointermove", event => move(event, false), options);
  target.addEventListener("pointerdown", event => move(event, true), options);
  target.addEventListener("pointerup", event => { if (event.pointerType !== "mouse") { stop(); } }, options);
  target.addEventListener("pointercancel", stop, options);
  (compact ? root : document.documentElement).addEventListener("pointerleave", stop, options);
  window.addEventListener("blur", stop, options);
}
function updateAmbientSignal(signal, dt) {
  const follow = 1 - Math.exp(-10 * dt), settle = Math.exp(-8 * dt);
  signal.smoothPointer.x += (signal.pointer.x - signal.smoothPointer.x) * follow;
  signal.smoothPointer.y += (signal.pointer.y - signal.smoothPointer.y) * follow;
  signal.pointerStrength += ((signal.active ? 1 : 0) - signal.pointerStrength) * (1 - Math.exp(-4.3 * dt));
  signal.pointerVx += (signal.targetVx - signal.pointerVx) * follow;
  signal.pointerVy += (signal.targetVy - signal.pointerVy) * follow;
  signal.targetVx *= settle;
  signal.targetVy *= settle;
  signal.tapAge = Math.min(3, signal.tapAge + dt);
}
function updateSolarPointer(signal, dt) {
  const pointer = signal.solarPointer ??= { ...signal.smoothPointer, strength: 0 };
  if (pointer.strength < 0.01) { Object.assign(pointer, signal.smoothPointer); }
  const ease = 1 - Math.exp(-5.6 * dt);
  pointer.x += (signal.smoothPointer.x - pointer.x) * ease;
  pointer.y += (signal.smoothPointer.y - pointer.y) * ease;
  pointer.strength += (signal.pointerStrength - pointer.strength) * ease;
}
function resizeAmbientScene(scene) {
  const { root, aura, surface } = scene;
  const w = root.clientWidth, h = root.clientHeight;
  if (!w || !h) { return false; }
  const changed = scene.width !== w || scene.height !== h;
  scene.width = w;
  scene.height = h;
  if (scene.atmosphere !== "none") {
    const scale = Math.min(420 / Math.max(w, h), 1);
    sizeAmbientCanvas(aura, w * scale, h * scale);
  }
  if (scene.touch !== "none") {
    scene.dpr = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(4200000 / (w * h)));
    sizeAmbientCanvas(surface, Math.ceil(w * scene.dpr), Math.ceil(h * scene.dpr));
    if (changed || !scene.points.length) { scene.points = buildAmbientPoints(scene); }
  }
  return true;
}
function sizeAmbientCanvas(canvas, width, height) {
  const w = Math.max(1, Math.round(width)), h = Math.max(1, Math.round(height));
  if (canvas.width !== w) { canvas.width = w; }
  if (canvas.height !== h) { canvas.height = h; }
}
function setAmbientSceneTheme(scene, theme, colors) {
  if (!scene) { return; }
  const atmosphere = theme.atmosphere_effect, touch = theme.surface_effect;
  if (scene.touch !== touch) { scene.points = []; }
  scene.atmosphere = atmosphere;
  scene.touch = touch;
  if (atmosphere !== "halo" && touch !== "ripples") { delete scene.signal.solarPointer; }
  scene.aura.hidden = atmosphere === "none";
  scene.surface.hidden = touch === "none";
  if (scene.aura.hidden) { sizeAmbientCanvas(scene.aura, 1, 1); }
  if (scene.surface.hidden) { sizeAmbientCanvas(scene.surface, 1, 1); }
  scene.palette = computeAmbientPalette(colors);
  scene.needsPaint = true;
}
function ambientSceneHasEffects(scene) {
  return Boolean(scene && (scene.atmosphere !== "none" || scene.touch !== "none"));
}
function drawAmbientScene(scene, dt) {
  if (!resizeAmbientScene(scene)) { return; }
  const voice = !scene.compact && dt ? sampleVoiceEnergy(dt) : 0;
  if (dt) {
    updateAmbientSignal(scene.signal, dt);
    if (scene.atmosphere === "halo" || scene.touch === "ripples") { updateSolarPointer(scene.signal, dt); }
    scene.clock += dt * (1 + voice * 0.45);
  }
  if (scene.atmosphere !== "none" && scene.auraContext) { paintAmbientAura(scene, voice); }
  if (scene.touch !== "none" && scene.surfaceContext) { paintAmbientTouch(scene, dt); }
  scene.needsPaint = false;
}
function visibleAmbientScene() {
  if (document.hidden) { return null; }
  if (ambientPreview) { return ambientPreview.visible ? ambientPreview.scene : null; }
  const classes = document.documentElement.classList;
  if (classes.contains("is-restoring-workspace") || classes.contains("is-main-live-voice")) { return null; }
  return ambientEnabled && !ambientPausedByGraph && !ambientHiddenByBrowser ? ambientScene : null;
}
function ambientShouldAnimate() {
  const reduced = typeof prefersReducedMotion === "function" ? prefersReducedMotion() : reducedMotionQuery.matches;
  const scene = visibleAmbientScene();
  return !reduced && ambientSceneHasEffects(scene) && (scene.compact || !ambientDimmed);
}
function ambientLoop(ts) {
  if (!ambientShouldAnimate()) { stopAmbientDots(); return; }
  if (!ambientLastTs) { ambientLastTs = ts - ambientFrameMs; }
  const elapsed = ts - ambientLastTs;
  if (elapsed >= ambientFrameMs - 1) {
    const step = ambientFrameMs * Math.max(1, Math.floor((elapsed + 1) / ambientFrameMs));
    ambientLastTs += step;
    drawAmbientScene(visibleAmbientScene(), Math.min(0.085, step / 1000));
  }
  ambientRaf = requestAnimationFrame(ambientLoop);
}
function stopAmbientDots() {
  if (ambientRaf !== null) { cancelAnimationFrame(ambientRaf); ambientRaf = null; }
  ambientLastTs = 0;
}
function startAmbientLoop() {
  if (ambientShouldAnimate() && ambientRaf === null) { ambientRaf = requestAnimationFrame(ambientLoop); }
}
function syncAmbientMotion() {
  if (ambientShouldAnimate()) { startAmbientLoop(); return; }
  stopAmbientDots();
  const scene = visibleAmbientScene();
  if (ambientSceneHasEffects(scene) && scene.needsPaint) { drawAmbientScene(scene, 0); }
}
function refreshAmbientPalette() {
  const theme = activeAppearanceTheme(), prefs = workspaceConfig || {};
  setAmbientSceneTheme(ambientScene, {
    atmosphere_effect: prefs.atmosphere_override || theme.atmosphere_effect,
    surface_effect: prefs.surface_override || theme.surface_effect,
  });
  syncAmbientLayerControls(theme);
  syncAmbientMotion();
}
function setAmbientEffects(enabled, persistLocal) {
  ambientEnabled = enabled !== false;
  ambientStageEl()?.classList.toggle("is-off", !ambientEnabled || ambientPausedByGraph);
  for (const id of ["theme-ambient-toggle", "onboarding-ambient-toggle"]) {
    const chk = document.getElementById(id); if (chk) { chk.checked = ambientEnabled; }
  }
  if (persistLocal !== false) { safeStorageSet("realm_ambient_effects", ambientEnabled ? "1" : "0"); }
  syncAmbientLayerControls(activeAppearanceTheme());
  syncAmbientMotion();
}
function setAmbientDimmed(dimmed) {
  ambientDimmed = Boolean(dimmed);
  ambientStageEl()?.classList.toggle("is-dimmed", ambientDimmed);
  syncAmbientMotion();
}
function setAmbientGraphPause(paused) {
  ambientPausedByGraph = Boolean(paused);
  ambientStageEl()?.classList.toggle("is-off", !ambientEnabled || ambientPausedByGraph);
  syncAmbientMotion();
}
function showAmbientThemePreview(colors) {
  const root = document.getElementById("theme-library-preview");
  if (!ambientPreview) {
    const scene = createAmbientScene(root, document.getElementById("theme-preview-aura"), document.getElementById("theme-preview-field"), true);
    const controller = new AbortController();
    const observer = new IntersectionObserver(([entry]) => {
      if (ambientPreview?.scene !== scene) { return; }
      ambientPreview.visible = entry.isIntersecting;
      syncAmbientMotion();
    });
    const resize = new ResizeObserver(() => { scene.needsPaint = true; syncAmbientMotion(); });
    ambientPreview = { scene, controller, observer, resize, visible: true };
    observer.observe(root);
    resize.observe(root);
    bindAmbientPointer(scene, root, controller);
    if (ambientScene) { stopAmbientPointer(ambientScene.signal); }
    stopAmbientDots();
  }
  setAmbientSceneTheme(ambientPreview.scene, colors, colors);
  syncAmbientMotion();
}
function closeAmbientThemePreview() {
  if (!ambientPreview) { return; }
  ambientPreview.controller.abort();
  ambientPreview.observer.disconnect();
  ambientPreview.resize.disconnect();
  ambientPreview = null;
  stopAmbientDots();
  syncAmbientMotion();
}
function bindAmbientBackdrop() {
  const stage = ambientStageEl();
  if (!stage || document.documentElement.classList.contains("is-embed")) { ambientEnabled = false; return; }
  ambientScene = createAmbientScene(stage, document.getElementById("ambient-aurora-canvas"), document.getElementById("ambient-dots-canvas"), false);
  bindAmbientPointer(ambientScene, window);
  refreshAmbientPalette();
  setAmbientEffects(safeStorageGet("realm_ambient_effects") !== "0", false);
  const center = document.getElementById("workbench-center-col");
  const resize = new ResizeObserver(() => {
    const rect = center?.getBoundingClientRect(), width = stage.clientWidth;
    ambientScene.solarCenter = rect?.width && width ? (rect.left + rect.width * 0.5) / width : undefined;
    ambientScene.needsPaint = true;
    syncAmbientMotion();
  });
  resize.observe(stage);
  if (center) { resize.observe(center); }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) { stopAmbientPointer(ambientScene.signal); }
    syncAmbientMotion();
  });
  reducedMotionQuery.addEventListener("change", syncAmbientMotion);
  function setSkipped(skipped) { ambientHiddenByBrowser = skipped; syncAmbientMotion(); }
  if ("contentVisibility" in document.documentElement.style) {
    stage.addEventListener("contentvisibilityautostatechange", event => setSkipped(Boolean(event.skipped)));
  } else {
    new IntersectionObserver(([entry]) => setSkipped(!entry.isIntersecting)).observe(stage);
  }
}
"""
