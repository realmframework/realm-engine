"""Styles for 1-click Dev Services launcher (Docker Compose, npm/UI & custom stacks)."""

DEV_SERVICES_STYLES_CSS: str = r"""<style id="realm-dev-services-styles">
.ds-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; flex-wrap: wrap; padding: 0.65rem 0.9rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 82%, var(--background)); }
.ds-split { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(19rem, 0.95fr); gap: 0.9rem; align-items: start; }
@media (max-width: 960px) { .ds-split { grid-template-columns: minmax(0, 1fr); } }
.ds-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(16.5rem, 1fr)); gap: 0.7rem; }
.ds-card { display: flex; flex-direction: column; gap: 0.5rem; padding: 0.82rem 0.92rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, var(--surface-raised)); transition: border-color 0.14s ease, background-color 0.14s ease; }
.ds-card:hover { border-color: color-mix(in oklab, var(--accent) 45%, var(--border-subtle)); }
.ds-card.is-running { border-color: color-mix(in oklab, #38D399 48%, var(--border-subtle)); background: color-mix(in oklab, #38D399 5%, var(--surface-raised)); }
.ds-card.is-error { border-color: color-mix(in oklab, #EF4444 52%, var(--border-subtle)); }
.ds-card.is-selected { box-shadow: 0 0 0 1px color-mix(in oklab, var(--accent) 55%, transparent); }
.ds-head { display: flex; align-items: center; justify-content: space-between; gap: 0.45rem; min-width: 0; }
.ds-name-wrap { display: inline-flex; align-items: center; gap: 0.45rem; min-width: 0; font-size: calc(0.84rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.ds-dot { width: 0.52rem; height: 0.52rem; border-radius: 999px; flex-shrink: 0; background: var(--text-subtle); opacity: 0.45; }
.ds-dot.is-running { background: #38D399; opacity: 1; box-shadow: 0 0 8px rgba(56, 211, 153, 0.7); }
.ds-dot.is-error { background: #EF4444; opacity: 1; }
.ds-dot.is-starting { background: var(--accent); opacity: 1; }
.ds-cmd { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.71rem * var(--ui-scale, 1)); color: var(--text-muted); background: color-mix(in oklab, var(--background) 92%, transparent); border: 1px solid var(--border-subtle); border-radius: 0.48rem; padding: 0.3rem 0.5rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ds-url-row { display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; flex-wrap: nowrap; min-width: 0; font-size: calc(0.72rem * var(--ui-scale, 1)); }
.ds-url-chip { flex: 1 1 auto; min-width: 0; font-family: ui-monospace, monospace; color: var(--accent); font-size: calc(0.71rem * var(--ui-scale, 1)); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ds-url-btns { display: inline-flex; align-items: center; gap: 0.3rem; flex-shrink: 0; }
.ds-acts { display: flex; align-items: center; gap: 0.35rem; flex-wrap: wrap; margin-top: auto; padding-top: 0.15rem; }
.ds-log-box { border-radius: 0.95rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 94%, #02040a); display: flex; flex-direction: column; overflow: hidden; position: sticky; top: 0; }
.ds-log-pre { margin: 0; padding: 0.8rem 0.95rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.74rem * var(--ui-scale, 1)); line-height: 1.5; color: var(--text); min-height: 18rem; max-height: 29rem; overflow: auto; white-space: pre-wrap; word-break: break-word; }
.ds-custom-form { display: flex; flex-direction: column; gap: 0.65rem; padding: 0.9rem 1rem; border-radius: 0.9rem; border: 1px solid color-mix(in oklab, var(--accent) 40%, var(--border-subtle)); background: color-mix(in oklab, var(--surface-raised) 86%, var(--background)); }
#pr-panel-services [hidden] { display: none !important; }
</style>"""
