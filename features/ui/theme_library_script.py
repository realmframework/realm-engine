"""The shared theme library, agent theme controls, and accessible palette editor."""

THEME_LIBRARY_SCRIPT = r"""
let themeEditor = null, themeEditorBusy = false;

function savedThemes() {
  const themes = workspaceConfig?.custom_themes;
  return Array.isArray(themes) ? themes.filter(theme =>
    /^theme_[a-f0-9]{20}$/.test(theme.id) && /^#[\da-f]{6}$/i.test(theme.accent) && /^#[\da-f]{6}$/i.test(theme.glow)) : [];
}
function paletteColorsFor(id) {
  const alternatives = id?.startsWith("theme_") ? savedThemes() : LEGACY_THEME_PRESETS;
  return THEME_PRESETS.find(theme => theme.id === id) || alternatives.find(theme => theme.id === id) || THEME_PRESETS[0];
}
function agentPaletteColors(agent) {
  const classTheme = agent.follow_class_theme && realmClassById(agent.realm_class)?.default_palette;
  return paletteColorsFor(agent.follow_class_theme ? (classTheme || "realm") : agent.palette);
}

function setAgentFormTheme(agent) {
  const select = document.getElementById("agent-ed-palette");
  const chosen = paletteColorsFor(agent?.palette);
  const saved = savedThemes();
  const options = [...THEME_PRESETS, ...saved];
  if (!options.some(theme => theme.id === chosen.id)) { options.push(chosen); }
  select.replaceChildren(...options.map(theme => new Option(theme.name, theme.id)));
  select.value = chosen.id;
  document.getElementById("agent-ed-follow-theme").checked = Boolean(agent?.follow_class_theme);
  syncAgentFormTheme();
}
function syncAgentFormTheme() {
  const palette = document.getElementById("agent-ed-palette");
  const follow = document.getElementById("agent-ed-follow-theme");
  if (!palette || !follow) { return; }
  document.getElementById("agent-manual-theme").hidden = follow.checked;
  const classId = document.getElementById("agent-ed-class").value;
  const className = realmClassById(classId)?.name || t("agents_no_class");
  const theme = agentPaletteColors({ realm_class: classId, follow_class_theme: follow.checked, palette: palette.value });
  document.getElementById("agent-class-theme-summary").textContent = className + " · " + theme.name;
}
function renderPresetBars() {
  const saved = savedThemes(), presets = [...THEME_PRESETS, ...saved];
  for (const id of ["theme-presets-bar", "onboarding-presets-bar"]) {
    const bar = document.getElementById(id);
    if (!bar) { continue; }
    bar.replaceChildren(...presets.map(preset => {
      const button = document.createElement("button"), swatch = document.createElement("span");
      button.type = "button";
      button.dataset.themePreset = preset.id;
      button.className = "wb-btn wb-btn-sm theme-preset-button";
      button.setAttribute("aria-pressed", "false");
      swatch.setAttribute("aria-hidden", "true");
      swatch.className = "theme-preset-swatch";
      swatch.style.background = "linear-gradient(135deg," + preset.accent + "," + preset.glow + ")";
      button.append(swatch, document.createTextNode(preset.name));
      button.addEventListener("click", () => applyFixedGlobalColors(preset.accent, preset.glow, preset.id));
      return button;
    }));
  }
  const select = document.getElementById("theme-manage-select"), selected = select.value;
  select.replaceChildren(...saved.map(p => new Option(p.name, p.id)));
  if (saved.some(p => p.id === selected)) { select.value = selected; }
  document.getElementById("theme-manage-group").hidden = !saved.length;
  syncFixedThemeControlsUI();
}
function updateThemePreview() {
  const preview = document.getElementById("theme-library-preview");
  const accent = document.getElementById("theme-library-accent").value;
  preview.style.setProperty("--preview-accent", accent);
  preview.style.setProperty("--preview-glow", document.getElementById("theme-library-glow").value);
  preview.style.setProperty("--preview-ink", themeRelativeLuminance(accent) > 0.179 ? "#000000" : "#FFFFFF");
}
function setThemeEditorColors(theme) {
  document.getElementById("theme-library-accent").value = theme.accent;
  document.getElementById("theme-library-glow").value = theme.glow;
  updateThemePreview();
}
function openThemeEditor(theme, onUse) {
  const dialog = document.getElementById("theme-library-dialog");
  if (dialog.open) { return; }
  const name = document.getElementById("theme-library-name"), seed = document.getElementById("theme-library-seed");
  themeEditor = { id: theme?.id || "", onUse, version: areaVersion };
  document.getElementById("theme-library-title").textContent = t(theme ? "themes_edit" : "themes_create");
  document.getElementById("theme-library-status").textContent = "";
  document.getElementById("theme-library-delete").hidden = !theme;
  document.getElementById("theme-library-copy").hidden = !theme;
  document.getElementById("theme-library-use").hidden = Boolean(theme) || !onUse;
  document.getElementById("theme-library-seed-label").hidden = Boolean(theme);
  seed.replaceChildren(...THEME_PRESETS.map(p => new Option(p.name, p.id)));
  seed.value = "millennium";
  name.value = theme?.name || "";
  setThemeEditorColors(theme || paletteColorsFor("millennium"));
  dialog.showModal();
}
function refreshThemeLibrary(config) {
  workspaceConfig.custom_themes = config.custom_themes;
  const selected = savedThemes().find(theme => theme.id === workspaceConfig.theme_selection);
  if (selected) { Object.assign(workspaceConfig, { theme_accent: selected.accent, theme_glow: selected.glow }); }
  renderPresetBars();
  syncThemeFromWorkspace(workspaceConfig, false);
  if (typeof renderAgentRoster === "function") { renderAgentRoster(); }
}

async function writeTheme(deleting = false) {
  if (!themeEditor || themeEditorBusy || (deleting && !themeEditor.id)) { return; }
  const { id, onUse, version } = themeEditor;
  const dialog = document.getElementById("theme-library-dialog"), form = document.getElementById("theme-library-form");
  const status = document.getElementById("theme-library-status");
  const name = document.getElementById("theme-library-name").value.trim();
  if (!deleting && !name) { status.textContent = t("themes_need_name"); document.getElementById("theme-library-name").focus(); return; }
  if (deleting && !await confirmDeletion(t("themes_delete"), t("themes_confirm_delete", { name }), t("themes_delete"))) { return; }
  if (themeEditor?.id !== id || themeEditorBusy) { return; }
  if (version !== areaVersion) { dialog.close(); return; }
  const colors = { name, accent: document.getElementById("theme-library-accent").value, glow: document.getElementById("theme-library-glow").value };
  themeEditorBusy = true;
  Array.from(form.elements).forEach(control => { control.disabled = true; });
  status.textContent = t("themes_saving");
  try {
    const res = await areaFetch("/api/workspace/themes" + (id ? "/" + encodeURIComponent(id) : ""), {
      method: deleting ? "DELETE" : id ? "PATCH" : "POST",
      headers: { "Content-Type": "application/json" },
      body: deleting ? undefined : JSON.stringify(colors),
    });
    const result = await safeJson(res);
    if (!res.ok) { throw new Error(typeof result.detail === "string" ? result.detail : t("themes_save_error")); }
    if (version !== areaVersion) { dialog.close(); return; }
    refreshThemeLibrary(result.config);
    dialog.close();
    if (!deleting && onUse) { onUse(result.theme); }
  } catch (err) {
    status.textContent = err.message || t("themes_save_error");
  } finally {
    themeEditorBusy = false;
    Array.from(form.elements).forEach(control => { control.disabled = false; });
    if (dialog.open) { (deleting ? document.getElementById("theme-library-delete") : document.getElementById("theme-library-save")).focus(); }
  }
}

function bindThemeLibrary() {
  const dialog = document.getElementById("theme-library-dialog"), form = document.getElementById("theme-library-form");
  dialog.addEventListener("cancel", event => { if (themeEditorBusy) { event.preventDefault(); } });
  dialog.addEventListener("close", () => { themeEditor = null; });
  form.addEventListener("submit", event => {
    if (event.submitter?.formMethod === "dialog") { return; }
    event.preventDefault();
    writeTheme();
  });
  for (const id of ["theme-library-accent", "theme-library-glow"]) {
    document.getElementById(id).addEventListener("input", updateThemePreview);
  }
  document.getElementById("theme-library-seed").addEventListener("change", event => {
    setThemeEditorColors(paletteColorsFor(event.target.value));
    document.getElementById("theme-library-use").hidden = event.target.value !== "millennium" || !themeEditor.onUse;
  });
  document.getElementById("theme-library-delete").addEventListener("click", () => writeTheme(true));
  document.getElementById("theme-library-copy").addEventListener("click", () => {
    themeEditor.id = "";
    document.getElementById("theme-library-title").textContent = t("themes_create");
    document.getElementById("theme-library-delete").hidden = true;
    document.getElementById("theme-library-copy").hidden = true;
    document.getElementById("theme-library-status").textContent = "";
    const name = document.getElementById("theme-library-name");
    name.value = "";
    name.focus();
  });
  document.getElementById("theme-library-use").addEventListener("click", () => {
    const { onUse } = themeEditor;
    dialog.close();
    onUse(paletteColorsFor("millennium"));
  });
  document.getElementById("theme-create-btn").addEventListener("click", () => openThemeEditor(null, syncAgentPalette ? null : theme => applyFixedGlobalColors(theme.accent, theme.glow, theme.id)));
  document.getElementById("theme-edit-btn").addEventListener("click", () => {
    const selected = document.getElementById("theme-manage-select").value;
    const theme = savedThemes().find(item => item.id === selected);
    if (theme) { openThemeEditor(theme); }
  });
  const updateAgentTheme = () => {
    document.getElementById("agent-ed-raw").dataset.synced = "0";
    syncAgentFormTheme();
  };
  for (const id of ["agent-ed-follow-theme", "agent-ed-palette"]) {
    document.getElementById(id).addEventListener("change", updateAgentTheme);
  }
  document.getElementById("agent-create-theme").addEventListener("click", () => openThemeEditor(null, theme => {
    setAgentFormTheme({ palette: theme.id });
    document.getElementById("agent-ed-palette").dispatchEvent(new Event("change", { bubbles: true }));
  }));
}
"""
