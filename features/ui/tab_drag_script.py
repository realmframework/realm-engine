"""Accessible VS Code-style pointer & keyboard horizontal drag-and-drop tab reordering."""

TAB_DRAG_SCRIPT: str = r"""
let wbTabJustDraggedAt = 0;

function wbAnnounceTabMove(label, pos, total) {
  const live = document.getElementById("app-live-status");
  if (!live) { return; }
  live.textContent = "";
  setTimeout(function () { live.textContent = label + " moved to position " + pos + " of " + total; }, 120);
}

function wbMoveTabInArray(tabs, fromIdx, toIdx) {
  if (fromIdx < 0 || fromIdx >= tabs.length || toIdx < 0 || toIdx > tabs.length) { return false; }
  const target = toIdx > fromIdx ? toIdx - 1 : toIdx;
  if (target === fromIdx) { return false; }
  const moved = tabs.splice(fromIdx, 1)[0];
  tabs.splice(target, 0, moved);
  return true;
}

function wbFlipTabs(list, attrPrefix, beforeRects) {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) { return; }
  list.querySelectorAll("[data-" + attrPrefix + "-tab]").forEach(function (el) {
    const prev = beforeRects.get(el.getAttribute("data-" + attrPrefix + "-tab"));
    if (!prev) { return; }
    const dx = prev.left - el.getBoundingClientRect().left;
    if (Math.abs(dx) < 1) { return; }
    if (el.animate) {
      el.animate([{ translate: Math.round(dx) + "px 0" }, { translate: "0 0" }], { duration: 170, easing: "cubic-bezier(0.22, 1, 0.36, 1)" });
    }
  });
}

function bindTabStripReorder(list, tabs, attrPrefix, onReordered) {
  if (!list || !Array.isArray(tabs) || tabs.length < 2) { return; }
  const buttons = Array.from(list.querySelectorAll("[data-" + attrPrefix + "-tab]"));
  buttons.forEach(function (btn, srcIdx) {
    btn.addEventListener("keydown", function (e) {
      if (!e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) { return; }
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") { return; }
      e.preventDefault();
      e.stopPropagation();
      const delta = e.key === "ArrowLeft" ? -1 : 1;
      const nextIdx = srcIdx + delta;
      if (nextIdx < 0 || nextIdx >= tabs.length) { return; }
      const before = new Map();
      list.querySelectorAll("[data-" + attrPrefix + "-tab]").forEach(function (el) { before.set(el.getAttribute("data-" + attrPrefix + "-tab"), el.getBoundingClientRect()); });
      const moved = tabs.splice(srcIdx, 1)[0];
      tabs.splice(nextIdx, 0, moved);
      onReordered();
      wbFlipTabs(list, attrPrefix, before);
      const focusEl = list.querySelector("[data-" + attrPrefix + "-tab='" + CSS.escape(moved.id) + "']");
      if (focusEl) {
        if (focusEl.scrollIntoView) { focusEl.scrollIntoView({ block: "nearest", inline: "nearest" }); }
        focusEl.focus({ preventScroll: true });
      }
      wbAnnounceTabMove(moved.title || "Tab", nextIdx + 1, tabs.length);
    });

    btn.addEventListener("pointerdown", function (ev) {
      if (ev.button !== 0 || (ev.target && ev.target.closest && ev.target.closest("[data-" + attrPrefix + "-close]"))) { return; }
      const pid = ev.pointerId, startX = ev.clientX;
      let dragging = false, dropIdx = -1, lastX = startX, rafId = 0;
      const siblings = Array.from(list.querySelectorAll("[data-" + attrPrefix + "-tab]"));

      const updateDrop = function (clientX) {
        const listRect = list.getBoundingClientRect();
        const clampedX = Math.max(listRect.left, Math.min(listRect.right, clientX));
        const localX = clampedX - listRect.left - list.clientLeft + list.scrollLeft;
        let idx = siblings.length;
        for (let i = 0; i < siblings.length; i++) {
          const mid = siblings[i].offsetLeft + siblings[i].offsetWidth / 2;
          if (localX < mid) { idx = i; break; }
        }
        const noOp = idx === srcIdx || idx === srcIdx + 1;
        dropIdx = noOp ? -1 : idx;
        if (noOp) {
          list.removeAttribute("data-drop");
          return;
        }
        const xPos = idx < siblings.length ? siblings[idx].offsetLeft : (siblings[siblings.length - 1].offsetLeft + siblings[siblings.length - 1].offsetWidth);
        list.setAttribute("data-drop", "1");
        list.style.setProperty("--drop-x", Math.round(Math.max(2, xPos)) + "px");
      };

      const stepAutoScroll = function () {
        if (!dragging) { rafId = 0; return; }
        const r = list.getBoundingClientRect(), edge = Math.min(36, r.width / 3);
        let vx = 0;
        if (lastX < r.left + edge) { vx = -Math.min(12, Math.max(2, (r.left + edge - lastX) / 4)); }
        else if (lastX > r.right - edge) { vx = Math.min(12, Math.max(2, (lastX - (r.right - edge)) / 4)); }
        if (vx) { list.scrollLeft += vx; updateDrop(lastX); }
        rafId = requestAnimationFrame(stepAutoScroll);
      };

      const cleanup = function (commit) {
        if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
        window.removeEventListener("keydown", onEsc, true);
        btn.removeEventListener("pointermove", onMove);
        btn.removeEventListener("pointerup", onUp);
        btn.removeEventListener("pointercancel", onCancel);
        btn.removeEventListener("lostpointercapture", onLost);
        document.documentElement.classList.remove("is-tab-dragging");
        list.classList.remove("is-reordering");
        btn.classList.remove("is-dragging");
        list.removeAttribute("data-drop");
        if (btn.hasPointerCapture && btn.hasPointerCapture(pid)) { try { btn.releasePointerCapture(pid); } catch (_e) {} }
        if (commit && dragging && dropIdx !== -1) {
          wbTabJustDraggedAt = Date.now();
          const before = new Map();
          siblings.forEach(function (el) { before.set(el.getAttribute("data-" + attrPrefix + "-tab"), el.getBoundingClientRect()); });
          const refNode = dropIdx < siblings.length ? siblings[dropIdx] : null;
          if ("moveBefore" in Element.prototype && typeof list.moveBefore === "function") {
            try { list.moveBefore(btn, refNode); } catch (_e) {}
          } else if (refNode) { refNode.before(btn); } else { list.append(btn); }
          const movedId = tabs[srcIdx] ? tabs[srcIdx].id : "";
          const movedLbl = (tabs[srcIdx] && tabs[srcIdx].title) || "Tab";
          if (wbMoveTabInArray(tabs, srcIdx, dropIdx)) {
            onReordered();
            wbFlipTabs(list, attrPrefix, before);
            const newPos = tabs.findIndex(function (t) { return t.id === movedId; }) + 1;
            const focusEl = movedId ? list.querySelector("[data-" + attrPrefix + "-tab='" + CSS.escape(movedId) + "']") : null;
            if (focusEl && focusEl.scrollIntoView) { focusEl.scrollIntoView({ block: "nearest", inline: "nearest" }); }
            if (newPos > 0) { wbAnnounceTabMove(movedLbl, newPos, tabs.length); }
          }
        } else if (dragging) {
          wbTabJustDraggedAt = Date.now();
        }
        dragging = false;
      };

      const onEsc = function (ke) { if (ke.key === "Escape" && dragging) { ke.preventDefault(); ke.stopPropagation(); cleanup(false); } };
      const onMove = function (me) {
        if (me.pointerId !== pid) { return; }
        lastX = me.clientX;
        if (!dragging) {
          if (Math.abs(me.clientX - startX) < 6) { return; }
          dragging = true;
          btn.classList.add("is-dragging");
          list.classList.add("is-reordering");
          document.documentElement.classList.add("is-tab-dragging");
          try { btn.setPointerCapture(pid); } catch (_e) {}
          window.addEventListener("keydown", onEsc, true);
          rafId = requestAnimationFrame(stepAutoScroll);
        }
        updateDrop(me.clientX);
      };
      const onUp = function (ue) { if (ue.pointerId === pid) { cleanup(true); } };
      const onCancel = function (ce) { if (ce.pointerId === pid) { cleanup(false); } };
      const onLost = function () { if (dragging) { cleanup(false); } };

      btn.addEventListener("pointermove", onMove);
      btn.addEventListener("pointerup", onUp);
      btn.addEventListener("pointercancel", onCancel);
      btn.addEventListener("lostpointercapture", onLost);
    });
  });
}
"""
