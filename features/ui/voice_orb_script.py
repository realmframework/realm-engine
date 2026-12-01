"""Canvas drawing and phase interpolation for the main Live Voice orb."""

VOICE_ORB_SCRIPT = r"""
const ORB_TAU = Math.PI * 2;
const ORB_GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));
const ORB_SPARKS = Array.from({ length: 24 }, (_, i) => ({
  tilt: 0.4 + (i % 7) * 0.19, yaw: i * ORB_GOLDEN_ANGLE,
  phase: i * ORB_GOLDEN_ANGLE, speed: (i % 2 ? -1 : 1) * (0.52 + (i % 5) * 0.12), shell: i % 5,
}));
const ORB_GIMBALS = [[1.32, 0.48, 0.44], [1.42, 0.91, -0.56], [1.22, 1.22, 0.68]];
const ORB_HARMONICS = [[3, 5, 6, 1.65], [4, 7, 14, 1.35], [2, 6, 22, 1.1]];
function makeVoiceOrbState() { return { level: 0.11, speak: 0, think: 0, mute: 0, age: 0, phase: 0, gyro: 0, hud: 0, rim: 0, ripple: 1, bounce: 0 }; }
function clampOrb(n, min, max) { return Math.max(min, Math.min(max, n)); }

function stepVoiceOrb(state, inputs, dt, still) {
  const { listening, speaking, thinking, muted, mic, audio } = inputs;
  const t = state.age;
  let target = muted ? 0.02 : 0.08;
  if (!muted && listening) { target = clampOrb(mic * 5.6, 0.11, 1); }
  if (!muted && thinking) { target = 0.28 + 0.14 * Math.sin(t * 3.6); }
  if (!muted && speaking) {
    target = audio > 0.035 ? audio : clampOrb(0.42 + 0.24 * Math.sin(t * 5.4) + 0.16 * Math.sin(t * 9.1) + 0.08 * Math.cos(t * 14.3), 0.06, 1);
  }
  const mix = still ? 1 : 1 - Math.exp(-6.5 * dt);
  const levelMix = still ? 1 : 1 - Math.exp(-(target > state.level ? 14 : 5.8) * dt);
  state.level += (target - state.level) * levelMix;
  state.speak += (Number(speaking && !muted) - state.speak) * mix;
  state.think += (Number(thinking && !muted) - state.think) * mix;
  state.mute += (Number(muted) - state.mute) * mix;
  if (still) { return; }
  const speed = 1 + state.level * 0.85;
  state.age += dt;
  const advance = dt * (speed + (1.32 - speed) * state.speak + (1.75 - speed) * state.think) * (1 - 0.65 * state.mute);
  state.phase += advance;
  state.gyro += advance * (1 + state.think * 1.4 + state.speak * 0.45);
  state.hud += advance * (0.14 + state.think * 0.48);
  state.rim += advance * (0.65 + state.think * 1.2);
  state.ripple = Math.min(1, state.ripple + dt * 1.45);
  state.bounce *= Math.exp(-8.5 * dt);
}

function orbTrace(ctx, count, point, close = false) {
  ctx.beginPath();
  for (let i = 0; i <= count; i++) {
    const p = point(i, i / count);
    if (i) { ctx.lineTo(p[0], p[1]); } else { ctx.moveTo(p[0], p[1]); }
  }
  if (close) { ctx.closePath(); }
}
function orbDot(ctx, x, y, r, fill) {
  ctx.fillStyle = fill; ctx.beginPath(); ctx.arc(x, y, r, 0, ORB_TAU); ctx.fill();
}
function orbGlow(ctx, x, y, radius, color, strength) {
  const fill = ctx.createRadialGradient(x, y, 0, x, y, radius);
  fill.addColorStop(0, rgbaStr(color, strength));
  fill.addColorStop(0.46, rgbaStr(color, strength * 0.52));
  fill.addColorStop(1, rgbaStr(color, 0));
  orbDot(ctx, x, y, radius, fill);
}
function orbStroke(ctx, color, width, alpha) {
  ctx.strokeStyle = rgbaStr(color, alpha); ctx.lineWidth = width; ctx.stroke();
}
function orbOrbit(angle, tilt, yaw, radius) {
  const x = Math.cos(angle) * radius, y = Math.sin(angle) * radius * Math.cos(tilt);
  const z = Math.sin(angle) * radius * Math.sin(tilt);
  const perspective = 1 / (1 - 0.16 * z / radius);
  return [(x * Math.cos(yaw) - y * Math.sin(yaw)) * perspective,
    (x * Math.sin(yaw) + y * Math.cos(yaw)) * perspective, z];
}
function orbTelemetry(ctx, r, s, p, scale) {
  const radius = r * (1.56 + s.level * 0.14), turn = s.hud;
  const ticks = Array.from({ length: 8 }, () => new Path2D());
  for (let i = 0; i < 48; i++) {
    const a = i / 48 * ORB_TAU + turn, major = i % 4 === 0;
    const bump = (0.5 + 0.5 * Math.sin(a * 4 - s.phase * 2.5)) * s.level;
    const length = (major ? 6.5 + bump * 11 : 3 + bump * 6) * scale;
    const weight = Math.round(bump * 3);
    const path = ticks[(major ? 4 : 0) + weight], dx = Math.cos(a), dy = Math.sin(a);
    path.moveTo(dx * radius, dy * radius);
    path.lineTo(dx * (radius + length), dy * (radius + length));
  }
  ticks.forEach((path, index) => {
    const major = index >= 4;
    ctx.strokeStyle = rgbaStr(major ? p.core : p.secondary, 0.22 + (index % 4) * 0.16 + (major ? 0.19 : 0));
    ctx.lineWidth = (major ? 1.55 : 1) * scale;
    ctx.stroke(path);
  });
  if (s.think > 0.04) {
    for (const [offset, span] of [[0, 1.15], [Math.PI, 0.75]]) {
      const start = s.phase * 2.9 + offset;
      ctx.beginPath(); ctx.arc(0, 0, radius + 4 * scale, start, start + span);
      orbStroke(ctx, p.primary, 2 * scale, s.think * 0.65);
    }
  }
}
function orbGimbals(ctx, r, s, p, scale) {
  ORB_GIMBALS.forEach(([size, tilt, yaw], i) => {
    const turn = s.gyro * (i % 2 ? -0.62 : 0.52);
    const tiltX = tilt + Math.sin(turn + i) * 0.19, tiltZ = yaw + turn * 0.24;
    const color = i === 1 ? p.secondary : p.primary;
    orbTrace(ctx, 64, (_, u) => orbOrbit(u * ORB_TAU, tiltX, tiltZ, r * size), true);
    orbStroke(ctx, color, 3.2 * scale, 0.22);
    orbStroke(ctx, i === 2 ? p.core : color, 1.05 * scale, 0.86);
    const [x, y] = orbOrbit(turn * 2.1 + i * 2.1, tiltX, tiltZ, r * size);
    orbDot(ctx, x, y, 6.5 * scale, rgbaStr(color, 0.24));
    orbDot(ctx, x, y, 2.4 * scale, rgbaStr(p.core, 0.93));
  });
}
function orbCorona(ctx, r, s, p, scale) {
  ORB_HARMONICS.forEach(([a, b, gap, width], i) => {
    const spin = s.phase * (i % 2 ? -1.05 : 1.18);
    orbTrace(ctx, 96, (_, u) => {
      const t = u * ORB_TAU;
      const noise = Math.sin(a * t + spin) * 0.62 + Math.cos(b * t - spin * 0.8) * 0.38;
      const dist = r + scale * (gap + s.level * (5 + i * 4) + (2.5 + s.level * 13) * noise);
      return [Math.cos(t) * dist, Math.sin(t) * dist];
    }, true);
    const color = [p.core, p.primary, p.secondary][i];
    orbStroke(ctx, color, width * scale * 3.8, 0.16);
    orbStroke(ctx, color, width * scale, 0.62 + s.level * 0.28);
  });
}

function orbShell(ctx, base, s, p, scale) {
  const r = base * (0.94 + s.level * 0.11);
  const warp = (1.2 + s.level * 4.8 + s.speak * 2.2) * scale;
  const rim = new Path2D();
  for (let i = 0; i <= 72; i++) {
    const a = i / 72 * ORB_TAU;
    const d = r + warp * (Math.sin(a * 3 + s.phase * 1.02) * 0.64 + Math.cos(a * 5 - s.phase * 0.85) * 0.36);
    if (i) { rim.lineTo(Math.cos(a) * d, Math.sin(a) * d); }
    else { rim.moveTo(Math.cos(a) * d, Math.sin(a) * d); }
  }
  rim.closePath();
  ctx.fillStyle = rgbaStr(mixRgb([7, 12, 24], p.primary, 0.22), 1); ctx.fill(rim);
  ctx.save(); ctx.clip(rim); ctx.globalCompositeOperation = p.dark ? "lighter" : "screen";
  for (const [i, color] of [p.primary, p.secondary, p.core].entries()) {
    const q = s.phase * (i % 2 ? -1.09 : 0.83) + i * 2.09;
    orbGlow(ctx, Math.cos(q) * r * 0.47, Math.sin(q) * r * 0.43, r * (0.82 + s.level * 0.14), color, 0.55 + s.level * 0.16);
  }
  orbTrace(ctx, 48, (_, u) => {
    const envelope = Math.sin(u * Math.PI);
    const wave = Math.sin(u * 12 - s.phase * 1.7) * 0.66 + Math.sin(u * 20 + s.phase) * 0.34;
    return [(u * 2 - 1) * r, r * wave * envelope * (0.18 + s.level * 0.28)];
  });
  const filament = ctx.createLinearGradient(-r, 0, r, 0);
  filament.addColorStop(0, rgbaStr(p.secondary, 0)); filament.addColorStop(0.5, rgbaStr(p.core, 0.78)); filament.addColorStop(1, rgbaStr(p.primary, 0));
  ctx.strokeStyle = filament; ctx.lineWidth = 9 * scale; ctx.globalAlpha = 0.33; ctx.stroke();
  ctx.globalAlpha = 1; ctx.lineWidth = 1.5 * scale; ctx.stroke();
  orbGlow(ctx, 0, 0, r * (0.26 + s.level * 0.16), [255, 250, 245], 0.93);
  ctx.restore();
  ctx.save(); ctx.translate(-r * 0.34, -r * 0.38); ctx.rotate(-0.24);
  const shine = ctx.createLinearGradient(0, -r * 0.21, 0, r * 0.21);
  shine.addColorStop(0, "rgba(255,255,255,.44)"); shine.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = shine; ctx.beginPath(); ctx.ellipse(0, 0, r * 0.41, r * 0.21, 0, 0, ORB_TAU); ctx.fill(); ctx.restore();
  const turn = s.rim;
  const colors = [p.primary, p.core, p.secondary, p.core, p.primary];
  if (typeof ctx.createConicGradient === "function") {
    const sheen = ctx.createConicGradient(turn, 0, 0);
    colors.forEach((color, i) => sheen.addColorStop(i / 4, rgbaStr(color, i % 2 ? 0.94 : 0.62)));
    ctx.strokeStyle = sheen;
  } else {
    const x = Math.cos(turn) * r, y = Math.sin(turn) * r;
    const sheen = ctx.createLinearGradient(-x, -y, x, y);
    sheen.addColorStop(0, rgbaStr(p.secondary, 0.72)); sheen.addColorStop(0.5, rgbaStr(p.core, 0.93)); sheen.addColorStop(1, rgbaStr(p.primary, 0.72));
    ctx.strokeStyle = sheen;
  }
  ctx.lineWidth = (1.9 + s.level * 0.7) * scale; ctx.stroke(rim);
}

function paintVoiceOrb(ctx, w, h, s, base, still) {
  const scale = Math.min(w, h) / 320;
  const tapScale = still ? 1 : 1 - Math.sin(s.bounce * Math.PI) * 0.065;
  const r = Math.min(w, h) * 0.255 * tapScale;
  const tint = rgb => mixRgb(mixRgb(rgb, base.ok, s.speak * 0.42), base.warn, s.mute * 0.65);
  const p = { primary: tint(base.accent), secondary: tint(base.glow), core: tint(base.core), dark: base.isDark };
  const outer = r * (2.05 + s.level * 0.36);
  ctx.save(); ctx.translate(w / 2, h / 2);
  const penumbra = (x, y, radius, color, strength) => {
    // Finish the gradient before it reaches the edge of the square canvas.
    const edge = Math.min(w, h) / 2 - Math.hypot(x, y);
    orbGlow(ctx, x, y, Math.min(edge, radius), color, strength);
  };
  penumbra(Math.sin(s.phase * 0.63) * r * 0.29, Math.cos(s.phase * 0.41) * r * 0.22, outer, p.primary, 0.23);
  penumbra(Math.cos(s.phase * 0.42) * r * 0.34, -Math.sin(s.phase * 0.48) * r * 0.26, outer * 0.94, p.secondary, 0.20);
  orbTelemetry(ctx, r, s, p, scale);
  const sparks = ORB_SPARKS.map(seed => orbOrbit(seed.phase + s.phase * seed.speed, seed.tilt, seed.yaw,
    r * (1.16 + seed.shell * 0.14 + s.level * 0.22)));
  const drawSparks = front => {
    const paths = [new Path2D(), new Path2D(), new Path2D()];
    sparks.forEach(([x, y, z], i) => {
      if ((z >= 0) !== front) { return; }
      const radius = (1 + 0.35 * (i % 3) + (front ? 0.30 : 0)) * scale;
      const halo = paths[i % 3 ? 0 : 1];
      halo.moveTo(x + radius * 2.8, y); halo.arc(x, y, radius * 2.8, 0, ORB_TAU);
      paths[2].moveTo(x + radius, y); paths[2].arc(x, y, radius, 0, ORB_TAU);
    });
    const alpha = front ? 0.23 : 0.12;
    const colors = [rgbaStr(p.primary, alpha), rgbaStr(p.secondary, alpha), rgbaStr(p.core, front ? 0.91 : 0.56)];
    paths.forEach((path, i) => { ctx.fillStyle = colors[i]; ctx.fill(path); });
  };
  drawSparks(false);
  orbGimbals(ctx, r, s, p, scale); orbCorona(ctx, r, s, p, scale); orbShell(ctx, r, s, p, scale);
  drawSparks(true);
  if (!still && s.ripple < 1) {
    for (const delay of [0, 0.15]) {
      const u = (s.ripple - delay) / (1 - delay);
      if (u < 0) { continue; }
      const spread = 1 - (1 - u) ** 3;
      ctx.beginPath(); ctx.arc(0, 0, r * (0.95 + spread * 1.25), 0, ORB_TAU);
      orbStroke(ctx, delay ? p.secondary : p.core, 1.9 * scale, 0.76 * (1 - u) ** 2);
    }
  }
  ctx.restore();
}
"""
