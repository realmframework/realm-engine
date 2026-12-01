"""Knowledge Brain controller shared by the 3D and 2D layouts."""

from features.ui.graph_hud_script import GRAPH_HUD_SCRIPT
from features.ui.graph_planar_script import GRAPH_PLANAR_SCRIPT
from features.ui.graph_session_script import GRAPH_SESSION_SCRIPT
from features.ui.graph_sphere_script import GRAPH_SPHERE_SCRIPT

GRAPH_SCRIPT: str = GRAPH_HUD_SCRIPT + GRAPH_PLANAR_SCRIPT + GRAPH_SPHERE_SCRIPT + GRAPH_SESSION_SCRIPT + r"""
function startGraphCanvas(container, nodes, areas, links, degree, docTotal, dense, capturedNote) {
  const byId = new Map(nodes.map(n => [n.id, n]));
  const canvas = document.getElementById("knowledge-graph-canvas"), ctx = canvas.getContext("2d");
  const filter = document.getElementById("graph-filter-input"), labelsBtn = document.getElementById("graph-labels-btn");
  const focusBanner = document.getElementById("graph-focus-banner"), focusLabelEl = document.getElementById("graph-focus-label");
  const clearFocusBtn = document.getElementById("graph-clear-focus-btn"), zoomPctEl = document.getElementById("graph-zoom-pct");
  const controlsBtn = document.getElementById("graph-controls-toggle"), controlsPanel = document.getElementById("graph-controls-panel"), filterDot = document.getElementById("graph-filter-dot");
  const inspectorEl = document.getElementById("graph-inspector-line"), defaultInspectorHtml = inspectorEl ? inspectorEl.innerHTML : "";
  const isReduced = () => typeof prefersReducedMotion === "function" ? prefersReducedMotion() : window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const { centers, adj } = layoutConstellation(areas, nodes, links);
  const brain = buildBrainSphere(nodes);
  let camera = makeBrainCamera(), projected = [], palette = graphThemeColors();
  if (capturedNote) { camera.ripple = { id: capturedNote, clock: 0 }; }
  let mode = safeStorageGet("realm_graph_mode") === "2d" ? "2d" : "3d", category = "all";
  const inSphere = () => mode === "3d";
  const focusedNode = () => !inSphere() ? byId.get(focused?.parent?.id || focused?.id) : focused;
  const pause = document.getElementById("graph-orbit-pause");
  const categoryBar = document.getElementById("graph-categories");
  const modeButtons = [...container.querySelectorAll("[data-graph-mode]")];
  const categoryButtons = [...categoryBar.children];
  let hasPlanarLayout = false;
  nodes.forEach(function (n) {
    n.tx = n.x; n.ty = n.y; n.vx = 0; n.vy = 0;
    const deg = degree.get(n.id) || 1;
    n.r = n.type === "area" ? 14 : n.type === "hub" ? Math.min(12, 8 + Math.sqrt(deg) * 1.0) : n.type === "doc" ? Math.min(8, 5 + Math.sqrt(deg) * 0.6) : 4;
  });
  let width = 900, height = 700, dpr = 1, zoom = 1, camX = 0, camY = 0, tZoom = 1, tCamX = 0, tCamY = 0, animatingCam = false;
  let panVx = 0, panVy = 0, term = "", labelMode = "smart", focused = null, hovered = null;
  let dragging = null, panning = false, moved = false, downX = 0, downY = 0, clock = 0, lastTs = 0, lastPct = "";
  function syncZoomBadge() {
    if (!zoomPctEl) { return; }
    const next = Math.round(zoom * 100) + "%";
    if (next !== lastPct) { lastPct = next; zoomPctEl.textContent = next; }
  }
  function syncInspector(node) {
    if (!inspectorEl) { return; }
    if (inSphere()) {
      inspectorEl.innerHTML = node ? buildBrainInspectorHtml(node, brain.adj.get(node.id)?.size || 0) : "<span class='gh-legend-hint'>" + escapeHtml(t("graph_orbit_hint")) + "</span>";
      return;
    }
    inspectorEl.innerHTML = node ? buildGraphInspectorHtml(node, degree.get(node.id) || 0, node === focusedNode()) : defaultInspectorHtml;
  }
  function physics() {
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j];
        if (a.area !== b.area) { continue; }
        const dx = b.x - a.x || 0.1, dy = b.y - a.y || 0.1, d2 = dx * dx + dy * dy;
        if (d2 > 22000) { continue; }
        const dist = Math.sqrt(Math.max(180, d2)), force = 1350 / Math.max(180, d2);
        a.vx -= dx / dist * force; a.vy -= dy / dist * force; b.vx += dx / dist * force; b.vy += dy / dist * force;
      }
    }
    nodes.forEach(function (n) {
      if (n === dragging || n.type === "area") { return; }
      n.vx = (n.vx + (n.tx - n.x) * 0.055) * 0.7; n.vy = (n.vy + (n.ty - n.y) * 0.055) * 0.7;
      n.x += n.vx; n.y += n.vy;
    });
  }
  function fitNodes(subset, immediate) {
    const reduced = isReduced();
    const list = subset && subset.length ? subset : nodes;
    if (!list.length) {
      tZoom = 1; tCamX = 0; tCamY = 0; panVx = 0; panVy = 0;
      if (immediate || reduced) { zoom = 1; camX = 0; camY = 0; animatingCam = false; syncZoomBadge(); }
      return;
    }
    const minX = Math.min(...list.map(n => n.x)) - 110, maxX = Math.max(...list.map(n => n.x)) + 110;
    const minY = Math.min(...list.map(n => n.y)) - 90, maxY = Math.max(...list.map(n => n.y)) + 100;
    tZoom = Math.max(0.24, Math.min(1.6, (width - 96) / Math.max(180, maxX - minX), (height - 135) / Math.max(180, maxY - minY)));
    tCamX = -(minX + maxX) / 2 * tZoom; tCamY = -(minY + maxY) / 2 * tZoom;
    panVx = 0; panVy = 0;
    if (immediate || reduced) { zoom = tZoom; camX = tCamX; camY = tCamY; animatingCam = false; syncZoomBadge(); }
    else { animatingCam = true; }
  }
  function activeNeighborhood(centerNode) {
    const s = new Set();
    if (!centerNode) { return s; }
    s.add(centerNode.id); ((inSphere() ? brain.adj : adj).get(centerNode.id) || []).forEach(id => s.add(id));
    return s;
  }
  function setFocus(node) {
    focused = node || null;
    if (inSphere()) {
      if (focused) { flyBrainTo(camera, brain.byId.get(focused.id), clock, isReduced()); window.syncGraphMotion?.(); }
      else { camera.fly = null; }
      guideList(); syncInspector(focused); draw(); return;
    }
    if (focusedNode()) {
      const nb = activeNeighborhood(focusedNode()), subset = nodes.filter(n => nb.has(n.id));
      const count = subset.filter(n => n.type === "doc").length;
      if (focusLabelEl) { focusLabelEl.textContent = (focused.type === "hub" ? t("graph_topic_prefix") : t("graph_cluster_prefix")) + focused.label + " (" + t("graph_guides_n", { docs: count }) + ")"; }
      if (focusBanner) { focusBanner.hidden = false; }
      fitNodes(subset, false);
    } else {
      if (focusBanner) { focusBanner.hidden = true; }
      fitNodes(nodes, false);
    }
    guideList(); syncInspector(hovered || focused); draw();
  }
  function resize() {
    const rect = canvas.getBoundingClientRect();
    width = rect.width || 900; height = rect.height || 700; dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr); canvas.height = Math.round(height * dpr);
    if (!inSphere()) { fitNodes(focusedNode() ? nodes.filter(n => activeNeighborhood(focusedNode()).has(n.id)) : nodes, true); }
    draw();
  }
  function matchesFilter(n) {
    const type = n.type === "section" ? "doc" : n.type;
    if (category !== "all" && type !== category) { return false; }
    return !term || n.label.toLowerCase().includes(term) || n.area.includes(term) || (n.tags || []).some(t => t.toLowerCase().includes(term));
  }
  function draw() {
    const reduced = isReduced();
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.globalAlpha = 1; ctx.clearRect(0, 0, width, height);
    if (inSphere()) {
      projected = paintBrainSphere(ctx, { width, height, camera, brain, pal: palette, clock, reduced: reduced || camera.paused,
        focused: focusedNode(), matches: matchesFilter, search: term, labels: labelMode });
      const pct = Math.round(camera.zoom * 100) + "%";
      if (zoomPctEl && pct !== lastPct) { zoomPctEl.textContent = pct; lastPct = pct; }
      return;
    }
    paintPlanarGraph(ctx, { width, height, zoom, camX, camY, pal: palette, centers, areas, hovered, focused: focusedNode(),
      activeNeighborhood, links, byId, matchesFilter, clock, reduced, nodes, labelMode, dense, term, degree, syncZoomBadge });
  }
  function guideList() {
    const list = document.getElementById("graph-guide-list"), fSet = focusedNode() && !term ? activeNeighborhood(focusedNode()) : null;
    const source = inSphere() ? brain.nodes : nodes;
    if (term) { list.closest("details").open = true; }
    const entries = source.filter(n => (n.type === "doc" || n.type === "section" || inSphere() && n.type !== "core") && matchesFilter(n) && (!fSet || fSet.has(n.id)));
    list.innerHTML = (inSphere() ? entries.slice(0, 120) : entries).map(function (n) {
      const lbl = n.type === "area" ? n.label : areaTitle(n.area) + " · " + n.label;
      return "<button type='button' data-graph-node='" + escapeHtml(n.id) + "' class='text-sm text-left text-[#A0B0C8] hover:text-[#EEF2F8] py-2'>" + escapeHtml(lbl) + "</button>";
    }).join("") || "<p class='text-sm text-[#738196] py-2'>" + escapeHtml(t("graph_no_guides")) + "</p>";
    list.querySelectorAll("[data-graph-node]").forEach(b => b.addEventListener("click", () => {
      const id = b.dataset.graphNode;
      if (inSphere()) { setFocus(brain.byId.get(id)?.node); } else { openGraphGuide(byId.get(id)); }
    }));
  }
  function position(e) { const r = canvas.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; }
  function hit(pt) {
    if (inSphere()) {
      for (let i = projected.length - 1; i >= 0; i--) {
        const p = projected[i];
        if (p.visible && Math.hypot(p.x - pt.x, p.y - pt.y) <= p.r + 5) { return p.node; }
      }
      return null;
    }
    const x = (pt.x - width / 2 - camX) / zoom, y = (pt.y - height / 2 - camY) / zoom, s = Math.pow(zoom, 0.65);
    return nodes.find(n => matchesFilter(n) && Math.hypot(n.x - x, n.y - y) < (n.r + 11) / s);
  }
  function smoothZoomAt(pt, factor) {
    if (inSphere()) {
      camera.zoom = brainClamp(camera.zoom * factor, 0.65, 2.15); camera.fly = null; draw(); return;
    }
    panVx = 0; panVy = 0;
    const nextZoom = Math.max(0.22, Math.min(3.2, tZoom * factor));
    const wx = (pt.x - width / 2 - tCamX) / tZoom, wy = (pt.y - height / 2 - tCamY) / tZoom;
    tZoom = nextZoom; tCamX = pt.x - width / 2 - wx * tZoom; tCamY = pt.y - height / 2 - wy * tZoom;
    if (isReduced()) { zoom = tZoom; camX = tCamX; camY = tCamY; draw(); } else { animatingCam = true; }
  }
  canvas.addEventListener("wheel", function (e) {
    e.preventDefault();
    const dy = normalizeWheelDelta(e), sens = e.ctrlKey ? 0.0065 : 0.0018;
    smoothZoomAt(position(e), Math.exp(-dy * sens));
  }, { passive: false });
  function setControlsOpen(open) {
    if (!controlsPanel || !controlsBtn) { return; }
    controlsPanel.hidden = !open; document.getElementById("graph-search-btn").setAttribute("aria-expanded", String(open)); controlsBtn.setAttribute("aria-expanded", String(open)); controlsBtn.classList.toggle("text-[#4BB8E8]", open);
  }
  controlsBtn.addEventListener("click", () => setControlsOpen(controlsPanel.hidden));
  let pointerTs = 0;
  const touches = new Map();
  canvas.addEventListener("pointerdown", function (e) {
    if (inSphere()) {
      const { x, y } = position(e);
      touches.set(e.pointerId, { x, y }); pointerTs = e.timeStamp;
      camera.fly = null; camera.velX = 0; camera.velY = 0;
      if (touches.size > 1) { moved = true; }
      if (!e.isPrimary) { canvas.setPointerCapture(e.pointerId); return; }
    }
    if (controlsPanel && !controlsPanel.hidden) { setControlsOpen(false); }
    const pt = position(e); downX = pt.x; downY = pt.y; moved = false; animatingCam = false; panVx = 0; panVy = 0;
    tZoom = zoom; tCamX = camX; tCamY = camY;
    dragging = hit(pt); panning = !dragging; canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener("pointermove", function (e) {
    const pt = position(e), dx = pt.x - downX, dy = pt.y - downY;
    if (inSphere() && touches.has(e.pointerId)) {
      const old = touches.get(e.pointerId);
      const other = [...touches].find(([id]) => id !== e.pointerId)?.[1];
      touches.set(e.pointerId, pt);
      if (other) {
        const distance = (point) => Math.hypot(point.x - other.x, point.y - other.y);
        smoothZoomAt(pt, distance(pt) / Math.max(1, distance(old))); moved = true;
      } else if (moved || Math.hypot(dx, dy) > 3) {
        moved = true;
        camera.rotY += dx * 0.0085;
        camera.rotX = brainClamp(camera.rotX - dy * 0.0085, -1.32, 1.32);
        const seconds = Math.max(0.028, (e.timeStamp - pointerTs) / 1000);
        camera.velY = brainClamp(dx * 0.0085 / seconds, -2.8, 2.8);
        camera.velX = brainClamp(-dy * 0.0085 / seconds, -2.8, 2.8);
        downX = pt.x; downY = pt.y; pointerTs = e.timeStamp;
      }
      draw(); return;
    }
    if (dragging || panning) {
      if (Math.hypot(dx, dy) > 3) { moved = true; }
      if (dragging) { dragging.x += dx / zoom; dragging.y += dy / zoom; dragging.tx = dragging.x; dragging.ty = dragging.y; }
      else { camX += dx; camY += dy; tCamX = camX; tCamY = camY; panVx = dx * 0.45 + panVx * 0.55; panVy = dy * 0.45 + panVy * 0.55; }
      downX = pt.x; downY = pt.y;
    } else {
      const next = hit(pt);
      if (next !== hovered) { hovered = next; if (!inSphere()) { syncInspector(hovered || focusedNode()); } }
      canvas.style.cursor = hovered ? "pointer" : "grab";
    }
    if (isReduced()) { draw(); }
  });
  canvas.addEventListener("pointerleave", function () { if (hovered) { hovered = null; syncInspector(focusedNode()); if (isReduced()) { draw(); } } });
  canvas.addEventListener("pointerup", function (event) {
    touches.delete(event.pointerId);
    const target = dragging; dragging = null; panning = false;
    if (inSphere()) {
      if (!moved && !touches.size) { setFocus(target === focused ? null : target); }
      else if (isReduced() || event.timeStamp - pointerTs > 110) { camera.velX = 0; camera.velY = 0; }
      return;
    }
    if (moved) { return; }
    panVx = 0; panVy = 0;
    if (!target) { if (focused) { setFocus(null); } return; }
    if (target.doc_id) { openGraphGuide(target); }
    else { setFocus(target === focused ? null : target); }
  });
  canvas.addEventListener("pointercancel", function (event) {
    touches.delete(event.pointerId); dragging = null; panning = false; panVx = 0; panVy = 0; camera.velX = 0; camera.velY = 0;
  });
  filter.addEventListener("input", function () { term = filter.value.toLowerCase().trim(); if (filterDot) { filterDot.hidden = !term; } guideList(); draw(); });
  filter.addEventListener("keydown", event => {
    if (event.key === "Enter" && inSphere() && term) {
      document.querySelector("#graph-guide-list [data-graph-node]")?.click();
    }
  });
  if (labelsBtn) {
    const modes = [["smart", t("graph_lbl_smart")], ["all", t("graph_lbl_all")], ["hubs", t("graph_lbl_hubs")]];
    labelsBtn.addEventListener("click", function () {
      const next = modes[(modes.findIndex(m => m[0] === labelMode) + 1) % modes.length];
      labelMode = next[0]; labelsBtn.textContent = next[1]; draw();
    });
  }
  clearFocusBtn.addEventListener("click", () => setFocus(null));
  document.getElementById("graph-zoom-in").addEventListener("click", () => smoothZoomAt({ x: width / 2, y: height / 2 }, 1.18));
  document.getElementById("graph-zoom-out").addEventListener("click", () => smoothZoomAt({ x: width / 2, y: height / 2 }, 1 / 1.18));
  document.getElementById("graph-reset-btn").addEventListener("click", function () {
    if (inSphere()) { camera = { ...makeBrainCamera(), paused: camera.paused }; draw(); return; }
    term = ""; filter.value = ""; if (filterDot) { filterDot.hidden = true; } setFocus(null);
  });
  document.getElementById("graph-search-btn").addEventListener("click", () => {
    const open = controlsPanel.hidden; setControlsOpen(open);
    if (open) { filter.focus(); }
  });
  pause.addEventListener("click", () => {
    camera.paused = !camera.paused; camera.velX = 0; camera.velY = 0;
    pause.textContent = t(camera.paused ? "graph_resume_orbit" : "graph_pause_orbit");
    draw(); window.syncGraphMotion();
  });
  inspectorEl.addEventListener("click", async event => {
    const action = event.target.closest("button[data-brain-act]")?.dataset.brainAct;
    const node = focused;
    if (!action || !node) { return; }
    if (action === "close") { setFocus(null); }
    if (action === "open") { await openGraphGuide(node); }
    if (action === "ask") {
      const guide = await resolveGraphGuide(node);
      if (guide && (!graphRunning || focused === node)) { startScopedChat({ subfolder: null, doc_id: guide.doc_id }); }
    }
  });
  document.getElementById("graph-help-btn").addEventListener("click", event => {
    const help = document.getElementById("graph-help");
    help.hidden = !help.hidden; event.currentTarget.setAttribute("aria-expanded", String(!help.hidden));
  });
  function syncModes() {
    container.dataset.dimension = mode;
    modeButtons.forEach(btn => btn.setAttribute("aria-pressed", String(btn.dataset.graphMode === mode)));
    categoryButtons.forEach(btn => btn.setAttribute("aria-pressed", String(btn.dataset.graphCategory === category)));
    if (filterDot) { filterDot.hidden = !term && category === "all"; }
    pause.hidden = !inSphere();
    document.getElementById("graph-mode-count").textContent = inSphere()
      ? t("graph_node_synapse_count", { nodes: brain.points.length, links: brain.edges.length })
      : t("graph_guides_links", { docs: docTotal, links: links.length });
    if (focusBanner) { focusBanner.hidden = inSphere() || !focused; }
    if (!inSphere() && !hasPlanarLayout) {
      for (let i = 0; i < (nodes.length > 500 ? 6 : 35); i++) { physics(); }
      hasPlanarLayout = true;
    }
    hovered = null; resize(); guideList(); syncInspector(focusedNode());
  }
  modeButtons.forEach(btn => btn.addEventListener("click", () => {
    mode = btn.dataset.graphMode; safeStorageSet("realm_graph_mode", mode); syncModes(); window.syncGraphMotion();
  }));
  categoryButtons.forEach(btn => btn.addEventListener("click", () => {
    category = btn.dataset.graphCategory; syncModes();
  }));
  const onKey = function (e) {
    if (container.classList.contains("hidden") || document.querySelector("dialog[open]")) { return; }
    const ae = document.activeElement, tag = ae && ae.tagName;
    if (e.key === "Escape") { if (controlsPanel && !controlsPanel.hidden) { setControlsOpen(false); if (controlsBtn) { controlsBtn.focus({ preventScroll: true }); } } else if (focused) { setFocus(null); } }
    else if (e.key === "/" && ae !== filter && tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT" && !(ae && ae.isContentEditable)) { e.preventDefault(); setControlsOpen(true); filter.focus(); }
  };
  const observer = new ResizeObserver(resize); observer.observe(container); window.addEventListener("resize", resize); window.addEventListener("keydown", onKey);
  const updateTheme = () => { palette = graphThemeColors(); draw(); };
  const tokens = new MutationObserver(updateTheme);
  tokens.observe(document.documentElement, { attributes: true, attributeFilter: ["style", "class"] });
  document.addEventListener("visibilitychange", syncMotion);
  graphResizeCleanup = function () {
    observer.disconnect(); tokens.disconnect(); document.removeEventListener("visibilitychange", syncMotion);
    window.removeEventListener("resize", resize); window.removeEventListener("keydown", onKey); window.syncGraphMotion = null;
  };
  graphRunning = true; syncModes();
  function tick(ts) {
    if (!graphRunning || isReduced() || document.hidden) { graphAnimFrame = null; return; }
    const dt = lastTs ? Math.min(0.05, Math.max(0.001, (ts - lastTs) / 1000)) : 0.016; lastTs = ts; clock += dt;
    if (inSphere()) { stepBrainCamera(camera, dt, touches.size > 0, focused); }
    else if (animatingCam) {
      const a = 1 - Math.exp(-dt * 11); zoom += (tZoom - zoom) * a; camX += (tCamX - camX) * a; camY += (tCamY - camY) * a;
      if (Math.abs(tZoom - zoom) < 0.0015 && Math.abs(tCamX - camX) < 0.4 && Math.abs(tCamY - camY) < 0.4) { zoom = tZoom; camX = tCamX; camY = tCamY; animatingCam = false; }
    } else if (!panning && (Math.abs(panVx) > 0.12 || Math.abs(panVy) > 0.12)) {
      const f = Math.exp(-dt * 10), step = dt / 0.016; camX += panVx * step; camY += panVy * step; tCamX = camX; tCamY = camY; panVx *= f; panVy *= f;
    }
    draw();
    graphAnimFrame = inSphere() && camera.paused && !camera.fly ? null : requestAnimationFrame(tick);
  }
  function syncMotion() {
    if (!graphRunning) { return; }
    if (isReduced() || document.hidden || (inSphere() && camera.paused && !camera.fly)) { if (graphAnimFrame) { cancelAnimationFrame(graphAnimFrame); graphAnimFrame = null; } draw(); }
    else if (!graphAnimFrame) { lastTs = 0; graphAnimFrame = requestAnimationFrame(tick); }
  }
  window.syncGraphMotion = syncMotion; syncMotion();
}
"""
