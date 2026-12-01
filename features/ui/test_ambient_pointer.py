"""Backdrop renderers respond to the pointer without adding a tracking glow."""

from features.ui.ambient_aura_script import AMBIENT_AURA_SCRIPT
from features.ui.ambient_script import AMBIENT_SCRIPT
from features.ui.ambient_touch_script import AMBIENT_TOUCH_SCRIPT
from features.ui.test_client_js_safety import _run_node


def test_supernova_and_codex_matrix_respond_without_a_cursor_glow() -> None:
    _run_node(
        "const assert = require('node:assert/strict'), window = { matchMedia: () => ({}) };"
        + AMBIENT_AURA_SCRIPT
        + AMBIENT_TOUCH_SCRIPT
        + AMBIENT_SCRIPT
        + r"""
const noop = () => {};
const fills = [], radii = [];
const ctx = {
  setTransform: noop, clearRect: noop, beginPath: noop, moveTo: noop, lineTo: noop, stroke: noop,
  createLinearGradient: () => ({ addColorStop: noop }),
  createRadialGradient: () => assert.fail("Supernova drew a glow around the pointer"),
  fill() { fills.push(this.fillStyle); },
  arc(x, y, radius) { radii.push(radius); },
};
const palette = { isDark: true, accent: [75,184,232], glow: [99,102,241], core: [151,214,242], dotRgb: "238,242,248" };
const signal = { smoothPointer: { x: 130, y: 130 }, pointerStrength: 1, pointerVx: 40, pointerVy: 5,
  tapOrigin: { x: 130, y: 130 }, tapAge: 0.1 };
const scene = { atmosphere: "supernova", touch: "stitch_dots", clock: 4.2, compact: false, palette, signal,
  aura: { width: 280, height: 170 }, auraContext: ctx, surfaceContext: ctx, width: 440, height: 440, dpr: 1 };
scene.points = buildAmbientPoints(scene);
paintAmbientAura(scene, 0);
paintAmbientTouch(scene, 1 / 24);
const dot = scene.points.find(dot => dot.originX === 154 && dot.originY === 132);
assert(dot.x > dot.originX && dot.x < dot.originX + 5, "Nearby dots should ease outward");
assert(radii.every(radius => radius <= 0.95) && radii.some(radius => radius < 0.95));
assert(fills.every(color => /^rgba\(238,242,248,0\./.test(color) && Number(color.split(",")[3].slice(0, -1)) <= 0.22));
signal.pointerStrength = 0;
signal.tapAge = 2;
for (let frame = 0; frame < 60; frame++) paintAmbientTouch(scene, 1 / 24);
assert(Math.abs(dot.x - dot.originX) < 0.01, "Dots should ease back when the pointer leaves");
"""
    )


def test_other_ambient_effects_move_instead_of_adding_pointer_lights() -> None:
    _run_node(
        "const assert = require('node:assert/strict'), window = { matchMedia: () => ({}) };"
        + AMBIENT_AURA_SCRIPT
        + AMBIENT_TOUCH_SCRIPT
        + AMBIENT_SCRIPT
        + """
class Path2D {
  points = [];
  moveTo() {}
  lineTo(...args) { this.points.push(args); }
  arc(...args) { this.points.push(args); }
}
const noop = () => {};
let marks, fills, gradients;
const ctx = {
  setTransform: noop, clearRect: noop, beginPath: noop, save: noop, restore: noop,
  rotate: noop, arc: noop, fillRect: noop,
  createLinearGradient: () => ({ addColorStop: noop }),
  createRadialGradient() { gradients++; return { addColorStop: noop }; },
  translate(...args) { marks.push(args); },
  scale(...args) { marks.push(args); },
  stroke(path) { marks.push(path.points); },
  fill(path) { if (path) { fills.push(this.fillStyle); marks.push(path.points); } },
};
const at = { x: 420, y: 340 };
const idle = { smoothPointer: at, pointerStrength: 0, pointerVx: 0, pointerVy: 0, tapOrigin: at, tapAge: 3 };
const hover = { ...idle, pointerStrength: 1, pointerVx: 30, pointerVy: -14 };
const tap = { ...idle, tapAge: 0.21 };
const palette = { isDark: true, accent: [75,184,232], glow: [99,102,241], core: [151,214,242] };
const scene = { clock: 4.2, compact: false, palette, aura: { width: 420, height: 262 },
  auraContext: ctx, surfaceContext: ctx, width: 1440, height: 900, dpr: 1 };
function render(paint, signal, clock = scene.clock) {
  marks = []; fills = []; gradients = 0;
  paint({ ...scene, signal, clock });
  return { marks, fills, gradients };
}
for (const atmosphere of Object.keys(AURA_PAINTERS)) {
  scene.atmosphere = atmosphere;
  const paint = scene => paintAmbientAura(scene, 0);
  const location = { lava: { x: 420, y: 670 }, halo: { x: 745, y: 365 } }[atmosphere] || at;
  const base = render(paint, idle), moved = render(paint, { ...hover, smoothPointer: location });
  const tapped = render(paint, { ...tap, tapOrigin: location });
  assert(JSON.stringify(moved.marks) !== JSON.stringify(base.marks), atmosphere + " should move on hover");
  assert(JSON.stringify(tapped.marks) !== JSON.stringify(base.marks), atmosphere + " should move on tap");
  if (atmosphere === "lava") {
    const away = render(paint, { ...hover, smoothPointer: { x: 40, y: 30 } });
    assert.deepEqual(away.marks, base.marks, "A pointer outside the lava should not move the forge");
  }
  if (atmosphere === "halo") {
    const centers = base.marks.filter((_, i) => i % 2 === 0);
    const [source, pool, ...folds] = centers;
    const spread = (points) => Math.max(...points.map(([x]) => Math.abs(x - source[0])));
    const upper = folds.filter(([, y]) => y < scene.aura.height * 0.24);
    const lower = folds.filter(([, y]) => y > scene.aura.height * 0.50);
    assert(spread(lower) > 1.8 * spread(upper), "The light should open into the workspace");
    assert(spread(lower) > scene.aura.width * 0.28, "Lower folds should reach out across the desktop");
    assert(lower.some(([, y]) => y > scene.aura.height * 0.72), "The glow should reach below the prompt");
    const nextCenters = render(paint, idle, scene.clock + 1.5).marks.filter((_, i) => i % 2 === 0);
    assert.deepEqual(nextCenters.slice(0, 2), [source, pool], "The source and pool should stay anchored");
    const movingFolds = nextCenters.slice(2).filter(([x, y], i) => Math.hypot(x - folds[i][0], y - folds[i][1]) > 5);
    assert(movingFolds.length >= 10, "Light should visibly flow while the pointer is idle");
    assert(pool[1] > source[1] && base.marks[3][0] > base.marks[1][0] * 2);
    assert.deepEqual(moved.marks.slice(0, 4), base.marks.slice(0, 4), "The underlying light should stay anchored");
    const displacements = centers.map(([x, y], i) => Math.hypot(moved.marks[i * 2][0] - x, moved.marks[i * 2][1] - y));
    assert(Math.max(...displacements) > 6 && Math.max(...displacements) < 30, "Nearby folds should part");
    assert(displacements.slice(2).some(distance => distance === 0), "Distant folds should stay anchored");
    const away = render(paint, { ...hover, smoothPointer: { x: 1400, y: 40 } });
    assert.deepEqual(away.marks, base.marks, "A pointer outside the light should leave it anchored");
    assert.equal(solarRippleStrength(0), 0);
    assert(solarRippleStrength(0.3) > solarRippleStrength(0.04));
  }
  assert.equal(moved.gradients, base.gradients, atmosphere + " added an extra cursor light");
  assert.equal(tapped.gradients, base.gradients, atmosphere + " added an extra tap light");
}
for (const touch of Object.keys(AMBIENT_FIELD_CONFIG)) {
  scene.touch = touch;
  scene.points = buildAmbientPoints(scene);
  const paint = scene => paintAmbientTouch(scene, 1 / 24);
  const location = touch === "ripples" ? { x: 745, y: 365 } : at;
  const base = render(paint, idle), moved = render(paint, { ...hover, smoothPointer: location });
  const tapped = render(paint, { ...tap, tapOrigin: location });
  assert.equal(base.fills.length, 3);
  assert.deepEqual(moved.fills, base.fills, touch + " changed its colors on hover");
  assert.deepEqual(tapped.fills, base.fills, touch + " changed its colors on tap");
  assert.notDeepEqual(moved.marks, base.marks, touch + " should move on hover");
  assert.notDeepEqual(tapped.marks, base.marks, touch + " should move on tap");
  assert(base.marks.flat().some(([, , radius]) => radius >= 1.1), touch + " lacks visible desktop details");
  if (touch === "ripples") {
    const dots = base.marks.flat();
    const nextDots = render(paint, idle, scene.clock + 1.5).marks.flat();
    const risingDots = nextDots.filter(([, y], i) => dots[i][1] - y > 20);
    assert(risingDots.length > dots.length * 0.85, "Sparks should visibly rise without pointer input");
    const movedDots = moved.marks.flat();
    const distanceFromRest = ([x, y], i) => Math.hypot(x - dots[i][0], y - dots[i][1]);
    const greatestMovement = Math.max(...movedDots.map(distanceFromRest));
    assert(greatestMovement > 17 && greatestMovement <= 30.01);
    const edge = render(paint, { ...hover, smoothPointer: { x: 200, y: 430 } }).marks.flat();
    assert(edge.map(distanceFromRest).filter(distance => distance >= 8).length >= 2);
  }
}
"""
    )
