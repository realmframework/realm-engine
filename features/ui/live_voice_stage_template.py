"""Markup for Futuristic Main-Chat Live Voice Stage, Non-Blocking Copilot Orb Dock & Copilot Verbosity Switch."""

from features.ui.icons import ICON_MIC, ICON_WAVEFORM

_ICON_SPEAKER_ON = (
    '<svg class="lv-ico-on" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13"/></svg>'
)
_ICON_SPEAKER_OFF = (
    '<svg class="lv-ico-off" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="m22 9-6 6M16 9l6 6"/></svg>'
)
_ICON_MIC_OFF = (
    '<svg class="lv-ico-off" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="m2 2 20 20M9 9v3a3 3 0 0 0 5.12 2.12M15 9.34V5a3 3 0 0 0-5.94-.6"/>'
    '<path d="M17 16.95A7 7 0 0 1 5 12v-2m14 0v2a7 7 0 0 1-.11 1.23M12 19v3m-3 0h6"/></svg>'
)
_ICON_MIC_ON = f'<span class="lv-ico-on inline-flex items-center justify-center">{ICON_MIC}</span>'
_ICON_CLOSE = (
    '<svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="m6 6 12 12M18 6 6 18"/></svg>'
)
_ICON_CHAT = (
    '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
)
_ICON_MOTION = (
    '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.65" stroke-linecap="round"><rect x="6" y="5" width="4" height="14" rx="1"/>'
    '<rect x="14" y="5" width="4" height="14" rx="1"/></svg>'
)

MAIN_LIVE_VOICE_STAGE_HTML: str = (
    '<section id="live-voice-stage" hidden aria-label="Live Voice Conversation" class="lv-stage">'
    '<div class="lv-stage-bg" aria-hidden="true"><span class="lv-nebula is-a"></span><span class="lv-nebula is-b"></span></div>'
    '<header class="lv-stage-top">'
    '<div class="lv-stage-id">'
    '<span id="lv-stage-dot" class="lv-stage-dot" aria-hidden="true"></span>'
    '<span id="lv-stage-agent" class="lv-stage-agent">Saga · Live Voice</span>'
    '<span id="lv-stage-status" role="status" class="lv-stage-pill">Listening…</span>'
    "</div>"
    '<div class="lv-stage-top-actions">'
    f'<button id="lv-stage-motion-btn" type="button" aria-pressed="false" title="Pause or resume ambient voice visuals" class="lv-stage-ghost">{_ICON_MOTION}<span id="lv-stage-motion-lbl">Pause Motion</span></button>'
    f'<button id="lv-stage-chat-btn" type="button" title="Return to chat transcript" class="lv-stage-ghost">{_ICON_CHAT}<span>Show Chat</span></button>'
    "</div>"
    "</header>"
    '<div class="lv-stage-center">'
    '<button id="lv-stage-orb-btn" type="button" aria-label="Tap to interrupt and speak" title="Tap to interrupt and speak" class="lv-stage-orb-btn">'
    '<canvas id="lv-stage-canvas" width="680" height="680" class="lv-stage-canvas" aria-hidden="true"></canvas>'
    '<div id="lv-stage-orb" class="lv-plasma-orb is-lg" aria-hidden="true">'
    '<span class="lv-plasma-layer is-a"></span><span class="lv-plasma-layer is-b"></span><span class="lv-plasma-sheen"></span>'
    "</div>"
    "</button>"
    '<div class="lv-stage-captions">'
    '<p id="lv-stage-user" class="lv-stage-user" aria-live="polite"></p>'
    '<p id="lv-stage-reply" class="lv-stage-reply" aria-live="polite">Speak naturally — I am listening and ready.</p>'
    "</div>"
    "</div>"
    '<footer class="lv-stage-dock" role="toolbar" aria-label="Live voice controls">'
    f'<button id="lv-stage-speaker-btn" type="button" aria-pressed="false" aria-label="Mute voice output" title="Mute voice output" class="lv-dock-btn">{_ICON_SPEAKER_ON}{_ICON_SPEAKER_OFF}</button>'
    f'<button id="lv-stage-mic-btn" type="button" aria-pressed="false" aria-label="Mute microphone" title="Mute microphone" class="lv-dock-btn">{_ICON_MIC_ON}{_ICON_MIC_OFF}</button>'
    f'<button id="lv-stage-interrupt-btn" type="button" aria-label="Interrupt and speak now" title="Interrupt and speak now" class="lv-dock-btn">{ICON_WAVEFORM}</button>'
    f'<button id="lv-stage-end-btn" type="button" aria-label="End Live Voice session" title="End Live Voice" class="lv-dock-btn is-close">{_ICON_CLOSE}</button>'
    "</footer>"
    "</section>"
)

COPILOT_LIVE_VOICE_BAR_HTML: str = (
    '<div id="cp-live-voice-bar" hidden role="region" aria-label="Copilot Live Voice" class="cp-lv-bar">'
    '<div class="cp-lv-orb-stage">'
    '<button id="cp-lv-orb-btn" type="button" aria-label="Tap to interrupt and speak to Copilot" title="Tap to interrupt and speak" class="cp-lv-orb-btn">'
    '<span id="cp-lv-ring" class="cp-lv-ring" aria-hidden="true"></span>'
    '<span id="cp-lv-orb" class="lv-plasma-orb is-sm" aria-hidden="true">'
    '<span class="lv-plasma-layer is-a"></span><span class="lv-plasma-layer is-b"></span><span class="lv-plasma-sheen"></span>'
    "</span>"
    "</button>"
    "</div>"
    '<div class="cp-lv-foot">'
    '<div class="cp-lv-meta">'
    '<span id="cp-lv-status" role="status" class="cp-lv-status">Listening…</span>'
    '<span id="cp-lv-caption" class="cp-lv-caption">Speak while you keep working</span>'
    "</div>"
    '<div class="cp-lv-actions">'
    f'<button id="cp-lv-speaker-btn" type="button" aria-pressed="false" aria-label="Mute Copilot voice output" title="Mute voice output" class="cp-lv-btn">{_ICON_SPEAKER_ON}{_ICON_SPEAKER_OFF}</button>'
    f'<button id="cp-lv-mic-btn" type="button" aria-pressed="false" aria-label="Mute Copilot microphone" title="Mute microphone" class="cp-lv-btn">{_ICON_MIC_ON}{_ICON_MIC_OFF}</button>'
    f'<button id="cp-lv-end-btn" type="button" aria-label="End Copilot Live Voice" title="End Live Voice" class="cp-lv-btn is-close">{_ICON_CLOSE}</button>'
    "</div>"
    "</div>"
    "</div>"
)

CP_VERBOSITY_OPT_HTML: str = (
    '<div class="cp-opt-col">'
    '<span><strong>Answer Size · <em id="cp-verb-agent-name" class="not-italic text-[#4BB8E8]">Saga</em></strong>'
    '<small id="cp-verb-hint">Unconstrained — replies naturally as it comes</small></span>'
    '<div id="cp-verb-group" role="group" aria-label="Copilot Agent Answer Size" class="verb-seg is-compact"></div>'
    "</div>"
)
