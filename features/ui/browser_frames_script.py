"""Latest-frame presentation and recovery for the isolated Browser Pilot viewport."""

BROWSER_FRAMES_SCRIPT: str = r"""
let bpStream = null, bpStreamRetryTimer = null, bpLastFrameAt = 0, bpFrameGeneration = 0;
let bpPendingFrame = null, bpFrameRaf = 0, bpDecodingFrame = false;
let bpRecoveryTimer = null, bpRecoveryPending = false;

function browserViewportCanPaint() {
  const pane = document.getElementById("browser-modal");
  return Boolean(pane && !pane.hidden && browserOverview?.running && !browserOverview.native_mode && !browserOverview.strict_local_only);
}

function stopBrowserStream(retry) {
  ++bpFrameGeneration;
  bpLastFrameAt = 0; bpPendingFrame = null;
  clearTimeout(bpStreamRetryTimer); bpStreamRetryTimer = null;
  clearTimeout(bpRecoveryTimer); bpRecoveryTimer = null;
  if (bpFrameRaf) { cancelAnimationFrame(bpFrameRaf); bpFrameRaf = 0; }
  if (bpStream) { bpStream.close(); bpStream = null; }
  if (retry && browserViewportCanPaint()) {
    bpStreamRetryTimer = setTimeout(function () { bpStreamRetryTimer = null; startBrowserStream(); }, 900);
  }
}

function scheduleBrowserPaint() {
  if (bpFrameRaf || bpDecodingFrame || !bpPendingFrame) { return; }
  bpFrameRaf = requestAnimationFrame(async function () {
    bpFrameRaf = 0;
    const frame = bpPendingFrame;
    bpPendingFrame = null; bpDecodingFrame = true;
    try {
      const decoded = new Image();
      decoded.src = "data:image/jpeg;base64," + frame.data;
      await decoded.decode();
      if (frame.generation !== bpFrameGeneration || !browserViewportCanPaint()) { return; }
      if (frame.recovery && (bpLastFrameAt > frame.started || bpPendingFrame)) { return; }
      const img = document.getElementById("bp-viewport-img");
      img.src = decoded.src; img.hidden = false;
      document.getElementById("bp-viewport-wrap").hidden = false;
      document.getElementById("bp-empty-state").hidden = true;
      bpLastFrameAt = performance.now();
    } catch (_error) {
      // Keep the previous image visible when the next frame cannot be decoded.
    } finally { bpDecodingFrame = false; scheduleBrowserPaint(); }
  });
}

function startBrowserStream() {
  if (bpStream || typeof EventSource === "undefined" || !browserViewportCanPaint()) { return; }
  clearTimeout(bpStreamRetryTimer); bpStreamRetryTimer = null;
  try {
    const source = new EventSource("/api/browser/stream");
    bpStream = source;
    source.onmessage = function (event) {
      if (source !== bpStream) { return; }
      let message;
      try { message = JSON.parse(event.data); } catch (_error) { return; }
      if (message.type === "frame" && message.data) {
        bpPendingFrame = { data: message.data, generation: bpFrameGeneration };
        scheduleBrowserPaint();
      } else if (message.type === "meta") {
        window.realmNativeBrowserMeta(message.url || "", message.title || "");
      } else if (message.type === "idle") { stopBrowserStream(false); }
    };
    source.onerror = function () { if (bpStream === source) { stopBrowserStream(true); } };
  } catch (_error) { stopBrowserStream(true); }
}

function scheduleBrowserFrameRecovery(tabId, started, generation) {
  clearTimeout(bpRecoveryTimer);
  if (!tabId || !browserViewportCanPaint()) { return; }
  bpRecoveryTimer = setTimeout(async function () {
    bpRecoveryTimer = null;
    if (bpRecoveryPending || bpLastFrameAt > started || generation !== bpFrameGeneration || !browserViewportCanPaint()) { return; }
    bpRecoveryPending = true;
    try {
      const response = await fetch("/api/browser/frame?tab_id=" + encodeURIComponent(tabId), { cache: "no-store" });
      const frame = await safeJson(response);
      if (response.ok && frame?.data && generation === bpFrameGeneration && bpLastFrameAt <= started && !bpPendingFrame) {
        bpPendingFrame = { data: frame.data, generation: generation, recovery: true, started: started };
        scheduleBrowserPaint();
      }
    } catch (_error) {} finally { bpRecoveryPending = false; }
  }, 280);
}
"""
