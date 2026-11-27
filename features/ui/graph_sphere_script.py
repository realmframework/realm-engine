"""Spatial layout and Canvas rendering for the Knowledge Brain."""

GRAPH_SPHERE_SCRIPT = r"""
const BRAIN_ANGLE = Math.PI * (3 - Math.sqrt(5));
const BRAIN_SHELLS = { area: [0.46, 0, 6.4], doc: [0.94, 0.55, 5.6], section: [1.06, 1.7, 3.9], hub: [1.14, 2.9, 4.2] };
const brainClamp = (value, min, max) => Math.max(min, Math.min(max, value));
function buildBrainSphere(nodes) {
  const core = { id: "brain:core", type: "core", label: t("graph_core"), area: "" };
  const areas = nodes.filter(n => n.type === "area");
  const docs = nodes.filter(n => n.type === "doc");
  const concepts = [], tags = new Map(), edges = new Map(), adj = new Map();
  const docsById = new Map(docs.map(n => [n.id, n]));
  const seenAreas = new Map(areas.map(n => [n.area, n]));
  const hubs = new Map(nodes.filter(n => n.type === "hub").map(n => [n.id, n]));
  function add(a, b, type) {
    if (!a || !b || a === b) { return; }
    const key = JSON.stringify([a.id, b.id].sort());
    const existing = edges.get(key);
    if (existing && type !== "wikiLink") { return; }
    edges.set(key, { a, b, type });
    if (!adj.has(a.id)) { adj.set(a.id, new Set()); }
    if (!adj.has(b.id)) { adj.set(b.id, new Set()); }
    adj.get(a.id).add(b.id); adj.get(b.id).add(a.id);
  }
  areas.forEach(n => add(core, n, "hierarchy"));
  docs.forEach(doc => {
    add(seenAreas.get(doc.area), doc, "hierarchy");
    for (const name of new Set(doc.tags || [])) {
      const id = doc.area + ":topic:" + name;
      if (!tags.has(id)) { tags.set(id, { node: hubs.get(id), notes: [] }); }
      tags.get(id).notes.push(doc);
    }
    if (docs.length < 18) {
      (doc.concepts || []).slice(0, 5).forEach((section, i) => {
        const node = { ...doc, ...section, id: doc.id + ":concept:" + i, type: "section", parent: doc };
        concepts.push(node); add(doc, node, "conceptLink");
      });
    }
    for (const id of doc.wiki_targets || []) { add(doc, docsById.get(id), "wikiLink"); }
  });
  const topTags = [...tags.values()].filter(row => row.node)
    .sort((a, b) => b.notes.length - a.notes.length || a.node.id.localeCompare(b.node.id)).slice(0, 24);
  topTags.forEach(({ node, notes }) => {
    notes.forEach(doc => add(node, doc, "tagLink"));
    if (notes.length >= 2 && notes.length <= 8) {
      notes.forEach((from, i) => notes.slice(i + 1).forEach(to => add(from, to, "sharedTag")));
    }
  });
  const points = [{ node: core, x: 0, y: 0, z: 0, r: 8.5 }];
  for (const shell of [areas, docs, concepts, topTags.map(row => row.node)]) {
    const ordered = [...shell].sort((a, b) => a.id.localeCompare(b.id));
    ordered.forEach((node, index) => {
      const [radius, phase, base] = BRAIN_SHELLS[node.type];
      const y = 1 - (index + 0.5) / ordered.length * 2, ring = Math.sqrt(Math.max(0, 1 - y * y));
      const angle = index * BRAIN_ANGLE + phase;
      const extra = node.type === "doc" ? Math.min(6, adj.get(node.id)?.size || 0) * 0.32 : 0;
      points.push({ node, x: Math.cos(angle) * ring * radius, y: y * radius, z: Math.sin(angle) * ring * radius, r: base + extra });
    });
  }
  return { points, edges: [...edges.values()], adj, nodes: points.map(p => p.node), byId: new Map(points.map(p => [p.node.id, p])) };
}

function makeBrainCamera() {
  return { rotX: 0.24, rotY: -0.35, zoom: 1, velX: 0, velY: 0, fly: null, paused: false, ripple: null };
}

function makeBrainProjector(width, height, camera) {
  const radius = Math.min(width, height) * 0.34 * camera.zoom;
  const cy = Math.cos(camera.rotY), sy = Math.sin(camera.rotY), cx = Math.cos(camera.rotX), sx = Math.sin(camera.rotX);
  return {
    radius,
    project(x, y, z) {
      const x1 = x * cy + z * sy, z1 = -x * sy + z * cy;
      const y2 = y * cx - z1 * sx, depth = y * sx + z1 * cx;
      const p = 3.15 / (3.15 - depth);
      return { x: width * 0.5 + x1 * radius * p, y: height * 0.48 + y2 * radius * p, z: depth, p,
        alpha: 0.24 + 0.76 * brainClamp((depth + 1.25) / 2.5, 0, 1) };
    }
  };
}

function flyBrainTo(camera, point, clock, reduced) {
  camera.velX = 0; camera.velY = 0;
  camera.ripple = { id: point.node.id, clock };
  if (!Math.hypot(point.x, point.y, point.z)) { return; }
  const yaw = -Math.atan2(point.x, point.z);
  const nearestYaw = camera.rotY + Math.atan2(Math.sin(yaw - camera.rotY), Math.cos(yaw - camera.rotY));
  const target = { rotY: nearestYaw, rotX: brainClamp(Math.atan2(point.y, Math.hypot(point.x, point.z)), -1.32, 1.32), zoom: 1.18 };
  if (reduced) { Object.assign(camera, target); camera.fly = null; }
  else { camera.fly = target; }
}

function stepBrainCamera(camera, dt, dragging, selected) {
  if (dragging) { return; }
  if (camera.fly) {
    const strength = 1 - Math.exp(-dt * 8);
    const keys = ["rotY", "rotX", "zoom"];
    keys.forEach(key => { camera[key] += (camera.fly[key] - camera[key]) * strength; });
    if (keys.every(key => Math.abs(camera.fly[key] - camera[key]) < 0.002)) {
      Object.assign(camera, camera.fly); camera.fly = null;
    }
    return;
  }
  const moving = Math.abs(camera.velX) + Math.abs(camera.velY) > 0.012;
  if (moving) {
    camera.rotY += camera.velY * dt;
    camera.rotX = brainClamp(camera.rotX + camera.velX * dt, -1.32, 1.32);
    const decay = Math.pow(0.08, dt);
    camera.velX *= decay; camera.velY *= decay;
  } else if (!camera.paused && !selected) { camera.rotY += dt * 0.22; }
}

const BRAIN_RINGS = [[0, 0, 1.04], [Math.PI / 2, 0, 1.04], [Math.PI / 2, Math.PI / 2, 1.04], [0.45, 0.72, 0.56]]
  .map(([x, z, r]) => Array.from({ length: 49 }, (_, i) => {
    const angle = i / 48 * Math.PI * 2, px = Math.cos(angle) * r, py = Math.sin(angle) * r;
    return [px * Math.cos(z) - py * Math.cos(x) * Math.sin(z), px * Math.sin(z) + py * Math.cos(x) * Math.cos(z), py * Math.sin(x)];
  }));

function brainOrbitalBackdrop(ctx, w, h, projector, pal) {
  const cx = w * 0.5, cy = h * 0.48, radius = projector.radius * 1.38;
  const aura = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
  aura.addColorStop(0, hexAlpha(pal.accent, pal.isDark ? 0.16 : 0.12));
  aura.addColorStop(0.48, hexAlpha(pal.glow, pal.isDark ? 0.08 : 0.06));
  aura.addColorStop(1, hexAlpha(pal.glow, 0));
  ctx.fillStyle = pal.bg; ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = aura; ctx.fillRect(0, 0, w, h);
  ctx.lineWidth = 0.85;
  BRAIN_RINGS.forEach((ring, index) => {
    ctx.strokeStyle = hexAlpha(index === 3 ? pal.accent : pal.glow, index % 2 ? 0.16 : 0.14);
    ctx.beginPath();
    ring.forEach(([x, y, z], i) => {
      const p = projector.project(x, y, z);
      if (i) { ctx.lineTo(p.x, p.y); } else { ctx.moveTo(p.x, p.y); }
    });
    ctx.stroke();
  });
}

function brainSpark(ctx, x, y, radius, color) {
  ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, radius, 0, Math.PI * 2); ctx.fill();
}
function brainBlend(a, b, amount) { return rgbaStr(mixRgb(a, b, amount), 1); }

function paintBrainSphere(ctx, scene) {
  const { width, height, camera, brain, pal, clock, reduced, focused, matches, search, labels } = scene;
  const projector = makeBrainProjector(width, height, camera);
  brainOrbitalBackdrop(ctx, width, height, projector, pal);
  const accent = parseHexRgb(pal.accent, "#4BB8E8"), glow = parseHexRgb(pal.glow, "#6366F1");
  const colors = { core: pal.accent, area: pal.glow, doc: pal.accent,
    section: brainBlend(accent, pal.isDark ? [238, 242, 248] : [15, 23, 42], 0.35),
    hub: brainBlend(glow, parseHexRgb(pal.ok, "#34D399"), 0.45) };
  const ego = focused ? brain.adj.get(focused.id) || new Set() : null;
  const lookup = new Map(), visible = [];
  for (const item of brain.points) {
    const { node } = item, p = projector.project(item.x, item.y, item.z);
    p.node = node; p.r = item.r * (0.72 + 0.45 * p.p); p.visible = matches(node);
    p.selected = node === focused;
    p.color = colors[node.type]; lookup.set(node.id, p); visible.push(p);
  }
  brain.edges.forEach(({ a, b, type }, index) => {
    const from = lookup.get(a.id), to = lookup.get(b.id), avg = (from.alpha + to.alpha) / 2;
    const hot = Boolean(focused && (a === focused || b === focused)), wiki = type === "wikiLink";
    const show = from.visible && to.visible;
    ctx.globalAlpha = !show ? 0.025 : hot ? 0.48 + 0.44 * avg : ego ? avg * 0.08 : avg * (wiki ? 0.57 : type === "hierarchy" ? 0.31 : 0.15);
    ctx.strokeStyle = wiki || hot ? pal.glow : to.color;
    ctx.lineWidth = hot ? 1.85 : wiki ? 1.3 : 0.72;
    ctx.beginPath(); ctx.moveTo(from.x, from.y); ctx.lineTo(to.x, to.y); ctx.stroke();
    if (!reduced && show && avg > 0.36 && (hot || (!ego && (wiki || type === "hierarchy") && (brain.edges.length < 450 || index % 6 === 0)))) {
      const u = (clock * 0.32 + index * 0.173) % 1;
      ctx.globalAlpha = Math.sin(u * Math.PI) * (hot ? 0.94 : 0.67);
      brainSpark(ctx, from.x + (to.x - from.x) * u, from.y + (to.y - from.y) * u, hot ? 2.4 : 1.7, hot ? "#fff" : ctx.strokeStyle);
    }
  });
  visible.sort((a, b) => a.z - b.z);
  visible.forEach(p => {
    const { x, y, r, color, node } = p;
    const matched = Boolean(search && p.visible && node.type !== "core");
    const bright = p.selected || matched;
    const dim = !p.visible ? 0.10 : ego && !p.selected && !ego.has(node.id) ? 0.31 : 1;
    ctx.globalAlpha = dim * p.alpha * (bright ? 0.25 : 0.16);
    brainSpark(ctx, x, y, r * (p.selected ? 2.8 : 2.15), color);
    ctx.globalAlpha = dim * (bright ? 1 : p.alpha);
    brainSpark(ctx, x, y, r, color);
    brainSpark(ctx, x - r * 0.24, y - r * 0.24, r * 0.36, "rgba(255,255,255,.72)");
    if (bright) {
      ctx.strokeStyle = color; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.arc(x, y, r * 1.75, 0, Math.PI * 2); ctx.stroke();
    }
    if (!reduced && camera.ripple?.id === node.id) {
      for (const delay of [0, 0.16]) {
        const u = (clock - camera.ripple.clock - delay) / 0.78;
        if (u < 0 || u >= 1) { continue; }
        ctx.strokeStyle = color; ctx.lineWidth = 1.3; ctx.globalAlpha = 0.68 * (1 - u) ** 2;
        ctx.beginPath(); ctx.arc(x, y, r * (1.4 + 6.2 * u), 0, Math.PI * 2); ctx.stroke();
      }
    }
  });
  paintBrainLabels(ctx, visible, pal, width, height, ego, search, labels);
  ctx.globalAlpha = 1;
  return visible;
}

function paintBrainLabels(ctx, points, pal, width, height, ego, search, labels) {
  const placed = [];
  points.slice().sort((a, b) => Number(b.selected) - Number(a.selected)
    || Number(b.node.type === "core") - Number(a.node.type === "core") || b.z - a.z).forEach(p => {
    const { node } = p;
    const anchor = node.type === "core" || node.type === "area";
    const front = node.type === "doc" && p.z > 0.05 && labels !== "hubs";
    if (!p.visible || !(p.selected || anchor || search || ego?.has(node.id) || (!ego && (front || labels === "all")))) { return; }
    if (placed.length >= 38 && !p.selected) { return; }
    const label = String(node.label).slice(0, 32), h = 18;
    ctx.font = (p.selected || anchor ? "600 " : "500 ") + "11px Inter, system-ui, sans-serif";
    const w = ctx.measureText(label).width + 13, left = p.x - w / 2, top = p.y + p.r + 5;
    const bounds = [left, top, left + w, top + h];
    if (!p.selected && (left < 0 || left + w > width || top + h > height ||
      placed.some(([l, t, r, b]) => left < r && left + w > l && top < b && top + h > t))) { return; }
    ctx.globalAlpha = p.selected ? 0.92 : 0.78; ctx.fillStyle = pal.bg;
    ctx.beginPath(); ctx.roundRect(left, top, w, h, 6); ctx.fill();
    ctx.globalAlpha = p.selected || anchor ? 1 : 0.77 + p.alpha * 0.23;
    ctx.fillStyle = pal.text; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(label, p.x, top + h / 2); placed.push(bounds);
  });
}
"""
