"""Workspace archive downloads and safe, area-bound restore feedback."""

BACKUP_SCRIPT: str = r"""
let backupBusy = false;
async function downloadWorkspaceBackup() {
  if (backupBusy) { return; }
  backupBusy = true;
  const version = areaVersion, status = document.getElementById("backup-status"), button = document.getElementById("download-backup-btn");
  button.disabled = true; status.textContent = "Preparing your workspace backup…";
  try {
    const response = await areaFetch("/api/backup/export");
    if (version !== areaVersion) { return; }
    if (!response.ok) { throw new Error((await response.json()).detail || "Backup could not be created."); }
    const blob = await response.blob(); if (version !== areaVersion) { return; }
    downloadBlob(blob, (response.headers.get("content-disposition") || "").match(/filename="([^"]+)"/)?.[1] || "workspace-backup.zip");
    status.textContent = "Backup download started. Keep the file somewhere safe.";
  } catch (error) { if (version === areaVersion) { status.textContent = error.message; } }
  finally { button.disabled = false; backupBusy = false; }
}
async function submitWorkspaceBackup(file, reviewToken) {
  const body = new FormData(); body.append("file", file);
  if (reviewToken) { body.append("review_token", reviewToken); }
  else { body.append("review_agents", "1"); }
  const response = await areaFetch("/api/backup/import", { method: "POST", body });
  const data = await response.json();
  if (!response.ok) { throw new Error(data.detail || "Backup could not be restored."); }
  return data;
}
function reviewBackupPersonas(agents) {
  const list = document.createElement("div");
  list.style.cssText = "max-height: 45vh; overflow: auto; overscroll-behavior: contain; margin-bottom: 1rem;";
  for (const agent of agents) {
    const item = document.createElement("details"), name = document.createElement("summary");
    const persona = document.createElement("pre");
    name.textContent = agent.name; persona.textContent = agent.persona;
    persona.style.whiteSpace = "pre-wrap"; persona.style.overflowWrap = "anywhere";
    item.open = agents.length === 1;
    item.append(name, persona); list.append(item);
  }
  return confirmAction("Review agents from this backup",
    "Review each agent’s instructions and settings. Continue if you trust them.",
    "Restore backup", list);
}
async function restoreWorkspaceBackup(event) {
  const input = event.target, file = input.files[0], status = document.getElementById("backup-status"), button = document.getElementById("restore-backup-btn");
  let version = areaVersion;
  if (!file || backupBusy) { input.value = ""; return; }
  if (file.size > 64 * 1024 * 1024) { status.textContent = "Choose a backup ZIP smaller than 64 MiB."; input.value = ""; return; }
  backupBusy = true; button.disabled = true; status.textContent = "Restoring your workspace…";
  try {
    let data = await submitWorkspaceBackup(file);
    if (version !== areaVersion) { return; }
    if (data.agent_review) {
      const approved = await reviewBackupPersonas(data.agent_review.agents);
      if (version !== areaVersion) { return; }
      if (!approved) { status.textContent = "Restore cancelled."; return; }
      data = await submitWorkspaceBackup(file, data.agent_review.token);
      if (version !== areaVersion) { return; }
    }
    version = ++areaVersion; abortActiveRequest(); stopActiveAudio(); resetHome(); clearRedactionPreview();
    allGuides = []; applyWorkspacePayload(data);
    await Promise.all([loadGuidesCatalog(null), loadRecentChats(), loadModels(), refreshBudget(), loadAgentTeam()]);
    const held = Number(data.skipped_review_required || 0), voices = Number(data.skipped_agent_voices || 0);
    status.textContent = "Restored " + data.restored_files + " guide(s). Your Library and chats are ready."
      + (data.restored_agents ? " Restored " + data.restored_agents + " custom agent(s)." : "")
      + (held > 0 ? " " + held + " settings or instruction files stayed in the ZIP for review." : "")
      + (voices > 0 ? " " + voices + " voice preferences stayed in the ZIP because of policy, a conflict, or a missing agent." : "");
  } catch (error) { if (version === areaVersion) { status.textContent = error.message; } }
  finally { input.value = ""; button.disabled = false; backupBusy = false; }
}
function bindBackupControls() {
  document.getElementById("download-backup-btn").addEventListener("click", downloadWorkspaceBackup);
  document.getElementById("restore-backup-btn").addEventListener("click", () => { if (!backupBusy) { document.getElementById("backup-restore-file").click(); } });
  document.getElementById("backup-restore-file").addEventListener("change", restoreWorkspaceBackup);
}
"""
