"""Pinpoint touch fields, shared by the backdrop and theme preview."""

AMBIENT_TOUCH_SCRIPT = r"""
const AMBIENT_TAU = Math.PI * 2;
const AMBIENT_FIELD_CONFIG = {
  embers: [55, 0.18, 8, 0.24, 0.19],
  starfield: [75, 0.19, -26, 0.55, 0.09], crosshairs: [0, 0.14, -8, 0, 0.06],
  ripples: [150, 0.18, 8, 0.04, 0.04], equalizer: [144, 0.17, 5, 0.12, 0.14],
  scanlines: [74, 0.19, 24, 0.16, 0.46],
};

function ambientNoise(index, seed) {
  const n = Math.sin((index + 1) * 127.1 + seed * 311.7) * 43758.5453;
  return n - Math.floor(n);
}
function buildAmbientPoints(scene) {
  const { width: w, height: h, compact, touch } = scene;
  const isMatrix = touch === "stitch_dots";
  const config = AMBIENT_FIELD_CONFIG[touch];
  if (!isMatrix && !config) { return []; }
  const count = config?.[0];
  if (count) {
    return Array.from({ length: compact ? Math.ceil(count / 2) : count }, (_, i) => [
      ambientNoise(i, 1), ambientNoise(i, 2), ambientNoise(i, 3),
    ]);
  }
  const points = [], gap = isMatrix ? 22 : 28;
  for (let row = 0, y = (h % gap) / 2; y < h; y += gap, row++) {
    const stagger = !isMatrix && row % 2 ? gap / 2 : 0;
    for (let x = (w % gap) / 2 + stagger; x < w; x += gap) {
      points.push(isMatrix ? { originX: x, originY: y, x, y, depth: 0 } : [x, y, 0.5]);
    }
  }
  return points;
}
function paintCodexMatrix(scene, dt) {
  const { surfaceContext: ctx, palette, signal, points, compact } = scene;
  const { smoothPointer: pointer, pointerStrength, tapOrigin, tapAge } = signal;
  const sigma = compact ? 62 : 96, cutoff = (sigma * 3) ** 2, spread = 2 * sigma * sigma;
  const baseAlpha = palette.isDark ? 0.22 : 0.16, baseRadius = 0.95;
  const strength = dt && pointerStrength > 0.004 ? pointerStrength : 0;
  const tap = dt ? Math.max(0, 1 - tapAge / 0.48) : 0;
  const ease = dt ? 1 - Math.exp(-4.6 * dt) : 1;
  const displaced = [];
  ctx.beginPath();
  for (const dot of points) {
    const { originX, originY } = dot;
    let x = originX, y = originY, depth = 0;
    if (strength) {
      const dx = originX - pointer.x, dy = originY - pointer.y, distance = dx * dx + dy * dy;
      if (distance < cutoff) {
        depth = Math.exp(-distance / spread) * strength;
        x += dx * depth * 24 / 96;
        y += dy * depth * 24 / 96;
      }
    }
    if (tap) {
      const dx = originX - tapOrigin.x, dy = originY - tapOrigin.y;
      const distance = dx * dx + dy * dy;
      if (distance < cutoff) {
        const push = Math.exp(-distance / spread) * tap * 0.14;
        x += dx * push;
        y += dy * push;
      }
    }
    dot.x += (x - dot.x) * ease;
    dot.y += (y - dot.y) * ease;
    dot.depth += (depth - dot.depth) * ease;
    if (dot.depth > 0.004) { displaced.push(dot); }
    else {
      ctx.moveTo(dot.x + baseRadius, dot.y);
      ctx.arc(dot.x, dot.y, baseRadius, 0, AMBIENT_TAU);
    }
  }
  ctx.fillStyle = "rgba(" + palette.dotRgb + "," + baseAlpha + ")";
  ctx.fill();
  for (const { x, y, depth } of displaced) {
    const alpha = baseAlpha * Math.max(0.08, 1 - depth * 0.88);
    const radius = Math.max(0.45, baseRadius * (1 - depth * 0.44));
    ctx.fillStyle = "rgba(" + palette.dotRgb + "," + alpha.toFixed(3) + ")";
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, AMBIENT_TAU);
    ctx.fill();
  }
}
function positionAmbientPoint(scene, i, a, b, depth) {
  const { width: w, height: h, clock: t, touch, points } = scene;
  const twinkle = Math.sin(t * (0.9 + depth) + i * 2.34);
  if (touch === "embers") {
    const life = (b + t * (0.045 + depth * 0.045)) % 1;
    return [a * w + 12 * Math.sin(life * 5 + i), h * (1 - life), twinkle * 0.28 * Math.sin(life * Math.PI)];
  }
  if (touch === "starfield") {
    return [w * ((a + 1 + t * (0.002 + depth * 0.004)) % 1), b * h + Math.sin(t * 0.4 + i) * 7, twinkle * 0.32];
  }
  if (touch === "crosshairs") {
    const sweep = h * (0.5 + 0.47 * Math.sin(t * 0.24));
    return [a, b, Math.max(0, 1 - Math.abs(b - sweep) / 58) * 0.38];
  }
  if (touch === "ripples") {
    const angle = i * 2.3999632297 + Math.sin(t * 0.19) * 0.10;
    const radius = Math.sqrt((i + 0.5) / points.length) * (0.86 + 0.055 * Math.sin(t * 1.3 - i * 0.037));
    return [w * (0.5 + Math.cos(angle) * radius * 0.49), h * (0.5 + Math.sin(angle) * radius * 0.51), twinkle * 0.22];
  }
  if (touch === "equalizer") {
    const strings = 6, row = i % strings, count = Math.ceil(points.length / strings);
    const u = (Math.floor(i / strings) / count + 1 + t * (0.009 + row * 0.002)) % 1;
    const bend = Math.sin(u * 6.7 + t * 0.64 + row * 0.53) * (0.031 + row * 0.005);
    return [u * w, (0.24 + row * 0.102 + bend) * h + (b - 0.5) * 9, twinkle * 0.23];
  }
  return [w * ((a + t * (0.007 + depth * 0.012)) % 1), h * ((b + t * (0.020 + depth * 0.023)) % 1), twinkle * 0.29];
}
function paintAmbientTouch(scene, dt) {
  const { surfaceContext: ctx, width: w, height: h, dpr, palette, touch, signal, clock: t, points } = scene;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (touch === "stitch_dots") { paintCodexMatrix(scene, dt); return; }
  const [_, baseAlpha, repel, twist, drag] = AMBIENT_FIELD_CONFIG[touch];
  const { smoothPointer: pointer, pointerStrength, pointerVx, pointerVy, tapOrigin, tapAge } = signal;
  const nearRange = scene.compact ? 77 : 138, pingWidth = touch === "crosshairs" ? 17 : 27;
  const pingRadius = Math.min(w, h) * (0.05 + tapAge * 0.68);
  const pingLife = Math.max(0, 1 - tapAge / 1.6);
  ctx.beginPath();
  const highlights = [];
  for (let i = 0; i < points.length; i++) {
    const [a, b, depth] = points[i];
    let [x, y, shimmer] = positionAmbientPoint(scene, i, a, b, depth);
    const dx = x - pointer.x, dy = y - pointer.y;
    const distance = Math.hypot(dx, dy);
    const near = Math.max(0, 1 - distance / nearRange) ** 1.7 * pointerStrength;
    const ping = pingLife ? Math.max(0, 1 - Math.abs(Math.hypot(x - tapOrigin.x, y - tapOrigin.y) - pingRadius) / pingWidth) * pingLife : 0;
    if (near) {
      const inv = 1 / Math.max(12, distance);
      x += near * ((dx * repel - dy * twist * 42) * inv + pointerVx * drag);
      y += near * ((dy * repel + dx * twist * 42) * inv + pointerVy * drag);
      if (touch === "embers") { y -= near * 35; }
      if (touch === "equalizer") { y += near * (Math.sign(dy) * 14 + Math.sin(t * 15 + i * 0.54) * 8); }
    }
    if (ping) { y -= ping * (touch === "ripples" ? 17 : 5); }
    const radius = Math.max(0.4, Math.min(1.2, 0.51 + depth * 0.35 + shimmer * 0.36 + (near + ping) * 0.28));
    if (near > 0.03 || ping > 0.03 || shimmer > 0.15) {
      highlights.push([x, y, radius, near, ping, shimmer, depth]);
    } else {
      ctx.moveTo(x + radius, y);
      ctx.arc(x, y, radius, 0, AMBIENT_TAU);
    }
  }
  ctx.fillStyle = "rgba(" + palette.dotRgb + "," + (palette.isDark ? baseAlpha : baseAlpha * 0.88) + ")";
  ctx.fill();
  for (const [x, y, radius, near, ping, shimmer, depth] of highlights) {
    const light = Math.min(0.83, near * 0.7 + ping * 0.63);
    const color = palette.isDark && (near > 0.45 || ping > 0.45) ? palette.core : depth > 0.64 ? palette.glow : palette.accent;
    ctx.fillStyle = rgbaStr(color, baseAlpha + Math.max(0, shimmer * 0.25) + light);
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, AMBIENT_TAU);
    ctx.fill();
  }
}
"""
