"""Pinpoint touch fields, shared by the backdrop and theme preview."""

AMBIENT_TOUCH_SCRIPT = r"""
const AMBIENT_TAU = Math.PI * 2;
const AMBIENT_FIELD_CONFIG = {
  embers: { count: 136, size: 1.24, opacity: 0.35, repel: 28, spin: 17, drag: 0.24, tapPush: 16, tapLift: -23 },
  starfield: { count: 158, size: 1.27, opacity: 0.32, repel: -30, spin: 48, drag: 0.16, tapPush: -17, tapLift: 0 },
  crosshairs: { count: 0, size: 0.99, opacity: 0.25, repel: 18, spin: 0, drag: 0.11, tapPush: 15, tapLift: 0 },
  ripples: { count: 350, size: 1.30, opacity: 0.35, repel: 30, spin: 0, drag: 0, tapPush: 17, tapLift: -8 },
  equalizer: { count: 210, size: 1.17, opacity: 0.29, repel: 5, spin: 5, drag: 0.13, tapPush: 4, tapLift: -12 },
  scanlines: { count: 124, size: 1.14, opacity: 0.29, repel: 28, spin: 7, drag: 0.59, tapPush: 18, tapLift: 3 },
};

function ambientNoise(index, seed) {
  const n = Math.sin((index + 1) * 127.1 + seed * 311.7) * 43758.5453;
  return n - Math.floor(n);
}
function buildAmbientPoints(scene) {
  const { width: w, height: h, touch } = scene;
  const isMatrix = touch === "stitch_dots";
  const config = AMBIENT_FIELD_CONFIG[touch];
  if (!isMatrix && !config) { return []; }
  const count = config?.count;
  if (count) {
    // Scale sparse patterns with the viewport while keeping work bounded on large displays.
    const density = Math.max(0.52, Math.min(1.5, Math.sqrt(w * h / 1296000)));
    const step = touch === "equalizer" ? 6 : 1;
    const total = Math.round(count * density / step) * step;
    if (touch === "ripples") {
      const columns = Math.max(1, Math.min(total, Math.round(Math.sqrt(total * w / h))));
      const rows = Math.ceil(total / columns);
      return Array.from({ length: columns * rows }, (_, i) => [
        (i % columns + 0.10 + ambientNoise(i, 1) * 0.80) / columns,
        (Math.floor(i / columns) + 0.10 + ambientNoise(i, 2) * 0.80) / rows,
        ambientNoise(i, 3),
      ]);
    }
    return Array.from({ length: total }, (_, i) => [
      ambientNoise(i, 1), ambientNoise(i, 2), ambientNoise(i, 3),
    ]);
  }
  const points = [], gap = isMatrix ? 22 : Math.max(30, Math.ceil(Math.sqrt(w * h / 1750)));
  for (let row = 0, y = (h % gap) / 2; y < h; y += gap, row++) {
    const stagger = !isMatrix && row % 2 ? gap / 2 : 0;
    for (let x = (w % gap) / 2 + stagger; x < w; x += gap) {
      points.push(isMatrix ? { originX: x, originY: y, x, y, depth: 0 } : [x, y, 0.38 + (row % 3) * 0.14]);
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
function positionAmbientPoint(scene, i, a, b, depth, sweep) {
  const { width: w, height: h, clock: t, touch, points } = scene;
  if (touch === "crosshairs") {
    return [a, b, Math.max(0, 1 - Math.abs(b - sweep) / 58) * 0.38];
  }
  const twinkle = Math.sin(t * (0.9 + depth) + i * 2.34);
  if (touch === "embers") {
    const life = (b + t * (0.068 + depth * 0.075)) % 1;
    const climb = life ** 1.52;
    return [a * w + 23 * Math.sin(life * 7 + i) * life, h * (1 - climb * 0.94), twinkle * 0.54];
  }
  if (touch === "starfield") {
    if (i % 5 < 3) {
      const angle = (i % 3) * AMBIENT_TAU / 3 + 4.75 * a + t * (0.08 + depth * 0.05);
      const [x, y] = astralArmPoint(w, h, angle, a);
      return [x + (b - 0.5) * w * 0.125, y + (depth - 0.5) * h * 0.14, twinkle * 0.43];
    }
    return [w * ((a + 1 + t * (0.002 + depth * 0.004)) % 1), b * h + Math.sin(t * 0.4 + i) * 7, twinkle * 0.32];
  }
  if (touch === "ripples") {
    const drift = Math.sin(t * (0.62 + depth * 0.27) + i * 1.7) * (9 + depth * 13);
    const travel = b - t * (0.021 + depth * 0.021);
    // The spark wraps beyond the canvas so the rise is continuous at both edges.
    const y = (h + 24) * (travel - Math.floor(travel)) - 12;
    return [w * a + drift, y, twinkle * 0.31];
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
  const { size, opacity, repel, spin, drag, tapPush, tapLift } = AMBIENT_FIELD_CONFIG[touch];
  const { smoothPointer, pointerStrength, pointerVx, pointerVy, tapOrigin, tapAge } = signal;
  const solar = touch === "ripples", eased = solar ? signal.solarPointer : null, pointer = eased || smoothPointer;
  const nearRange = scene.compact ? 92 : 162, nearArea = nearRange ** 2;
  const pingWidth = scene.compact ? 19 : 30, scale = Math.min(w, h);
  const pingRadius = scale * (solar ? tapAge * 0.22 : 0.04 + tapAge * 0.54);
  const pingLife = dt ? (solar ? solarRippleStrength(tapAge) : Math.max(0, 1 - tapAge / 1.4)) : 0;
  const strength = dt ? (eased?.strength ?? pointerStrength) : 0;
  const sweep = touch === "crosshairs" ? h * (0.5 + 0.47 * Math.sin(t * 0.24)) : 0;
  // Batch the dots by tone. Their colors stay independent of pointer position.
  const ink = palette.isDark ? [238, 242, 248] : [15, 23, 42];
  const alpha = opacity * (palette.isDark ? 1 : 0.85);
  const warmInk = touch === "embers" ? mixRgb(palette.accent, [255, 145, 64], 0.55) : palette.accent;
  const colors = solar ? [
    rgbaStr(mixRgb(ink, palette.accent, 0.61), alpha * 0.84),
    rgbaStr(mixRgb(ink, palette.glow, 0.69), alpha),
    rgbaStr(mixRgb(ink, palette.accent, 0.81), alpha * 1.18),
  ] : [
    rgbaStr(mixRgb(ink, palette.glow, 0.31), alpha * 0.84),
    rgbaStr(mixRgb(ink, warmInk, touch === "embers" && palette.isDark ? 0.53 : 0.22), alpha),
    rgbaStr(mixRgb(ink, warmInk, touch === "embers" && palette.isDark ? 0.39 : 0.11), alpha * 1.18),
  ];
  const paths = colors.map(() => new Path2D());
  for (let i = 0; i < points.length; i++) {
    const [a, b, depth] = points[i];
    let [x, y, shimmer] = positionAmbientPoint(scene, i, a, b, depth, sweep);
    let near = 0;
    if (strength > 0.004) {
      const dx = x - pointer.x, dy = y - pointer.y, distanceSquared = dx * dx + dy * dy;
      if (distanceSquared < nearArea) {
        const distance = Math.sqrt(distanceSquared), inv = 1 / Math.max(12, distance);
        near = (1 - distanceSquared / nearArea) ** 2 * strength;
        const push = solar ? repel * Math.min(1, distance / 55) : repel;
        x += near * ((dx * push - dy * spin) * inv + pointerVx * drag);
        y += near * ((dy * push + dx * spin) * inv + pointerVy * drag);
        if (touch === "embers") { y -= near * 35; }
        if (touch === "equalizer") { y += near * (Math.sign(dy) * 18 + Math.sin(t * 15 + i * 0.54) * 8); }
      }
    }
    if (pingLife) {
      const dx = x - tapOrigin.x, dy = y - tapOrigin.y, distance = Math.hypot(dx, dy);
      const wave = Math.max(0, 1 - Math.abs(distance - pingRadius) / pingWidth) ** 2 * pingLife;
      const push = wave * tapPush / Math.max(12, distance);
      x += dx * push;
      y += dy * push + wave * tapLift;
    }
    const radius = Math.max(0.85, size + (depth - 0.5) * 0.78 + shimmer * 0.44 - near * (solar ? 0.30 : 0.13));
    const path = paths[Math.min(2, Math.floor(depth * 3))];
    path.moveTo(x + radius, y);
    path.arc(x, y, radius, 0, AMBIENT_TAU);
    if (touch === "embers" && depth > 0.65) {
      const tailX = x - pointerVx * near * 0.055, tailY = y + 4 + near * 5, tailRadius = radius * 0.57;
      paths[0].moveTo(tailX + tailRadius, tailY);
      paths[0].arc(tailX, tailY, tailRadius, 0, AMBIENT_TAU);
    }
  }
  for (let i = 0; i < paths.length; i++) {
    ctx.fillStyle = colors[i];
    ctx.fill(paths[i]);
  }
}
"""
