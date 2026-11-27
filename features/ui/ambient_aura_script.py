"""Canvas translations of the seven REALM Studio aura compositions."""

AMBIENT_AURA_SCRIPT = r"""
function strokeAuroraRibbon(ctx, w, h, t, cfg, pal, breeze, voice) {
  const steps = 32, pts = [], vAmp = 1 + voice * 0.52;
  const dx = (cfg.x1 - cfg.x0) * w, dy = (cfg.y1 - cfg.y0) * h;
  const len = Math.hypot(dx, dy) || 1, nx = -dy / len, ny = dx / len;
  for (let i = 0; i <= steps; i++) {
    const u = i / steps;
    const envelope = Math.sin(u * Math.PI);
    const vocalRipple = voice > 0.01 ? Math.sin(u * 12.5 - t * 3.6 + cfg.phase) * voice * 4.6 : 0;
    const wave = (
      (Math.sin(u * cfg.freq1 - t * cfg.speed1 + cfg.phase + breeze) * cfg.amp1
      + Math.sin(u * cfg.freq2 + t * cfg.speed2 + cfg.phase * 1.6) * cfg.amp2
      + Math.cos(u * 2.1 - t * 0.26 + cfg.phase) * cfg.amp3) * vAmp
      + vocalRipple
    ) * (0.35 + 0.65 * envelope);
    pts.push([cfg.x0 * w + dx * u + nx * wave, cfg.y0 * h + dy * u + ny * wave]);
  }
  const shift = 0.5 + 0.24 * Math.sin(t * 0.52 + cfg.phase);
  const breath = Math.min(1.22, (0.84 + 0.16 * Math.sin(t * 0.64 + cfg.phase)) * (1 + voice * 0.34)) * (pal.isDark ? 1 : 0.44);
  const grad = ctx.createLinearGradient(pts[0][0], pts[0][1], pts[steps][0], pts[steps][1]);
  grad.addColorStop(0, rgbaStr(cfg.c0, 0));
  grad.addColorStop(Math.max(0.08, shift - 0.34), rgbaStr(cfg.c0, 0.58 * breath));
  grad.addColorStop(shift, rgbaStr(cfg.c1, 0.84 * breath));
  grad.addColorStop(Math.min(0.92, shift + 0.32), rgbaStr(cfg.c2, 0.54 * breath));
  grad.addColorStop(1, rgbaStr(cfg.c2, 0));

  const trace = function (offset) {
    ctx.beginPath();
    for (let i = 0; i <= steps; i++) {
      const px = pts[i][0] + nx * offset, py = pts[i][1] + ny * offset;
      if (i === 0) { ctx.moveTo(px, py); } else { ctx.lineTo(px, py); }
    }
  };
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  trace(0); ctx.strokeStyle = grad; ctx.lineWidth = cfg.width * (1 + voice * 0.14); ctx.stroke();
  trace(Math.sin(t * 0.45 + cfg.phase) * 3.5); ctx.strokeStyle = grad; ctx.lineWidth = cfg.width * 0.46 * (1 + voice * 0.22); ctx.stroke();
  const coreGrad = ctx.createLinearGradient(pts[0][0], pts[0][1], pts[steps][0], pts[steps][1]);
  coreGrad.addColorStop(0, rgbaStr(pal.core, 0));
  coreGrad.addColorStop(Math.max(0.14, shift - 0.18), rgbaStr(pal.core, Math.min(0.85, 0.34 * breath * (1 + voice * 0.35))));
  coreGrad.addColorStop(Math.min(0.86, shift + 0.14), rgbaStr(pal.core, Math.min(0.95, 0.56 * breath * (1 + voice * 0.42))));
  coreGrad.addColorStop(1, rgbaStr(pal.core, 0));
  trace(Math.cos(t * 0.58 + cfg.phase) * 2.5); ctx.strokeStyle = coreGrad; ctx.lineWidth = cfg.width * 0.18 * (1 + voice * 0.35); ctx.stroke();
}
function paintSupernova(ctx, w, h, t, pal, aim, voice, tapLift) {
  const breeze = (aim.x / w - 0.5) * 0.28 * aim.strength + aim.vx * 0.003;
  const lift = (aim.y / h - 0.5) * 0.08 * aim.strength + tapLift;
  const scale = Math.min(w / 280, h / 170);
  strokeAuroraRibbon(ctx, w, h, t, {
    x0: -0.14, y0: 0.34, x1: 0.78, y1: 1.08 + lift, width: 38 * scale, phase: 0.4,
    freq1: 4.1, speed1: 0.62, amp1: 14, freq2: 7.4, speed2: 0.38, amp2: 6, amp3: 7,
    c0: pal.glow, c1: pal.accent, c2: pal.glow
  }, pal, breeze, voice);
  strokeAuroraRibbon(ctx, w, h, t, {
    x0: 0.04, y0: 1.08, x1: 1.14, y1: 0.40 - lift, width: 34 * scale, phase: 2.3,
    freq1: 3.7, speed1: -0.54, amp1: 13, freq2: 6.8, speed2: 0.42, amp2: 5.5, amp3: 6,
    c0: pal.accent, c1: pal.glow, c2: pal.accent
  }, pal, -breeze * 0.8, voice);
  strokeAuroraRibbon(ctx, w, h, t, {
    x0: -0.10, y0: 0.78, x1: 1.08, y1: 0.66, width: 24 * scale, phase: 4.4,
    freq1: 5.0, speed1: 0.44, amp1: 10, freq2: 8.6, speed2: -0.32, amp2: 4.5, amp3: 5,
    c0: pal.glow, c1: mixRgb(pal.accent, pal.glow, 0.5), c2: pal.accent
  }, pal, breeze * 0.5, voice);
}

function velvetLight(ctx, x, y, rx, ry, angle, core, body, outer, strength) {
  if (strength < 0.002) { return; }
  ctx.save();
  ctx.translate(x, y); ctx.rotate(angle); ctx.scale(Math.max(1, rx), Math.max(1, ry));
  const gradient = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
  gradient.addColorStop(0, rgbaStr(core, strength));
  gradient.addColorStop(0.29, rgbaStr(body, strength * 0.77));
  gradient.addColorStop(0.66, rgbaStr(outer, strength * 0.28));
  gradient.addColorStop(1, rgbaStr(outer, 0));
  ctx.fillStyle = gradient;
  ctx.fillRect(-1, -1, 2, 2);
  ctx.restore();
}

function paintCrimsonForge(ctx, w, h, t, pal, aim, gain, _compact, tap) {
  const d = Math.min(w, h);
  velvetLight(ctx, w * 0.5, h * 1.02, w * 0.88, h * 0.26, 0, pal.core, pal.accent, pal.glow, gain * 0.96);
  const columns = [[0.16, 0, 0.16, 0.34], [0.38, 1.9, 0.13, 0.42], [0.62, 3.7, 0.18, 0.36],
    [0.85, 5.1, 0.14, 0.38], [0.5, 2.8, 0.11, 0.46]];
  columns.forEach(([offset, phase, speed, scale], i) => {
    const rise = 0.5 - 0.5 * Math.cos(t * speed * Math.PI + phase);
    const x = w * (offset + Math.sin(t * 0.5 + phase) * 0.05);
    const lift = Math.max(0, 1 - Math.abs(x - tap.x) / (w * 0.4)) * tap.strength;
    const y = h * (0.96 - rise * 0.68 - lift * 0.1);
    velvetLight(ctx, x + (aim.x - x) * 0.16 * aim.strength + aim.vx * 0.04,
      y + (aim.y - y) * 0.10 * aim.strength, d * scale * 0.62,
      d * scale * (1.25 + 0.38 * Math.sin(rise * Math.PI) + lift * 0.28), Math.sin(t * 0.4 + i) * 0.14,
      i % 2 ? pal.accent : pal.core, i % 2 ? pal.glow : pal.accent, pal.glow, gain * (0.72 - rise * 0.22));
  });
}

function paintAstralVortex(ctx, w, h, t, pal, aim, gain, _compact, tap) {
  const d = Math.min(w, h), cx = w * 0.5 + (aim.x - w * 0.5) * 0.19 * aim.strength;
  const cy = h * 0.29 + (aim.y - h * 0.29) * 0.13 * aim.strength;
  const rotation = t * 0.17 + (aim.x / w - 0.5) * 0.24 * aim.strength + aim.vx * 0.004 + tap.strength * 0.19;
  for (let arm = 0; arm < 3; arm += 1) {
    for (let i = 0; i < 23; i += 1) {
      const u = i / 22, r = d * (0.11 + 0.67 * u);
      const angle = rotation + arm * Math.PI * 2 / 3 + u * (5.1 - tap.strength * 0.28);
      const color = arm === 1 ? pal.glow : pal.accent;
      velvetLight(ctx, cx + r * Math.cos(angle) * 1.28, cy + r * Math.sin(angle) * 0.47,
        d * (0.14 - u * 0.046), d * (0.072 - u * 0.028), angle + Math.PI / 2,
        pal.core, color, pal.glow, gain * (0.26 - 0.14 * u));
    }
  }
}

function paintShadowHunt(ctx, w, h, t, pal, aim, gain, _compact, tap) {
  const d = Math.min(w, h), driftX = w * (0.52 + Math.sin(t * 0.29) * 0.22);
  const driftY = h * (0.66 + Math.cos(t * 0.2) * 0.13);
  const tx = driftX + (aim.x - driftX) * 0.43 * aim.strength + aim.vx * 0.06;
  const ty = driftY + (aim.y - driftY) * 0.22 * aim.strength;
  [w * 0.035, w * 0.965].forEach((sx, arm) => {
    const sy = -h * 0.23, angle = Math.atan2(ty - sy, tx - sx);
    for (let i = 0; i <= 15; i += 1) {
      const u = i / 15, width = d * (0.085 + u * (0.23 + tap.strength * 0.065));
      velvetLight(ctx, sx + (tx - sx) * u, sy + (ty - sy) * u,
        d * 0.24, width, angle, pal.core, arm ? pal.glow : pal.accent, pal.glow, gain * (0.16 + u * 0.12));
    }
  });
}

function paintSolarAegis(ctx, w, h, t, pal, aim, gain, _compact, tap) {
  const breath = Math.sin(t * 0.8), d = Math.min(w, h);
  const x = w * 0.5 + (aim.x - w * 0.5) * 0.055 * aim.strength;
  const y = h * 0.47 + (aim.y - h * 0.47) * 0.07 * aim.strength;
  velvetLight(ctx, x, h * 0.16, d * 0.24, h * 0.74, 0, pal.core, pal.accent, pal.glow, gain * 0.82);
  const swell = tap.strength * 0.075;
  velvetLight(ctx, x, y, d * (0.68 + breath * 0.035 + swell), d * (0.40 + breath * 0.026 + swell),
    0, pal.glow, pal.accent, pal.glow, gain * 0.64);
  velvetLight(ctx, x, y, d * 0.36, d * 0.31, 0, pal.core, pal.glow, pal.accent, gain * (0.48 + breath * 0.08));
}

function paintResonantTide(ctx, w, h, t, pal, aim, gain, _compact, tap) {
  for (let row = 0; row < 3; row += 1) {
    const ridge = new Path2D(), base = h * (0.58 + row * 0.137);
    const pull = Math.max(-h * 0.1, Math.min(h * 0.1, (aim.y - base) * 0.28 + aim.vy * 0.11));
    for (let i = 0; i <= 44; i += 1) {
      const x = w * (i / 44 * 1.2 - 0.1), distance = Math.abs(x - aim.x) / (w * 0.22);
      const strum = Math.exp(-distance * distance) * aim.strength * pull;
      const tapDistance = Math.abs(x - tap.x) / w;
      const ripple = tap.strength && tapDistance < 0.38
        ? (1 - tapDistance / 0.38) * Math.sin((tapDistance - tap.age * 0.43) * 19) * tap.strength : 0;
      const y = base + h * (0.061 * Math.sin(i / 44 * 6.8 - t * 0.67 + row)
        + 0.035 * Math.sin(i / 44 * 11 + t * 0.41 + row * 0.5)
        + ripple * 0.045) + strum;
      if (i) { ridge.lineTo(x, y); } else { ridge.moveTo(x, y); }
    }
    const color = row === 1 ? pal.glow : pal.accent;
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.lineWidth = h * 0.21; ctx.strokeStyle = rgbaStr(color, gain * 0.25); ctx.stroke(ridge);
    ctx.lineWidth = h * 0.085; ctx.strokeStyle = rgbaStr(color, gain * 0.38); ctx.stroke(ridge);
    ctx.lineWidth = h * 0.026; ctx.strokeStyle = rgbaStr(pal.core, gain * 0.46); ctx.stroke(ridge);
  }
}

function paintStockholmEclipse(ctx, w, h, t, pal, aim, gain, compact, tap) {
  const d = Math.min(w, h);
  const px = (aim.x / w - 0.5) * d * 0.18 * aim.strength + aim.vx * 0.026;
  const py = (aim.y / h - 0.5) * d * 0.14 * aim.strength + (tap.y / h - 0.5) * d * 0.11 * tap.strength;
  velvetLight(ctx, w * 0.12 - px * 0.6, h * 0.88 - py * 0.5, d * 0.84, d * 0.56,
    -0.35 + 0.04 * Math.sin(t * 0.35), pal.glow, pal.glow, pal.glow, gain * 0.92);
  const x = w * (compact ? 0.78 : 0.82) + px * 0.5, y = h * (compact ? 0.42 : 0.24) + py * 0.5;
  const radius = d * (compact ? 0.52 : 0.44);
  const corona = mixRgb(pal.accent, pal.glow, 0.14);
  velvetLight(ctx, x - radius * 0.43, y + radius * 0.37, radius * 1.28, radius * 1.16,
    0.4 + 0.1 * Math.sin(t * 0.4), pal.core, pal.accent, corona, gain * 0.91);
  velvetLight(ctx, x - radius * 0.71, y + radius * 0.65, radius * 0.48, radius * 0.34,
    0.65, pal.core, pal.accent, corona, gain * 0.58);
  ctx.save();
  ctx.globalCompositeOperation = "destination-out";
  ctx.fillStyle = "#000"; ctx.beginPath(); ctx.arc(x, y, radius * 0.86, 0, Math.PI * 2); ctx.fill();
  ctx.restore();
}

const AURA_PAINTERS = {
  lava: paintCrimsonForge, nebula: paintAstralVortex, radar: paintShadowHunt,
  halo: paintSolarAegis, waves: paintResonantTide, eclipse: paintStockholmEclipse
};

function paintAmbientAura(scene, voice) {
  const { aura, palette: pal, signal, atmosphere, clock, compact } = scene;
  if (atmosphere === "none" || !aura.width) { return; }
  const w = aura.width, h = aura.height, ctx = scene.auraContext;
  if (!ctx) { return; }
  const at = point => ({ x: (point.x / scene.width + 0.06) / 1.12 * w, y: (point.y / scene.height + 0.06) / 1.12 * h });
  const aim = { ...at(signal.smoothPointer), strength: signal.pointerStrength,
    vx: signal.pointerVx / scene.width * w, vy: signal.pointerVy / scene.height * h };
  const gain = pal.isDark ? 1 : 0.55;
  ctx.clearRect(0, 0, w, h);
  ctx.globalCompositeOperation = pal.isDark ? "screen" : "source-over";
  if (atmosphere === "supernova") {
    const tap = Math.max(0, 1 - signal.tapAge / 0.48);
    const tapLift = tap ? (at(signal.tapOrigin).y / h - 0.5) * 0.08 * tap : 0;
    paintSupernova(ctx, w, h, clock, pal, aim, voice, tapLift);
  } else {
    const tap = { ...at(signal.tapOrigin), age: signal.tapAge, strength: Math.max(0, 1 - signal.tapAge / 1.1) ** 2 };
    AURA_PAINTERS[atmosphere](ctx, w, h, clock, pal, aim, gain, compact, tap);
  }
  ctx.globalCompositeOperation = "source-over";
}
"""
