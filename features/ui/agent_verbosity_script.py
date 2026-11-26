"""4-Step Per-Agent Answer Size / Verbosity Switch (Agent Studio Editor, Agent Roster Cards & Copilot Options)."""

AGENT_VERBOSITY_SCRIPT: str = r"""
const AGENT_VERBOSITY_STEPS = [
  { id: "brief", label: "Shortest", desc: "1–3 crisp sentences or tight bullets — straight to the point, zero filler." },
  { id: "concise", label: "Concrete", desc: "Focused & non-verbose — direct facts, exact commands, and no padding." },
  { id: "raw", label: "Raw", desc: "Unconstrained — lets the agent reply naturally, exactly as it comes." },
  { id: "detailed", label: "Deep", desc: "Thorough breakdown with reasoning, trade-offs, edge cases, and examples." },
];

function normalizeAgentVerbosity(val) {
  const clean = String(val || "").trim().toLowerCase();
  return AGENT_VERBOSITY_STEPS.some(function (s) { return s.id === clean; }) ? clean : "raw";
}

function verbosityStepMeta(val) {
  const norm = normalizeAgentVerbosity(val);
  return AGENT_VERBOSITY_STEPS.find(function (s) { return s.id === norm; }) || AGENT_VERBOSITY_STEPS[2];
}

function verbosityButtonsHtml(activeVal, attrName, agentId) {
  const norm = normalizeAgentVerbosity(activeVal);
  return AGENT_VERBOSITY_STEPS.map(function (s) {
    const on = s.id === norm;
    const aidAttr = agentId ? (" data-verb-agent='" + escapeHtml(agentId) + "'") : "";
    return "<button type='button' " + attrName + "='" + escapeHtml(s.id) + "'" + aidAttr + " aria-pressed='" + String(on) + "' title='" + escapeHtml(s.label + " — " + s.desc) + "'>" + escapeHtml(s.label) + "</button>";
  }).join("");
}

function renderAgentEditorVerbosity(val) {
  const norm = normalizeAgentVerbosity(val);
  const inp = document.getElementById("agent-ed-verbosity");
  const grp = document.getElementById("agent-ed-verbosity-group");
  const hint = document.getElementById("agent-ed-verbosity-hint");
  if (inp) { inp.value = norm; }
  if (hint) { hint.textContent = verbosityStepMeta(norm).desc; }
  if (!grp) { return; }
  grp.innerHTML = verbosityButtonsHtml(norm, "data-ed-verb", "");
  grp.querySelectorAll("[data-ed-verb]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      renderAgentEditorVerbosity(btn.getAttribute("data-ed-verb") || "raw");
      const rawEl = document.getElementById("agent-ed-raw");
      if (rawEl) { rawEl.dataset.synced = "0"; }
      inp?.dispatchEvent(new Event("change", { bubbles: true }));
    });
  });
}

function agentVerbosityRowHtml(agent) {
  if (!agent || !agent.id) { return ""; }
  const norm = normalizeAgentVerbosity(agent.verbosity);
  return "<div class='agent-verb-strip'>"
    + "<span class='agent-verb-lbl'>Answer Size</span>"
    + "<div role='group' aria-label='Answer size for " + escapeHtml(agent.name || agent.id) + "' class='verb-seg is-compact'>"
    + verbosityButtonsHtml(norm, "data-card-verb", agent.id)
    + "</div></div>";
}

async function patchAgentVerbosity(agentId, nextVerbosity) {
  const norm = normalizeAgentVerbosity(nextVerbosity);
  if (!agentId) { return; }
  try {
    const res = await fetch("/api/agents/" + encodeURIComponent(agentId) + "/verbosity", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ verbosity: norm }),
    });
    const d = await safeJson(res);
    if (!res.ok) { throw new Error((d && d.detail) || "Could not update answer size."); }
    if (Array.isArray(d.agents) && typeof agentTeam !== "undefined") { agentTeam = d.agents; }
    if (typeof renderAgentRoster === "function") { renderAgentRoster(); }
    syncCopilotVerbosityUI();
    const ag = (d && d.agent) || (typeof agentTeam !== "undefined" && agentTeam.find(function (a) { return a.id === agentId; }));
    const meta = verbosityStepMeta(norm);
    if (typeof showToast === "function") { showToast(((ag && ag.name) || agentId) + " answer size → " + meta.label, 2200); }
  } catch (err) {
    if (typeof showToast === "function") { showToast((err && err.message) || "Could not update answer size.", 3000); }
  }
}

function bindAgentVerbosityCards(grid) {
  if (!grid) { return; }
  grid.querySelectorAll("[data-card-verb]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const aid = btn.getAttribute("data-verb-agent") || "";
      const val = btn.getAttribute("data-card-verb") || "raw";
      patchAgentVerbosity(aid, val);
    });
  });
}

function syncCopilotVerbosityUI() {
  const grp = document.getElementById("cp-verb-group");
  const nameEl = document.getElementById("cp-verb-agent-name");
  const hint = document.getElementById("cp-verb-hint");
  if (!grp) { return; }
  const ag = typeof cpSelectedAgent === "function" ? cpSelectedAgent() : null;
  const norm = normalizeAgentVerbosity(ag && ag.verbosity);
  if (nameEl) { nameEl.textContent = (ag && ag.name) || "Agent"; }
  if (hint) { hint.textContent = verbosityStepMeta(norm).desc; }
  grp.innerHTML = verbosityButtonsHtml(norm, "data-cp-verb", (ag && ag.id) || "");
  grp.querySelectorAll("[data-cp-verb]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const aid = btn.getAttribute("data-verb-agent") || "";
      const val = btn.getAttribute("data-cp-verb") || "raw";
      patchAgentVerbosity(aid, val);
    });
  });
}

function bindAgentVerbosityUX() {
  renderAgentEditorVerbosity("raw");
  syncCopilotVerbosityUI();
}
"""
