"""REALM's ambient pointer response stays subtle on the shared canvases."""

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
