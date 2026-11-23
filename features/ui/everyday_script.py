"""Client controller for Everyday Power Pack Settings (Desktop Tray/Login, Offline Voice, Companion)."""

EVERYDAY_SCRIPT: str = r"""
function syncEverydaySettingsUI() {
  const cfg = typeof workspaceConfig !== "undefined" && workspaceConfig ? workspaceConfig : {};
  const tray = document.getElementById("cfg-tray-toggle");
  const login = document.getElementById("cfg-login-toggle");
  if (tray) { tray.checked = Boolean(cfg.minimize_to_tray); }
  if (login) { login.checked = Boolean(cfg.launch_at_login); }
}

function bindEverydayUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const st = document.getElementById("desk-bg-status");
  const bindToggle = function (id, key) {
    const el = document.getElementById(id);
    if (!el) { return; }
    el.addEventListener("change", async function () {
      const patch = {}; patch[key] = Boolean(el.checked);
      if (typeof persistAppearancePatch === "function") {
        await persistAppearancePatch(patch);
        if (st) { st.textContent = t("desk_saved_ok"); }
      }
    });
  };
  bindToggle("cfg-tray-toggle", "minimize_to_tray");
  bindToggle("cfg-login-toggle", "launch_at_login");
  const setBtn = document.getElementById("open-settings-btn");
  if (setBtn) { setBtn.addEventListener("click", syncEverydaySettingsUI); }
  syncEverydaySettingsUI();
}
"""
