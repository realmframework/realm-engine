"""Agent editor form layout and native disclosure styling."""

AGENT_EDITOR_STYLES_CSS: str = r"""<style id="agent-editor-styles">
.agent-editor-content { inline-size: min(100%, 49rem); margin-inline: auto; padding: 0.25rem 0.9rem 1rem 0.25rem; box-sizing: border-box; }
.agent-editor-title { color: var(--text); font-weight: 650; font-size: calc(1.2rem * var(--ui-scale, 1)); margin: 0 0 0.9rem; }
.agent-editor-group, .agent-editor-section-body { display: grid; min-inline-size: 0; gap: 0.85rem; }
.agent-editor-pair { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr)); min-inline-size: 0; gap: 0.75rem; }
.agent-editor-pair > label { min-inline-size: 0; }
.agent-editor-disclosures { border-block-start: 1px solid var(--border-subtle); }
.agent-editor-section { border-block-end: 1px solid var(--border-subtle); }
.agent-editor-section > summary, .agent-class-info > summary { color: var(--text); cursor: pointer; }
.agent-editor-section > summary { padding: 0.7rem 0.25rem; font-weight: 570; font-size: calc(0.9rem * var(--ui-scale, 1)); }
.agent-editor-section > summary:hover, .agent-class-info > summary:hover { color: var(--accent); }
.agent-editor-section ::marker { color: var(--text-muted); }
.agent-editor-section-body { padding: 0.2rem 0.25rem 0.85rem; }
.agent-class-info > summary { font-size: calc(0.78rem * var(--ui-scale, 1)); margin: 0.2rem 0; }
.agent-class-info[open] > summary { margin-block-end: 0.45rem; }
.agent-editor-footer { inline-size: min(100%, 49rem); margin-inline: auto; }
#agent-editor-form input:focus-visible, #agent-editor-form select:focus-visible,
#agent-editor-form textarea:focus-visible, #agent-editor-form summary:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
#agent-ed-instructions { resize: vertical; min-block-size: 6rem; line-height: 1.5; }
</style>"""
