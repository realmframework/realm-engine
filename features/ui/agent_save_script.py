"""Save the persona and any edited speech preferences from the Agent Studio form."""

AGENT_SAVE_SCRIPT: str = r"""
let agentEditorSaving = false;

async function saveAgentUI(event) {
  event.preventDefault();
  if (await saveAgentForm()) { setAgentStudioTab("roster"); }
}

function agentEditorBlocksExit(dialog = document.getElementById("agent-studio-modal")) {
  return Boolean(dialog?.open && (agentEditorSaving || ugIsDialogDirty(dialog)));
}

function requestAgentEditorExit(proceed) {
  const dialog = document.getElementById("agent-studio-modal");
  if (!agentEditorBlocksExit(dialog)) { proceed(); return true; }
  if (agentEditorSaving) { return false; }
  return confirmUnsavedChanges({ name: t("agents_title") }).then(async function (choice) {
    if (choice === "cancel") { return false; }
    if (choice === "save") {
      const form = document.getElementById("agent-editor-form");
      if (!form.reportValidity() || !await saveAgentForm()) { return false; }
    }
    ugSnapshotDialog(dialog);
    ugScheduleDesktopSync();
    proceed();
    return true;
  });
}

function revealInvalidAgentField(event) {
  const field = event.target;
  if (field !== field.form.querySelector("input:invalid, select:invalid, textarea:invalid")) { return; }
  if (agentEditorRawMode && field.closest("#agent-guided-pane")) { setAgentEditorMode(false); }
  for (let section = field.closest("details"); section; section = section.parentElement.closest("details")) {
    section.open = true;
  }
  const status = document.getElementById("agent-ed-status");
  const message = field.validationMessage;
  status.textContent = message;
  field.addEventListener("input", () => {
    if (status.textContent === message) { status.textContent = ""; }
  }, { once: true });
  requestAnimationFrame(() => field.focus());
}

async function saveAgentForm() {
  if (agentEditorSaving) { return false; }
  const form = document.getElementById("agent-editor-form");
  const status = document.getElementById("agent-ed-status"), save = document.getElementById("agent-ed-save-btn");
  status.textContent = "";
  let selection;
  try { selection = agentVoiceChange(); }
  catch (_e) { status.textContent = t("agent_voice_unavailable"); return false; }
  const edProv = document.getElementById("agent-ed-provider"), edMdl = document.getElementById("agent-ed-model");
  const v2 = typeof readAgentV2Fields === "function" ? readAgentV2Fields() : {};
  const payload = agentEditorRawMode
    ? { id: document.getElementById("agent-edit-id").value.trim(), name: document.getElementById("agent-ed-name").value.trim(), raw_markdown: document.getElementById("agent-ed-raw").value }
    : Object.assign({ id: document.getElementById("agent-edit-id").value.trim(), name: document.getElementById("agent-ed-name").value.trim(), role: document.getElementById("agent-ed-role").value.trim(), realm_class: (document.getElementById("agent-ed-class") && document.getElementById("agent-ed-class").value) || "", tagline: document.getElementById("agent-ed-tagline").value.trim(), palette: document.getElementById("agent-ed-palette").value, follow_class_theme: document.getElementById("agent-ed-follow-theme").checked, default_format: document.getElementById("agent-ed-format").value, model_provider: edProv ? edProv.value : "", model_name: edProv && edProv.value && edMdl ? edMdl.value : "", temperature: Number(document.getElementById("agent-ed-temp").value || 0.2), instructions: document.getElementById("agent-ed-instructions").value }, v2);
  agentEditorSaving = true;
  save.disabled = true;
  form.inert = true;
  renderAgentEditorVoice();
  try {
    const res = await fetch("/api/agents", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const d = await safeJson(res);
    if (!res.ok || !d.agent?.id) { throw new Error(d.detail || t("err_switch_agent")); }
    document.getElementById("agent-edit-id").value = d.agent.id;
    agentVoiceDraft.agentId = d.agent.id;
    agentTeam = d.agents || agentTeam; defaultAgentId = d.active_agent || defaultAgentId;
    if (d.agent && d.agent.id === "saga" && typeof syncAgentNameUI === "function") { syncAgentNameUI(d.agent.name); }
    syncActiveAgentBadge(); applyPaletteForAgent(activeAgentObj(), true); renderAgentRoster(); updateAgentSpeechProfiles(d.speech_profiles);
    if (selection !== undefined) { await saveAgentVoice(d.agent.id, selection); }
    ugSnapshotDialog(document.getElementById("agent-studio-modal"));
    ugScheduleDesktopSync();
    showToast(t("toast_saved_agent", { name: (d.agent && d.agent.name) || payload.name || "Agent" }));
    return true;
  } catch (err) {
    status.textContent = err.message;
    return false;
  } finally {
    agentEditorSaving = false;
    form.inert = false;
    save.disabled = false;
    renderAgentEditorVoice();
  }
}
"""
