"""Canvas rendering for the existing 2D Knowledge Graph."""

GRAPH_PLANAR_SCRIPT = r"""
function paintPlanarGraph(ctx, scene) {
  const { width, height, zoom, camX, camY, pal, centers, areas, hovered, focused, activeNeighborhood,
    links, byId, matchesFilter, clock, reduced, nodes, labelMode, dense, term, degree, syncZoomBadge } = scene;
  const nodeTint = n => {
    if (areas.length > 1) { return n.area_color || pal.accent; }
    if (n.type === "area") { return pal.accent; }
    return n.clusterIdx >= 0 ? pal.clusters[n.clusterIdx % pal.clusters.length] : pal.accent;
  };
  const nodeScale = Math.pow(zoom, 0.65), fontScale = Math.pow(zoom, 0.82);
  drawGraphBackdrop(ctx, width, height, zoom, camX, camY, pal, centers, areas);
  const activeCenter = hovered || focused, focusSet = activeNeighborhood(activeCenter);
  const hasSpotlight = Boolean(activeCenter), lowNoise = links.length > 55 && !hasSpotlight && !term;
  links.forEach(function (link, idx) {
    const a = byId.get(link.source), b = byId.get(link.target);
    if (!a || !b) { return; }
    const vis = matchesFilter(a) && matchesFilter(b);
    const hot = hasSpotlight && (link.source === activeCenter.id || link.target === activeCenter.id);
    if (focused && !hovered && !hot && !(focusSet.has(link.source) && focusSet.has(link.target))) {
      ctx.globalAlpha = 0.035; ctx.strokeStyle = pal.isDark ? "rgba(238,242,248,0.35)" : "rgba(15,23,42,0.28)";
      ctx.lineWidth = 0.7 / zoom; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); return;
    }
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, dx = b.x - a.x, dy = b.y - a.y, curve = (idx % 2 === 0 ? 1 : -1) * 0.09;
    const cx = mx - dy * curve, cy = my + dx * curve;
    ctx.globalAlpha = !vis ? 0.03 : hot ? 0.85 : hasSpotlight ? 0.06 : lowNoise ? (pal.isDark ? 0.12 : 0.16) : (pal.isDark ? 0.28 : 0.36);
    ctx.strokeStyle = hot ? nodeTint(activeCenter, pal) : nodeTint(b, pal);
    ctx.lineWidth = (hot ? 2.0 : lowNoise ? 0.85 : 1.1) / zoom;
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.quadraticCurveTo(cx, cy, b.x, b.y); ctx.stroke();
    if (!reduced && vis && (hot || (!hasSpotlight && (!lowNoise || idx % 5 === 0)))) {
      const u = ((clock * (hot ? 0.36 : 0.14) + idx * 0.23) % 1), inv = 1 - u;
      const px = inv * inv * a.x + 2 * inv * u * cx + u * u * b.x, py = inv * inv * a.y + 2 * inv * u * cy + u * u * b.y;
      ctx.globalAlpha = hot ? 0.9 : 0.38; ctx.fillStyle = hot ? "#FFFFFF" : nodeTint(b, pal);
      ctx.beginPath(); ctx.arc(px, py, (hot ? 2.3 : 1.4) / zoom, 0, Math.PI * 2); ctx.fill();
    }
  });
  nodes.forEach(function (n) {
    const vis = matchesFilter(n), inFocus = !hasSpotlight || focusSet.has(n.id), isHov = n === hovered || n === focused;
    const tint = nodeTint(n, pal), r = (n.r + (isHov ? 2.8 : 0)) / nodeScale;
    ctx.globalAlpha = !vis ? 0.07 : inFocus ? 1 : 0.14;
    const haloR = r * (n.type === "area" ? 3.1 : isHov ? 2.8 : 1.9);
    const halo = ctx.createRadialGradient(n.x, n.y, r * 0.2, n.x, n.y, haloR);
    halo.addColorStop(0, hexAlpha(tint, n.type === "area" || isHov ? 0.5 : 0.25)); halo.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(n.x, n.y, haloR, 0, Math.PI * 2); ctx.fill();
    if (n.type === "area" || isHov) {
      const pulse = reduced ? 1 : (1 + 0.1 * Math.sin(clock * 2.1));
      ctx.strokeStyle = hexAlpha(tint, 0.58); ctx.lineWidth = 1.4 / zoom;
      ctx.beginPath(); ctx.arc(n.x, n.y, r * 1.55 * pulse, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.beginPath(); ctx.arc(n.x, n.y, r, 0, Math.PI * 2);
    if (n.type === "hub") { ctx.fillStyle = pal.surface; ctx.fill(); ctx.strokeStyle = tint; ctx.lineWidth = 2.1 / nodeScale; ctx.stroke(); }
    else {
      ctx.fillStyle = tint; ctx.fill();
      ctx.fillStyle = "rgba(255,255,255,0.68)"; ctx.beginPath(); ctx.arc(n.x - r * 0.25, n.y - r * 0.25, r * 0.3, 0, Math.PI * 2); ctx.fill();
    }
  });
  const placed = [], pri = { area: 0, hub: 1, doc: 2, section: 3 };
  const docFade = labelMode === "all" || !dense || Boolean(focused) || Boolean(term) ? 1 : labelMode === "hubs" ? 0 : Math.max(0, Math.min(1, (zoom - 0.85) / 0.45));
  const ordered = nodes.toSorted(function (a, b) {
    if (a === hovered) { return -1; } if (b === hovered) { return 1; }
    if (a === focused) { return -1; } if (b === focused) { return 1; }
    if (pri[a.type] !== pri[b.type]) { return pri[a.type] - pri[b.type]; }
    return (degree.get(b.id) || 0) - (degree.get(a.id) || 0);
  });
  for (const n of ordered) {
    if (!matchesFilter(n)) { continue; }
    const isHov = n === hovered, isFoc = n === focused, inFocus = !hasSpotlight || focusSet.has(n.id);
    if (hasSpotlight && !inFocus && !isHov && !isFoc) { continue; }
    const isDocLike = n.type === "doc" || n.type === "section";
    const alpha = isHov || isFoc ? 1 : (isDocLike ? (hasSpotlight && inFocus ? 0.94 : docFade * 0.92) : 0.94);
    if (alpha < 0.06) { continue; }
    const maxLbl = labelMode === "all" ? 400 : (focused || term ? 48 : 36);
    if (!isHov && !isFoc && placed.length >= maxLbl) { break; }
    const uiMul = Number(getComputedStyle(document.documentElement).getPropertyValue("--ui-scale")) || 1;
    const baseFs = (isHov ? 15 : n.type === "area" ? 15 : n.type === "hub" ? 13.5 : (labelMode === "all" ? 11.5 : 13)) * uiMul, fs = baseFs / fontScale;
    ctx.font = (n.type === "area" || n.type === "hub" || isHov || isFoc ? "600 " : "500 ") + fs + "px Inter, system-ui, sans-serif";
    const rawName = n.type === "area" ? areaTitle(n.label) : (n.type === "hub" && n.docTotal ? (n.label + " · " + n.docTotal) : n.label);
    const maxCh = labelMode === "all" && isDocLike ? 22 : 30, text = isHov ? rawName : (rawName.length > maxCh ? rawName.slice(0, maxCh - 1) + "…" : rawName);
    const tw = ctx.measureText(text).width, padX = (isHov || isFoc ? 10 : 3.5) / zoom, padY = (isHov || isFoc ? 5 : 1.8) / zoom;
    const pw = tw + padX * 2, ph = fs + padY * 2, nr = (n.r + (isHov ? 2.8 : 0)) / nodeScale, gap = nr + (labelMode === "all" && isDocLike ? 6 : 10) / zoom, m = (labelMode === "all" ? 1.4 : 5) / zoom;
    const angOut = Math.atan2(n.y, n.x), outSpot = [n.x + Math.cos(angOut) * (gap + pw * 0.45), n.y + Math.sin(angOut) * (gap + ph * 0.65)];
    const spots = labelMode === "all" && isDocLike ? [outSpot, [n.x, n.y + gap + ph * 0.5], [n.x, n.y - gap - ph * 0.5], [n.x + pw / 2 + gap, n.y], [n.x - pw / 2 - gap, n.y]] : [[n.x, n.y + gap + ph * 0.5], [n.x, n.y - gap - ph * 0.5], [n.x + pw / 2 + gap, n.y], [n.x - pw / 2 - gap, n.y]];
    let picked = null;
    for (const sp of spots) {
      const box = { l: sp[0] - pw / 2 - m, r: sp[0] + pw / 2 + m, t: sp[1] - ph / 2 - m, b: sp[1] + ph / 2 + m };
      if (isHov || !placed.some(o => box.l < o.r && box.r > o.l && box.t < o.b && box.b > o.t)) { picked = [sp[0], sp[1], box]; break; }
    }
    if (!picked && labelMode === "all") { const sp = spots[0]; picked = [sp[0], sp[1], { l: sp[0] - pw / 2, r: sp[0] + pw / 2, t: sp[1] - ph / 2, b: sp[1] + ph / 2 }]; }
    if (picked) {
      const [cx, cy, box] = picked;
      ctx.globalAlpha = alpha; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      if (isHov || isFoc || n.type === "area") {
        ctx.fillStyle = pal.isDark ? "rgba(11,16,32,0.92)" : "rgba(255,255,255,0.96)";
        ctx.strokeStyle = isHov || isFoc ? nodeTint(n, pal) : hexAlpha(nodeTint(n, pal), 0.45);
        ctx.lineWidth = (isHov ? 1.5 : 1.0) / zoom; ctx.beginPath(); ctx.roundRect(cx - pw / 2, cy - ph / 2, pw, ph, ph / 2); ctx.fill(); ctx.stroke();
      } else { ctx.lineJoin = "round"; ctx.strokeStyle = pal.bg; ctx.lineWidth = 4.5 / zoom; ctx.strokeText(text, cx, cy); }
      ctx.fillStyle = n.type === "area" || n.type === "hub" ? nodeTint(n, pal) : (pal.isDark ? "#EEF2F8" : "#0B1020");
      ctx.fillText(text, cx, cy + 0.4 / zoom); placed.push(box);
    }
  }
  ctx.restore(); ctx.globalAlpha = 1; syncZoomBadge();
}
"""
