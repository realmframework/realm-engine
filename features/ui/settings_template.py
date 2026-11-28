"""Codex/Antigravity-style Full-Canvas 2-Column Settings with 8 bite-sized sections & live search."""

from core.version import APP_VERSION
from features.ui import icons as ic
from features.ui.appearance_template import APPEARANCE_FIELDS, RESET_ALL_PANEL
from features.ui.compliance_template import COMPLIANCE_HTML
from features.ui.decisions_template import DECISION_MODELS_PANEL
from features.ui.everyday_template import (
    COMPANION_PANEL,
    DESKTOP_APP_PANEL,
    DUAL_SPEED_PANEL,
    OFFLINE_VOICE_PANEL,
)
from features.ui.experience_template import BACKUP_PANEL
from features.ui.local_ai_template import BUILTIN_AI_SETTINGS_PANEL
from features.ui.settings_panels_template import (
    AI_PROVIDERS_FIELDS,
    LOCAL_API_FIELDS,
    PIPELINE_HELP,
    RAG_FIELDS,
    VOICE_SETTINGS_FIELDS,
)
from features.ui.setup_template import BUDGET_PANEL_HTML
from features.ui.update_routes import RELEASES_URL

_UPDATES_PANEL = (
    '<section class="rounded-xl border border-white/10 p-4 text-sm" aria-labelledby="update-installed">'
    '<h4 id="update-installed" class="font-medium"><span data-i18n="update_installed">Installed version</span> '
    f'<span class="font-mono">{APP_VERSION}</span></h4>'
    '<p id="update-privacy" class="mt-2 text-[#A0B0C8]" data-i18n="update_privacy">Checking contacts GitHub for public '
    'release information. Strict Local-Only Lock blocks checks.</p>'
    '<div class="flex flex-wrap items-center gap-3 mt-4">'
    '<button id="update-check-btn" type="button" data-i18n="update_check" aria-describedby="update-privacy" class="wb-btn wb-btn-primary">Check for Updates</button>'
    f'<a id="update-release-notes" href="{RELEASES_URL}" rel="noopener noreferrer" target="_blank" class="wb-btn" data-i18n="update_notes">Release notes ↗</a>'
    '<a id="update-download" hidden rel="noopener noreferrer" target="_blank" class="wb-btn"></a></div>'
    '<p id="update-status" role="status" class="text-[#A0B0C8] mt-3"></p></section>'
)

_AI_HUB_BODY: str = (
    '<div id="ai-subnav" role="group" aria-label="AI and Models sections" class="ai-subnav">'
    '<button type="button" data-ai-sub="providers" aria-pressed="true">Providers &amp; Keys</button>'
    '<button type="button" data-ai-sub="decisions" aria-pressed="false">Decision Models</button>'
    '<button type="button" data-ai-sub="routing" aria-pressed="false">Routing &amp; Budgets</button>'
    "</div>"
    f'<div id="ai-subpane-providers" data-ai-subpane="providers" class="flex flex-col gap-4">{AI_PROVIDERS_FIELDS}</div>'
    f'<div id="ai-subpane-decisions" data-ai-subpane="decisions" hidden class="flex flex-col gap-4">{DECISION_MODELS_PANEL}</div>'
    f'<div id="ai-subpane-routing" data-ai-subpane="routing" hidden class="flex flex-col gap-4">{DUAL_SPEED_PANEL}{BUDGET_PANEL_HTML}</div>'
)

WORKSPACE_FIELDS: str = r"""    <div class="flex flex-col gap-4 text-sm">
      <div class="flex flex-col gap-1.5">
        <span data-i18n="language_label" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Interface Language</span>
        <div role="group" aria-label="Interface Language" class="grid grid-cols-3 gap-1.5 bg-[#04060F] p-1 rounded-xl border border-[rgba(238,242,248,0.10)]">
          <button type="button" data-lang-choice="en" aria-pressed="true" class="py-1.5 px-3 rounded-lg text-xs font-medium transition bg-[#4BB8E8] text-[#04060F]">English</button>
          <button type="button" data-lang-choice="de" aria-pressed="false" class="py-1.5 px-3 rounded-lg text-xs font-medium transition text-[#A0B0C8] hover:text-[#EEF2F8]">Deutsch</button>
          <button type="button" data-lang-choice="es" aria-pressed="false" class="py-1.5 px-3 rounded-lg text-xs font-medium transition text-[#A0B0C8] hover:text-[#EEF2F8]">Español</button>
        </div>
      </div>
      <div class="flex items-center justify-between pt-3 border-t border-[rgba(238,242,248,0.08)]"><span data-i18n="tab_workspace" class="text-xs uppercase tracking-wider text-[#738196] font-mono">Workspace</span><button id="cfg-new-folder-btn" type="button" data-i18n="new_area_btn" class="text-xs text-[#4BB8E8] hover:underline">+ New Workspace</button></div>
      <label class="flex flex-col gap-1"><span data-i18n="workspace_title" class="text-xs text-[#A0B0C8]">Workspace Title</span><input id="cfg-app-title" type="text" value="My Knowledge Base" class="bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-3 py-1.5 text-sm text-[#EEF2F8] outline-none" /></label>
      <div class="flex flex-col gap-1"><label for="cfg-folder-select" data-i18n="knowledge_folder" class="text-xs text-[#A0B0C8]">Knowledge Folder</label><select id="cfg-folder-select" class="bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-3 py-1.5 text-sm font-mono text-[#EEF2F8] outline-none cursor-pointer"></select><input id="cfg-knowledge-dir" type="text" value="" aria-label="New folder name" placeholder="new_folder_name" class="hidden bg-[#04060F] border border-[rgba(238,242,248,0.12)] focus:border-[#4BB8E8] rounded-lg px-3 py-1.5 text-sm font-mono text-[#EEF2F8] outline-none" /><span id="cfg-folder-helper" data-i18n="folder_saved_generic" class="text-xs font-mono text-[#738196]">Saved locally in your active workspace folder</span></div>
      <div class="flex items-center justify-between gap-2 pt-1 flex-wrap"><div class="flex items-center gap-2 flex-wrap"><button id="settings-link-vault-btn" type="button" data-i18n="open_vault" class="px-3 py-1.5 rounded-xl bg-[#4BB8E8]/15 border border-[#4BB8E8]/40 hover:bg-[#4BB8E8]/25 text-xs font-medium text-[#4BB8E8] transition">Link Local Folder…</button><button id="settings-reveal-folder-btn" type="button" data-i18n-reveal class="px-3 py-1.5 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.14)] hover:border-[#4BB8E8] text-xs font-medium text-[#A0B0C8] hover:text-[#EEF2F8] transition">Show in Finder</button><button id="settings-sync-folder-btn" type="button" data-i18n="sync_folder" class="px-3 py-1.5 rounded-xl bg-[#04060F] border border-[rgba(238,242,248,0.14)] hover:border-[#4BB8E8] text-xs font-medium text-[#A0B0C8] hover:text-[#EEF2F8] transition">↻ Sync Folder</button></div><div class="flex items-center gap-2"><span id="workspace-status" class="text-xs text-[#738196]"></span><button id="save-workspace-btn" type="button" data-i18n="save" class="px-4 py-1.5 rounded-xl bg-[#4BB8E8] text-[#04060F] font-semibold text-xs hover:brightness-110 transition">Save</button></div></div>
      <div class="flex items-center justify-between gap-3 pt-4 mt-1 border-t border-[rgba(238,242,248,0.08)]"><div><div data-i18n="mod_hub_title" class="text-sm font-medium text-[#EEF2F8]">Modules Hub</div><div id="settings-modules-summary" data-i18n="mod_sum_core" class="text-xs text-[#A0B0C8] mt-0.5">No optional modules enabled — enable any of 12 studios or a Starter Pack anytime.</div></div><button id="settings-open-modules-btn" type="button" data-i18n="mod_manage_btn" class="shrink-0 px-3 py-1.5 rounded-xl bg-[#04060F] border border-[#4BB8E8]/40 text-xs font-medium text-[#4BB8E8] hover:bg-[#4BB8E8]/10 transition">Manage Modules</button></div>
    </div>"""


def _nav_btn(tab: str, i18n: str, label: str, icon: str, selected: bool = False) -> str:
    sel = "true" if selected else "false"
    ti = "0" if selected else "-1"
    return (
        f'<button id="settings-tab-{tab}" type="button" role="tab" aria-selected="{sel}" '
        f'aria-controls="settings-panel-{tab}" tabindex="{ti}" data-settings-tab="{tab}" '
        f'class="cfg-nav-btn">{icon}<span data-i18n="{i18n}">{label}</span></button>'
    )


def _panel(tab: str, title_i18n: str, title: str, sub_i18n: str, sub: str, body: str, hidden: bool = True) -> str:
    hid = " hidden" if hidden else ""
    return (
        f'<section id="settings-panel-{tab}" role="tabpanel" aria-labelledby="settings-tab-{tab}"{hid}>'
        f'<div class="cfg-page-head"><h3 class="cfg-page-title" data-i18n="{title_i18n}">{title}</h3>'
        f'<p class="cfg-page-sub" data-i18n="{sub_i18n}">{sub}</p></div>'
        f'<div class="flex flex-col gap-5">{body}</div></section>'
    )


SETTINGS_HTML: str = (
    '<dialog id="settings-modal" aria-labelledby="settings-modal-title" class="bg-[#0B1020] text-[#EEF2F8]">'
    '<aside class="cfg-rail" aria-label="Settings navigation">'
    '<div class="cfg-rail-head">'
    f'<button id="close-settings-modal" autofocus type="button" aria-label="Back to workspace" class="cfg-back-btn">{ic.ICON_BACK}<span data-i18n="canvas_back">Back</span></button>'
    '<h2 id="settings-modal-title" data-i18n="settings" class="text-sm font-semibold text-[#EEF2F8] m-0">Settings</h2>'
    "</div>"
    '<div class="cfg-search-wrap">'
    f'<span class="cfg-search-ico">{ic.ICON_SEARCH}</span>'
    '<input id="settings-search-input" type="search" autocomplete="off" spellcheck="false" aria-label="Search settings" '
    'placeholder="Search settings…" data-i18n-placeholder="cfg_search_ph" class="cfg-search-inp" />'
    "</div>"
    '<div id="settings-tabs" role="tablist" aria-orientation="vertical" aria-label="Settings sections" class="cfg-nav">'
    '<span class="cfg-group-lbl" data-cfg-group="ws" data-i18n="cfg_grp_ws">Workspace</span>'
    + _nav_btn("workspace", "cfg_nav_general", "General", ic.ICON_HOME, selected=True)
    + _nav_btn("appearance", "tab_appearance", "Appearance", ic.ICON_PALETTE)
    + _nav_btn("desktop", "cfg_nav_desktop", "Desktop &amp; Shortcuts", ic.ICON_MONITOR)
    + _nav_btn("updates", "update_title", "Updates", ic.ICON_ARCHIVE)
    + '<span class="cfg-group-lbl" data-cfg-group="ai" data-i18n="cfg_grp_ai">Intelligence</span>'
    + _nav_btn("ai", "cfg_nav_ai", "AI &amp; Models", ic.ICON_COPILOT)
    + _nav_btn("local-ai", "lai_title", "Built-in Private AI", ic.ICON_SHIELD)
    + _nav_btn("voice", "cfg_nav_voice", "Voice &amp; Audio", ic.ICON_VOICE)
    + _nav_btn("rag", "tab_rag", "RAG &amp; Search", ic.ICON_SEARCH)
    + '<span class="cfg-group-lbl" data-cfg-group="priv" data-i18n="cfg_grp_priv">Privacy &amp; Data</span>'
    + _nav_btn("privacy", "tab_privacy", "Privacy &amp; GDPR Audit", ic.ICON_SHIELD)
    + _nav_btn("backup", "cfg_nav_backup", "Companion &amp; Backup", ic.ICON_ARCHIVE)
    + "</div>"
    '<div class="cfg-rail-foot">'
    f'<button id="settings-open-guide-btn" type="button" class="cfg-nav-btn">{ic.ICON_HELP}<span data-i18n="quick_guide_link">Quick Guide</span></button>'
    f'<button id="open-onboarding-btn" type="button" class="cfg-nav-btn">{ic.ICON_COPILOT}<span data-i18n="setup_wizard">Setup Wizard</span></button>'
    "</div></aside>"
    '<div id="settings-body" class="settings-body cfg-content"><div class="cfg-content-inner">'
    '<p id="settings-search-empty" hidden class="cfg-search-empty" data-i18n="cfg_search_empty">No matching settings found.</p>'
    + _panel("workspace", "cfg_nav_general", "General", "cfg_sub_general", "Language, active workspace folder, and optional modules.", WORKSPACE_FIELDS, hidden=False)
    + _panel("appearance", "tab_appearance", "Appearance", "cfg_sub_appearance", "Logo, light or dark theme, colors, and reading comfort.", APPEARANCE_FIELDS)
    + _panel("desktop", "cfg_nav_desktop", "Desktop &amp; Shortcuts", "cfg_sub_desktop", "Menu bar presence, login startup, and keyboard shortcut preferences.", DESKTOP_APP_PANEL)
    + _panel("updates", "update_title", "Updates", "update_sub", "Check for a new version of REALM Engine and open its installer in your browser.", _UPDATES_PANEL)
    + _panel("ai", "cfg_nav_ai", "AI &amp; Models", "cfg_sub_ai", "Scalable provider directory, local & cloud API keys, System One decision models, and cloud budget guard.", _AI_HUB_BODY)
    + _panel("local-ai", "lai_title", "Built-in Private AI", "local_ai_manage_desc", "Manage the models and runtime installed on this computer.", BUILTIN_AI_SETTINGS_PANEL)
    + _panel("voice", "cfg_nav_voice", "Voice &amp; Audio", "cfg_sub_voice", "Spoken answers, hands-free voice loop, and offline Whisper dictation.", VOICE_SETTINGS_FIELDS + OFFLINE_VOICE_PANEL)
    + _panel("rag", "tab_rag", "RAG &amp; Search", "cfg_sub_rag", "Hybrid search parameters, Eco Mode, and opt-in web search.", RAG_FIELDS + PIPELINE_HELP)
    + _panel("privacy", "tab_privacy", "Privacy &amp; GDPR Audit", "cfg_sub_privacy", "Strict Local-Only Lock, live vault audit, scrubber, and local API bridge.", COMPLIANCE_HTML + LOCAL_API_FIELDS)
    + _panel("backup", "cfg_nav_backup", "Companion &amp; Backup", "cfg_sub_backup", "Private LAN/Tailscale mobile pairing, ZIP backups, and safe defaults reset.", COMPANION_PANEL + BACKUP_PANEL + RESET_ALL_PANEL)
    + "</div></div></dialog>"
)
