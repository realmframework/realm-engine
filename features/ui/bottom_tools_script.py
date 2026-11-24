"""Client controller for built-in Bottom Panel basic tools: Quick Notes Scratchpad & Live Activity Output."""

BOTTOM_TOOLS_SCRIPT: str = r"""
const bpOutputEntries = [];

function bpNotesKey() {
  const area = (typeof activeKnowledgeArea !== "undefined" && activeKnowledgeArea) ? activeKnowledgeArea : "default";
  return "realm_scratchpad_" + area;
}

function logBottomOutput(level, message) {
  const now = new Date();
  const ts = now.toTimeString().slice(0, 8);
  bpOutputEntries.push({ ts: ts, level: String(level || "info"), text: String(message || "") });
  if (bpOutputEntries.length > 80) { bpOutputEntries.shift(); }
  renderBottomOutput();
}

function renderBottomOutput() {
  const pills = document.getElementById("bp-output-pills");
  const box = document.getElementById("bp-output-log");
  if (pills) {
    const area = (typeof activeKnowledgeArea !== "undefined" && activeKnowledgeArea) ? activeKnowledgeArea : "—";
    const docs = (typeof allGuides !== "undefined" && Array.isArray(allGuides)) ? allGuides.length : 0;
    const priv = (typeof localOnly === "function" && localOnly()) ? t("sh_local_only") : t("sh_cloud_ready");
    const mdl = (typeof modelEl !== "undefined" && modelEl && modelEl.value) ? modelEl.value : "—";
    pills.innerHTML = "<span class='bp-out-pill'>" + escapeHtml(area) + "</span>"
      + "<span class='bp-out-pill'>" + docs + " docs</span>"
      + "<span class='bp-out-pill'>" + escapeHtml(priv) + "</span>"
      + "<span class='bp-out-pill'>" + escapeHtml(mdl) + "</span>";
  }
  if (!box) { return; }
  if (!bpOutputEntries.length) {
    box.innerHTML = "<div class='bp-out-empty'>" + escapeHtml(t("bp_out_empty")) + "</div>";
    return;
  }
  box.innerHTML = bpOutputEntries.map(function (row) {
    return "<div class='bp-out-row is-" + escapeHtml(row.level) + "'><span class='bp-out-ts'>" + escapeHtml(row.ts) + "</span><span class='bp-out-msg'>" + escapeHtml(row.text) + "</span></div>";
  }).join("");
  box.scrollTop = box.scrollHeight;
}

function syncBottomScratchpad() {
  const ta = document.getElementById("bp-notes-ta");
  if (!ta) { return; }
  ta.value = safeStorageGet(bpNotesKey(), "") || "";
}

async function saveBottomScratchpadToLibrary() {
  const ta = document.getElementById("bp-notes-ta"), st = document.getElementById("bp-notes-status");
  if (!ta) { return; }
  const text = ta.value.trim();
  if (!text) { if (st) { st.textContent = t("bp_notes_empty"); } return; }
  const firstLine = text.split("\n")[0].replace(/^#+\s*/, "").trim().slice(0, 64) || "Quick Note";
  try {
    const res = await areaFetch("/api/guides/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: firstLine, content: text, subfolder: "", tags: ["scratchpad"] }),
    });
    const data = await safeJson(res);
    if (!res.ok) { throw new Error((data && data.detail) || "Could not save note."); }
    if (typeof applyWorkspacePayload === "function") { applyWorkspacePayload(data); }
    if (typeof loadGuidesCatalog === "function") { await loadGuidesCatalog(null); }
    if (st) { st.textContent = t("bp_notes_saved"); }
    logBottomOutput("ok", "Saved Quick Note to Library: " + firstLine);
    if (typeof showToast === "function") { showToast(t("bp_notes_saved"), 2200); }
  } catch (err) {
    if (st) { st.textContent = (err && err.message) || "Save failed."; }
    logBottomOutput("err", (err && err.message) || "Failed saving Quick Note.");
  }
}

function renderActiveBottomPane(tool) {
  const sp = document.getElementById("bottom-scratchpad-pane"), op = document.getElementById("bottom-output-pane");
  const tp = document.getElementById("bottom-terminal-pane"), fr = document.getElementById("bottom-panel-frame");
  const isSp = tool === "scratchpad", isOp = tool === "output";
  const isTerm = tool === "terminal" && (typeof bpToolAllowed !== "function" || bpToolAllowed("terminal"));
  if (sp) { sp.hidden = !isSp; }
  if (op) { op.hidden = !isOp; }
  if (tp) { tp.hidden = !isTerm; }
  if (fr) { fr.hidden = isSp || isOp || isTerm; }
  if (isSp) { syncBottomScratchpad(); }
  else if (isOp) { renderBottomOutput(); }
  else if (isTerm) { if (typeof ensureTerminalReady === "function") { ensureTerminalReady(); } }
  else if (typeof ensureEmbedFrame === "function") {
    ensureEmbedFrame("bottom-panel-frame", "/?embed=1&role=bottom-panel&view=" + encodeURIComponent(tool), { type: "realm:open-view", view: tool });
  }
}

function bindBottomToolsUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const ta = document.getElementById("bp-notes-ta"), st = document.getElementById("bp-notes-status");
  if (ta) {
    syncBottomScratchpad();
    ta.addEventListener("input", function () {
      safeStorageSet(bpNotesKey(), ta.value);
      if (st) { st.textContent = t("bp_notes_hint"); }
    });
  }
  const chatBtn = document.getElementById("bp-notes-chat-btn");
  if (chatBtn) {
    chatBtn.addEventListener("click", function () {
      const txt = ta ? ta.value.trim() : "";
      if (!txt || typeof queryEl === "undefined" || !queryEl) { return; }
      queryEl.value = queryEl.value ? (queryEl.value + "\n\n" + txt) : txt;
      if (typeof autoResizeQuery === "function") { autoResizeQuery(); }
      queryEl.focus();
      logBottomOutput("info", "Copied Quick Notes into Chat prompt.");
    });
  }
  const saveBtn = document.getElementById("bp-notes-save-btn");
  if (saveBtn) { saveBtn.addEventListener("click", saveBottomScratchpadToLibrary); }
  const copyBtn = document.getElementById("bp-notes-copy-btn");
  if (copyBtn) {
    copyBtn.addEventListener("click", function () {
      if (ta && ta.value && navigator.clipboard) {
        navigator.clipboard.writeText(ta.value).catch(function () {});
        if (typeof showToast === "function") { showToast("✓ " + t("copy_btn"), 1600); }
      }
    });
  }
  const clrBtn = document.getElementById("bp-notes-clear-btn");
  if (clrBtn) {
    clrBtn.addEventListener("click", function () {
      if (ta) { ta.value = ""; safeStorageSet(bpNotesKey(), ""); }
      if (st) { st.textContent = t("bp_notes_hint"); }
    });
  }
  const outRef = document.getElementById("bp-output-refresh-btn");
  if (outRef) { outRef.addEventListener("click", function () { logBottomOutput("info", "Workspace status refreshed."); }); }
  const outClr = document.getElementById("bp-output-clear-btn");
  if (outClr) { outClr.addEventListener("click", function () { bpOutputEntries.length = 0; renderBottomOutput(); }); }
  const modBtn = document.getElementById("bp-manage-modules-btn");
  if (modBtn) {
    modBtn.addEventListener("click", function () {
      if (typeof closeShellPopovers === "function") { closeShellPopovers(); }
      if (typeof openModulesHub === "function") { openModulesHub(); }
    });
  }
  logBottomOutput("ok", "REALM local engine ready.");
}
"""
