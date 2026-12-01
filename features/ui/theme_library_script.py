"""The shared theme library, agent theme controls, and accessible palette editor."""

import json

from core.theme_catalog import (
    AURA_EFFECTS,
    BUILTIN_EFFECTS,
    BUILTIN_THEMES,
    TOUCH_EFFECTS,
)
from core.visual_identity import AGENT_ID_ALIASES, THEME_ALIASES


def _theme_json(presets: tuple[tuple[str, str, str, str], ...]) -> str:
    return json.dumps([
        {"id": key, "name": name, "accent": accent, "glow": glow, "is_built_in": True,
         "atmosphere_effect": BUILTIN_EFFECTS[key][0], "surface_effect": BUILTIN_EFFECTS[key][1]}
        for key, name, accent, glow in presets
    ])


THEME_LIBRARY_SCRIPT = r"""
const THEME_PRESETS = __BUILTIN_THEME_DATA__;
const THEME_ALIASES = __THEME_ALIASES__, AGENT_ID_ALIASES = __AGENT_ID_ALIASES__;
const AURA_EFFECT_CATALOG = __AURA_CATALOG__, TOUCH_EFFECT_CATALOG = __TOUCH_CATALOG__;
let themeEditor = null, themeEditorBusy = false;

const THEME_SEEDS = [
  ["Acid Noir", "#A3E635", "#7C3AED", "radar", "crosshairs"],
  ["Arctic Copper", "#38BDF8", "#FB923C", "lava", "embers"],
  ["Obsidian Gold", "#FBBF24", "#F43F5E", "halo", "ripples"],
  ["Neon Tokyo", "#22D3EE", "#E879F9", "waves", "equalizer"],
  ["Deep Cosmos", "#818CF8", "#2DD4BF", "nebula", "starfield"],
].map(([name, accent, glow, atmosphere_effect, surface_effect]) => ({ name, accent, glow, atmosphere_effect, surface_effect }));
const AMBIENT_OPTIONS = [
  ["aura", "atmosphere_effect", "atmosphere_override", AURA_EFFECT_CATALOG],
  ["field", "surface_effect", "surface_override", TOUCH_EFFECT_CATALOG],
];

function savedThemes() {
  const themes = workspaceConfig?.custom_themes;
  return Array.isArray(themes) ? themes.filter(theme =>
    /^[a-z0-9_]{1,32}$/.test(theme.id) && !Object.hasOwn(THEME_ALIASES, theme.id) &&
    !THEME_PRESETS.some(preset => preset.id === theme.id) &&
    /^#[\da-f]{6}$/i.test(theme.accent) && /^#[\da-f]{6}$/i.test(theme.glow)) : [];
}
function findTheme(id) {
  const key = Object.hasOwn(THEME_ALIASES, id) ? THEME_ALIASES[id] : id;
  return THEME_PRESETS.find(theme => theme.id === key) || savedThemes().find(theme => theme.id === key);
}
function paletteColorsFor(id) { return findTheme(id) || THEME_PRESETS[0]; }
function activeAppearanceTheme() {
  if (syncAgentPalette) { return agentPaletteColors(activeAgentObj() || {}); }
  return paletteColorsFor(workspaceConfig.theme_selection);
}
function syncAmbientLayerControls(theme) {
  for (const [id, field, pref, catalog] of AMBIENT_OPTIONS) {
    const select = document.getElementById("ambient-" + id + "-override");
    if (!select) { continue; }
    const defaultLabel = catalog.find(([key]) => key === theme[field])?.[1] || "Off";
    if (!select.options.length) { continue; }
    select.options[0].textContent = t("themes_layer_default", { effect: defaultLabel });
    select.value = workspaceConfig[pref] || "";
    select.disabled = !document.getElementById("theme-ambient-toggle").checked;
  }
}
function bindAmbientLayerControls() {
  for (const [id, , pref, catalog] of AMBIENT_OPTIONS) {
    const select = document.getElementById("ambient-" + id + "-override");
    select.append(new Option("", ""), ...catalog.map(([key, label]) => new Option(label, key)));
    select.addEventListener("change", () => {
      workspaceConfig[pref] = select.value;
      refreshAmbientPalette();
      persistAppearancePatch({ [pref]: select.value });
    });
  }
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
  const classTheme = realmClassById(agent?.realm_class)?.default_palette || "realm";
  document.getElementById("agent-ed-follow-theme").checked = agent?.follow_class_theme ?? (chosen.id === classTheme);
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
function readThemeEditor() {
  const draft = {};
  for (const field of ["name", "accent", "glow"]) {
    draft[field] = document.getElementById("theme-library-" + field).value.trim();
  }
  for (const [id, field] of AMBIENT_OPTIONS) {
    draft[field] = document.querySelector('#theme-' + id + '-chips input:checked').value;
  }
  return draft;
}
function updateThemePreview() {
  const draft = readThemeEditor(), preview = document.getElementById("theme-library-preview");
  preview.style.setProperty("--preview-accent", draft.accent);
  preview.style.setProperty("--preview-glow", draft.glow);
  for (const [id, field, , catalog] of AMBIENT_OPTIONS) {
    document.getElementById("theme-" + id + "-description").textContent = catalog.find(([key]) => key === draft[field])[2];
  }
  showAmbientThemePreview(draft);
}
function setThemeEditorColors(theme) {
  document.getElementById("theme-library-accent").value = theme.accent;
  document.getElementById("theme-library-glow").value = theme.glow;
  for (const [id, field, , catalog] of AMBIENT_OPTIONS) {
    const inputs = document.getElementById("theme-" + id + "-chips").querySelectorAll("input");
    const value = catalog.some(([key]) => key === theme[field]) ? theme[field] : "none";
    inputs.forEach(input => { input.checked = input.value === value; });
  }
  updateThemePreview();
}
function themeEditorSeeds() { return [paletteColorsFor("millennium"), ...THEME_SEEDS]; }
function openThemeEditor(theme, onUse) {
  const dialog = document.getElementById("theme-library-dialog");
  if (dialog.open) { return; }
  themeEditor = { id: theme?.id || "", onUse, version: areaVersion };
  document.getElementById("theme-library-title").textContent = t(theme ? "themes_edit" : "themes_create");
  document.getElementById("theme-library-save").textContent = t(theme ? "themes_update" : "themes_save");
  document.getElementById("theme-library-status").textContent = "";
  document.getElementById("theme-library-delete").hidden = !theme;
  document.getElementById("theme-library-copy").hidden = !theme;
  document.getElementById("theme-library-name").value = theme?.name || "";
  document.getElementById("theme-library-seed").value = theme ? "" : "0";
  dialog.showModal();
  setThemeEditorColors(theme || paletteColorsFor("millennium"));
}
function shuffleThemeHarmony() {
  const hue = Math.random() * 360, gap = 95 + Math.random() * 130;
  const pick = catalog => catalog[1 + Math.floor(Math.random() * (catalog.length - 1))][0];
  document.getElementById("theme-library-seed").value = "";
  setThemeEditorColors({
    accent: hslToHex(hue, 0.72 + Math.random() * 0.22, 0.58 + Math.random() * 0.14),
    glow: hslToHex(hue + gap, 0.75 + Math.random() * 0.22, 0.52 + Math.random() * 0.14),
    atmosphere_effect: pick(AURA_EFFECT_CATALOG), surface_effect: pick(TOUCH_EFFECT_CATALOG),
  });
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
  const colors = readThemeEditor();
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
  dialog.addEventListener("close", () => { closeAmbientThemePreview(); themeEditor = null; });
  form.addEventListener("submit", event => {
    if (event.submitter?.formMethod === "dialog") { return; }
    event.preventDefault();
    writeTheme();
  });
  for (const id of ["theme-library-accent", "theme-library-glow"]) {
    document.getElementById(id).addEventListener("input", updateThemePreview);
  }
  for (const [id, , , catalog] of AMBIENT_OPTIONS) {
    const group = document.getElementById("theme-" + id + "-chips");
    group.replaceChildren(...catalog.map(([key, label]) => {
      const chip = document.createElement("label"), input = document.createElement("input"), text = document.createElement("span");
      chip.className = "theme-effect-chip";
      input.type = "radio"; input.name = "theme-" + id; input.value = key;
      text.textContent = label;
      chip.append(input, text);
      return chip;
    }));
    group.addEventListener("change", updateThemePreview);
  }
  const seed = document.getElementById("theme-library-seed");
  const placeholder = new Option("—", ""); placeholder.disabled = true;
  seed.append(placeholder, ...themeEditorSeeds().map((theme, i) => new Option(theme.name, String(i))));
  seed.addEventListener("change", () => setThemeEditorColors(themeEditorSeeds()[Number(seed.value)]));
  document.getElementById("theme-library-shuffle").addEventListener("click", shuffleThemeHarmony);
  bindAmbientLayerControls();
  syncAmbientLayerControls(activeAppearanceTheme());
  document.getElementById("theme-library-delete").addEventListener("click", () => writeTheme(true));
  document.getElementById("theme-library-copy").addEventListener("click", () => {
    themeEditor.id = "";
    document.getElementById("theme-library-save").textContent = t("themes_save");
    document.getElementById("theme-library-title").textContent = t("themes_create");
    document.getElementById("theme-library-delete").hidden = true;
    document.getElementById("theme-library-copy").hidden = true;
    document.getElementById("theme-library-status").textContent = "";
    const name = document.getElementById("theme-library-name");
    name.value = "";
    name.focus();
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
    setAgentFormTheme({ palette: theme.id, follow_class_theme: false });
    document.getElementById("agent-ed-palette").dispatchEvent(new Event("change", { bubbles: true }));
  }));
}
"""

THEME_LIBRARY_SCRIPT = THEME_LIBRARY_SCRIPT.replace("__BUILTIN_THEME_DATA__", _theme_json(BUILTIN_THEMES))
for placeholder, data in {
    "__THEME_ALIASES__": THEME_ALIASES, "__AGENT_ID_ALIASES__": AGENT_ID_ALIASES,
    "__AURA_CATALOG__": AURA_EFFECTS, "__TOUCH_CATALOG__": TOUCH_EFFECTS,
}.items():
    THEME_LIBRARY_SCRIPT = THEME_LIBRARY_SCRIPT.replace(placeholder, json.dumps(data))
