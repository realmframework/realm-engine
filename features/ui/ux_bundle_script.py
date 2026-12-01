"""Aggregator bundling modular UX scripts so script.py stays well below its line ceiling."""

from features.ui.agent_builder_script import AGENT_BUILDER_SCRIPT
from features.ui.agent_save_script import AGENT_SAVE_SCRIPT
from features.ui.agent_verbosity_script import AGENT_VERBOSITY_SCRIPT
from features.ui.agent_voice_script import AGENT_VOICE_SCRIPT
from features.ui.api_lab_script import API_LAB_SCRIPT
from features.ui.browser_frames_script import BROWSER_FRAMES_SCRIPT
from features.ui.browser_history_script import BROWSER_HISTORY_SCRIPT
from features.ui.browser_script import BROWSER_SCRIPT
from features.ui.browser_tabs_script import BROWSER_TABS_SCRIPT
from features.ui.browser_vault_script import BROWSER_VAULT_SCRIPT
from features.ui.channels_script import CHANNELS_SCRIPT
from features.ui.code_highlight_script import CODE_HIGHLIGHT_SCRIPT
from features.ui.comfort_script import COMFORT_SCRIPT
from features.ui.command_script import COMMAND_SCRIPT
from features.ui.copilot_controls_script import COPILOT_CONTROLS_SCRIPT
from features.ui.copilot_extras_script import COPILOT_EXTRAS_SCRIPT
from features.ui.copilot_script import COPILOT_SCRIPT
from features.ui.decisions_script import DECISIONS_SCRIPT
from features.ui.default_answer_format_script import DEFAULT_ANSWER_FORMAT_SCRIPT
from features.ui.dev_services_script import DEV_SERVICES_SCRIPT
from features.ui.diff_tab_script import DIFF_TAB_SCRIPT
from features.ui.eco_sync_script import ECO_SYNC_SCRIPT
from features.ui.editor_script import EDITOR_SCRIPT
from features.ui.everyday_script import EVERYDAY_SCRIPT
from features.ui.file_explorer_script import FILE_EXPLORER_SCRIPT
from features.ui.file_tab_script import FILE_TAB_SCRIPT
from features.ui.finance_script import FINANCE_SCRIPT
from features.ui.focus_script import FOCUS_SCRIPT
from features.ui.forge_creator_script import FORGE_CREATOR_SCRIPT
from features.ui.forge_script import FORGE_SCRIPT
from features.ui.git_sidebar_script import GIT_SIDEBAR_SCRIPT
from features.ui.guide_script import GUIDE_SCRIPT
from features.ui.harness_controls_script import HARNESS_CONTROLS_SCRIPT
from features.ui.harness_script import HARNESS_SCRIPT
from features.ui.health_calendar_script import HEALTH_CALENDAR_SCRIPT
from features.ui.health_script import HEALTH_SCRIPT
from features.ui.ide_actions_script import IDE_ACTIONS_SCRIPT
from features.ui.impact_script import IMPACT_SCRIPT
from features.ui.inspector_copilot_script import INSPECTOR_COPILOT_SCRIPT
from features.ui.live_voice_script import LIVE_VOICE_SCRIPT
from features.ui.local_ai_script import LOCAL_AI_SCRIPT
from features.ui.memory_script import MEMORY_SCRIPT
from features.ui.mention_script import MENTION_SCRIPT
from features.ui.modules_script import MODULES_SCRIPT
from features.ui.person_card_script import PERSON_CARD_SCRIPT
from features.ui.power_script import POWER_SCRIPT
from features.ui.prog_script import PROG_SCRIPT
from features.ui.provider_cards_script import PROVIDER_CARDS_SCRIPT
from features.ui.provider_models_script import PROVIDER_MODELS_SCRIPT
from features.ui.realm_classes_script import REALM_CLASSES_SCRIPT
from features.ui.req_script import REQ_SCRIPT
from features.ui.routines_script import ROUTINES_SCRIPT
from features.ui.seo_script import SEO_SCRIPT
from features.ui.shell_script import SHELL_SCRIPT
from features.ui.social_carousel_script import SOCIAL_CAROUSEL_SCRIPT
from features.ui.social_reels_script import SOCIAL_REELS_SCRIPT
from features.ui.social_script import SOCIAL_SCRIPT
from features.ui.split_script import SPLIT_SCRIPT
from features.ui.study_script import STUDY_SCRIPT
from features.ui.tab_drag_script import TAB_DRAG_SCRIPT
from features.ui.terminal_script import TERMINAL_SCRIPT
from features.ui.terminal_snippets_script import TERMINAL_SNIPPETS_SCRIPT
from features.ui.trust_pack_script import TRUST_PACK_SCRIPT
from features.ui.unsaved_guard_script import UNSAVED_GUARD_SCRIPT
from features.ui.voice_control_script import VOICE_CONTROL_SCRIPT
from features.ui.work_board_script import WORK_BOARD_SCRIPT
from features.ui.workbench_tabs_script import WORKBENCH_TABS_SCRIPT
from features.ui.workflow_canvas_script import WORKFLOW_CANVAS_SCRIPT
from features.ui.workflow_layout_script import WORKFLOW_LAYOUT_SCRIPT
from features.ui.workflow_run_script import WORKFLOW_RUN_SCRIPT
from features.ui.workflow_script import WORKFLOW_SCRIPT
from features.ui.workspace_session_script import WORKSPACE_SESSION_SCRIPT
from features.ui.workspace_surface_script import WORKSPACE_SURFACE_SCRIPT

UX_BUNDLE_SCRIPT: str = (
    COMFORT_SCRIPT
    + COMMAND_SCRIPT
    + MENTION_SCRIPT
    + EDITOR_SCRIPT
    + WORKFLOW_SCRIPT
    + STUDY_SCRIPT
    + ECO_SYNC_SCRIPT
    + POWER_SCRIPT
    + GUIDE_SCRIPT
    + AGENT_BUILDER_SCRIPT
    + AGENT_VERBOSITY_SCRIPT
    + WORK_BOARD_SCRIPT
    + SPLIT_SCRIPT
    + FOCUS_SCRIPT
    + IMPACT_SCRIPT
    + WORKFLOW_CANVAS_SCRIPT
    + WORKFLOW_LAYOUT_SCRIPT
    + WORKFLOW_RUN_SCRIPT
    + SHELL_SCRIPT
    + TAB_DRAG_SCRIPT
    + WORKBENCH_TABS_SCRIPT
    + FILE_EXPLORER_SCRIPT
    + CODE_HIGHLIGHT_SCRIPT
    + FILE_TAB_SCRIPT
    + DIFF_TAB_SCRIPT
    + GIT_SIDEBAR_SCRIPT
    + INSPECTOR_COPILOT_SCRIPT
    + IDE_ACTIONS_SCRIPT
    + TERMINAL_SCRIPT
    + TERMINAL_SNIPPETS_SCRIPT
    + UNSAVED_GUARD_SCRIPT
    + COPILOT_CONTROLS_SCRIPT
    + COPILOT_EXTRAS_SCRIPT
    + COPILOT_SCRIPT
    + LOCAL_AI_SCRIPT
    + MODULES_SCRIPT
    + MEMORY_SCRIPT
    + FORGE_SCRIPT
    + FORGE_CREATOR_SCRIPT
    + HEALTH_CALENDAR_SCRIPT
    + HEALTH_SCRIPT
    + REQ_SCRIPT
    + SEO_SCRIPT
    + PROG_SCRIPT
    + DEV_SERVICES_SCRIPT
    + API_LAB_SCRIPT
    + BROWSER_TABS_SCRIPT
    + BROWSER_FRAMES_SCRIPT
    + BROWSER_HISTORY_SCRIPT
    + BROWSER_SCRIPT
    + BROWSER_VAULT_SCRIPT
    + CHANNELS_SCRIPT
    + SOCIAL_CAROUSEL_SCRIPT
    + SOCIAL_REELS_SCRIPT
    + SOCIAL_SCRIPT
    + FINANCE_SCRIPT
    + TRUST_PACK_SCRIPT
    + EVERYDAY_SCRIPT
    + AGENT_SAVE_SCRIPT
    + DEFAULT_ANSWER_FORMAT_SCRIPT
    + AGENT_VOICE_SCRIPT
    + VOICE_CONTROL_SCRIPT
    + LIVE_VOICE_SCRIPT
    + PROVIDER_MODELS_SCRIPT
    + PROVIDER_CARDS_SCRIPT
    + DECISIONS_SCRIPT
    + PERSON_CARD_SCRIPT
    + ROUTINES_SCRIPT
    + REALM_CLASSES_SCRIPT
    + HARNESS_CONTROLS_SCRIPT
    + HARNESS_SCRIPT
    + WORKSPACE_SESSION_SCRIPT
    + WORKSPACE_SURFACE_SCRIPT
    + r"""
function bindAllUXBundles() {
  for (const fn of [
    typeof bindComfortControls === "function" && bindComfortControls,
    typeof bindCommandUX === "function" && bindCommandUX,
    typeof bindMentionUX === "function" && bindMentionUX,
    typeof bindEditorUX === "function" && bindEditorUX,
    typeof bindWorkflowUX === "function" && bindWorkflowUX,
    typeof bindStudyUX === "function" && bindStudyUX,
    typeof bindEcoSyncUX === "function" && bindEcoSyncUX,
    typeof bindPowerUX === "function" && bindPowerUX,
    typeof bindGuideUX === "function" && bindGuideUX,
    typeof bindAgentBuilderUX === "function" && bindAgentBuilderUX,
    typeof bindAgentVerbosityUX === "function" && bindAgentVerbosityUX,
    typeof bindWorkBoardUX === "function" && bindWorkBoardUX,
    typeof bindSplitUX === "function" && bindSplitUX,
    typeof bindFocusUX === "function" && bindFocusUX,
    typeof bindImpactUX === "function" && bindImpactUX,
    typeof bindWorkflowStudioUX === "function" && bindWorkflowStudioUX,
    typeof bindSpatialShellUX === "function" && bindSpatialShellUX,
    typeof bindWorkbenchTabsUX === "function" && bindWorkbenchTabsUX,
    typeof bindFileExplorerUX === "function" && bindFileExplorerUX,
    typeof bindFileTabUX === "function" && bindFileTabUX,
    typeof bindGitSidebarUX === "function" && bindGitSidebarUX,
    typeof bindMdLinkContextMenu === "function" && bindMdLinkContextMenu,
    typeof bindIdeActionsUX === "function" && bindIdeActionsUX,
    typeof bindTerminalUX === "function" && bindTerminalUX,
    typeof bindTerminalSnippetsUX === "function" && bindTerminalSnippetsUX,
    typeof bindUnsavedGuardUX === "function" && bindUnsavedGuardUX,
    typeof bindCopilotControlsUX === "function" && bindCopilotControlsUX,
    typeof bindCopilotExtrasUX === "function" && bindCopilotExtrasUX,
    typeof bindCopilotUX === "function" && bindCopilotUX,
    typeof bindLocalAiUX === "function" && bindLocalAiUX,
    typeof bindModulesUX === "function" && bindModulesUX,
    typeof bindMemoryUX === "function" && bindMemoryUX,
    typeof bindForgeUX === "function" && bindForgeUX,
    typeof bindForgeCreatorUX === "function" && bindForgeCreatorUX,
    typeof bindHealthCalendarUX === "function" && bindHealthCalendarUX,
    typeof bindHealthUX === "function" && bindHealthUX,
    typeof bindReqUX === "function" && bindReqUX,
    typeof bindSeoUX === "function" && bindSeoUX,
    typeof bindProgUX === "function" && bindProgUX,
    typeof bindDevServicesUX === "function" && bindDevServicesUX,
    typeof bindApiLabUX === "function" && bindApiLabUX,
    typeof bindBrowserUX === "function" && bindBrowserUX,
    typeof bindBrowserVaultUX === "function" && bindBrowserVaultUX,
    typeof bindChannelsUX === "function" && bindChannelsUX,
    typeof bindSocialCarouselUX === "function" && bindSocialCarouselUX,
    typeof bindSocialReelsUX === "function" && bindSocialReelsUX,
    typeof bindSocialStudioUX === "function" && bindSocialStudioUX,
    typeof bindFinanceStudioUX === "function" && bindFinanceStudioUX,
    typeof bindTrustPackUX === "function" && bindTrustPackUX,
    typeof bindEverydayUX === "function" && bindEverydayUX,
    typeof bindVoiceControlUX === "function" && bindVoiceControlUX,
    typeof bindLiveVoiceUX === "function" && bindLiveVoiceUX,
    typeof bindProviderCardsUX === "function" && bindProviderCardsUX,
    typeof bindDecisionsUX === "function" && bindDecisionsUX,
    typeof bindPersonCardUX === "function" && bindPersonCardUX,
    typeof bindRoutinesUX === "function" && bindRoutinesUX,
    typeof bindRealmClassesUX === "function" && bindRealmClassesUX,
    typeof bindHarnessControlsUX === "function" && bindHarnessControlsUX,
    typeof bindHarnessUX === "function" && bindHarnessUX,
    typeof bindWorkspaceSessionUX === "function" && bindWorkspaceSessionUX,
    typeof bindWorkspaceSurfacesUX === "function" && bindWorkspaceSurfacesUX,
  ]) {
    if (fn) { try { fn(); } catch (err) { console.error("UX bundle init failed:", err); } }
  }
}
"""
)
