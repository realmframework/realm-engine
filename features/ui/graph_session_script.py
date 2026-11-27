"""Opening and closing the Knowledge Brain and loading its scoped graph data."""

GRAPH_SESSION_SCRIPT = r"""
let graphAnimFrame = null, graphRunning = false, graphResizeCleanup = null, graphScope = "active";
let graphSnapshot = null;
function stopGraphSimulation() {
  graphRunning = false;
  if (graphAnimFrame) { cancelAnimationFrame(graphAnimFrame); graphAnimFrame = null; }
  if (graphResizeCleanup) { graphResizeCleanup(); graphResizeCleanup = null; }
  document.getElementById("workspace-shell").classList.remove("hidden");
  if (typeof setAmbientGraphPause === "function") { setAmbientGraphPause(false); }
}
async function resolveGraphGuide(node) {
  if (!selectedAreas().includes(node.area) && !await switchKnowledgeArea(node.area, false)) { return null; }
  const version = areaVersion, guides = await loadGuidesCatalog(null);
  const guide = guides.find(g => g.area === node.area && (g.doc_id === node.doc_id || g.doc_id === node.area + "::" + node.doc_id));
  if (version !== areaVersion) { return null; }
  if (!guide) { areaStatus(t("st_doc_missing_ws")); }
  return guide || null;
}
async function openGraphGuide(node) {
  const guide = await resolveGraphGuide(node);
  if (!guide) { return; }
  stopGraphSimulation();
  await renderGuideReader(guide, null, node.section_index ?? -1);
}
async function openGraphView(scope) {
  graphScope = scope || graphScope;
  abortActiveRequest(); stopActiveAudio(); stopGraphSimulation();
  const operation = currentScrollId, version = areaVersion;
  currentChatId = null; currentTurns = [];
  if (typeof syncInspectorSidebar === "function") { inspectorOpen = false; syncInspectorSidebar(); }
  document.getElementById("chat-stream").replaceChildren(); renderRecentChats();
  await setViewMode(true, true);
  if (operation !== currentScrollId || version !== areaVersion) { return; }
  renderTutor(null); chunksHeader.classList.add("hidden");
  document.getElementById("stream-divider").classList.add("hidden");
  const container = document.getElementById("graph-view");
  container.classList.remove("hidden"); document.getElementById("workspace-shell").classList.add("hidden");
  if (typeof setActiveRailSection === "function") { setActiveRailSection("graph", false); } if (typeof updateTopbarContext === "function") { updateTopbarContext(t("graph_view")); }
  if (typeof setAmbientGraphPause === "function") { setAmbientGraphPause(true); }
  if (!knowledgeAreas.length || !selectedAreas().length) {
    renderNoWorkspaceState(container, false);
    return;
  }
  container.innerHTML = "<p role='status' class='p-6 text-sm text-[#A0B0C8]'>" + escapeHtml(t("graph_loading")) + "</p>";
  let data;
  try {
    const response = await areaFetch("/api/graph?all_areas=" + String(graphScope === "universe") + "&brain=true");
    if (!response.ok) { throw new Error("Graph could not be loaded. Select a workspace and retry."); }
    data = await safeJson(response);
  } catch (error) {
    if (operation === currentScrollId) {
      container.innerHTML = "<div class='w-full h-full min-h-[55vh] flex flex-col items-center justify-center gap-3 px-6 text-center'><p class='text-sm text-[#A0B0C8] max-w-md'>" + escapeHtml(error.message) + "</p></div>";
    }
    return;
  }
  if (operation !== currentScrollId || version !== areaVersion) { return; }
  const nodes = (data.nodes || []).filter(n => graphScope === "active" || n.type !== "section");
  const areas = data.areas || [], byId = new Map(nodes.map(n => [n.id, n]));
  const links = (data.links || []).filter(l => byId.has(l.source) && byId.has(l.target));
  const degree = new Map();
  links.forEach(function (l) { degree.set(l.source, (degree.get(l.source) || 0) + 1); degree.set(l.target, (degree.get(l.target) || 0) + 1); });
  const docTotal = nodes.filter(n => n.type === "doc").length, dense = docTotal > 18;
  container.innerHTML = buildGraphShellHtml(graphScope, areas, docTotal, links.length);
  container.querySelectorAll("[data-graph-scope]").forEach(btn => btn.addEventListener("click", () => openGraphView(btn.dataset.graphScope)));
  const key = graphScope === "active" ? JSON.stringify([...selectedAreas()].sort()) : "universe";
  const notes = nodes.filter(node => node.type === "doc").map(node => node.id);
  const capturedNote = graphSnapshot?.key === key ? notes.find(id => !graphSnapshot.notes.has(id)) : null;
  graphSnapshot = { key, notes: new Set(notes) };
  startGraphCanvas(container, nodes, areas, links, degree, docTotal, dense, capturedNote);
}
"""
