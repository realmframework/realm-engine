"""Responsive named theme editor with an interactive ambient preview."""

THEME_LIBRARY_STYLES = r"""<style id="theme-library-styles">
.agent-class-theme-summary { margin-inline-start: 0.65rem; color: var(--text-muted); font-size: 0.88em; font-weight: normal; }
.agent-theme-follow, .agent-theme-actions { display: flex; align-items: center; gap: 0.8rem; flex-wrap: wrap; }
.agent-theme-actions { align-items: end; }
.agent-theme-actions > label { display: grid; gap: 0.3rem; flex: 1 1 13rem; color: var(--text-muted); font-size: 0.84rem; }
.theme-starter-label { color: var(--text-muted); font-size: 0.72rem; }
.theme-library-actions, #theme-manage-group:not([hidden]) { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.theme-library-actions { margin-block: 0.15rem; }
.theme-library-dialog { inline-size: min(46rem, calc(100% - 2rem)); max-block-size: calc(100% - 2rem); margin: auto; padding: 1.25rem; border: 1px solid var(--border); border-radius: 1rem; background: var(--surface-raised); color: var(--text); overflow-y: auto; }
#theme-library-dialog { background-color: var(--surface-raised) !important; }
#theme-library-dialog [hidden] { display: none !important; }
.theme-library-dialog:modal { overscroll-behavior: contain; }
.theme-library-dialog::backdrop { overflow: hidden; overscroll-behavior: contain; background: rgb(4 6 15 / 0.62); }
.theme-library-dialog form { display: grid; gap: 0.65rem; }
.theme-library-dialog h1 { font-size: 1.18rem; font-weight: 650; }
#theme-library-name, #theme-manage-select, #theme-library-seed { inline-size: 100%; min-inline-size: 0; padding: 0.5rem 0.65rem; background: var(--background); color: var(--text); border: 1px solid var(--border-control); border-radius: 0.5rem; }
#theme-manage-select { inline-size: auto; max-inline-size: 13rem; }
.theme-library-inspiration { display: flex; align-items: center; flex-wrap: wrap; gap: 0.55rem; }
#theme-library-seed { flex: 1 1 10rem; inline-size: auto; }
.ambient-layer-options { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 13rem), 1fr)); gap: 0.65rem; }
.ambient-layer-options label { display: grid; gap: 0.35rem; color: var(--text-muted); }
.ambient-layer-options select { min-inline-size: 0; padding: 0.5rem; background: var(--surface-raised); border: 1px solid var(--border-control); color: var(--text); border-radius: 0.5rem; }
.theme-preset-button { display: inline-flex; align-items: center; gap: 0.35rem; }
.theme-preset-button[aria-pressed="true"] { border-color: var(--accent); }
.theme-preset-swatch { display: inline-block; inline-size: 0.85rem; block-size: 0.85rem; border-radius: 50%; }
.theme-library-colors { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 10rem), 1fr)); gap: 0.6rem; }
.theme-library-colors label { display: flex; align-items: center; justify-content: space-between; padding: 0.45rem 0.55rem; border: 1px solid var(--border); border-radius: 0.6rem; }
.theme-library-colors input { inline-size: 2rem; block-size: 2rem; cursor: pointer; }
.theme-library-preview { position: relative; isolation: isolate; overflow: hidden; block-size: clamp(8rem, 23vh, 14rem); border: 1px solid var(--border); border-radius: 0.75rem; background: var(--background); touch-action: none; }
.theme-library-preview canvas { pointer-events: none; }
.theme-preview-caption { position: absolute; left: 0.65rem; bottom: 0.65rem; display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.25rem 0.55rem; border-radius: 0.4rem; background: var(--surface-raised); border: 1px solid var(--border); color: var(--text); font-size: 0.8rem; pointer-events: none; }
.theme-preview-caption .theme-preset-swatch { background: linear-gradient(135deg, var(--preview-accent), var(--preview-glow)); }
.theme-effects { min-inline-size: 0; margin: 0; padding: 0.35rem 0 0; border: 0; }
.theme-effects legend { padding: 0; font-weight: 600; }
.theme-effects p { margin-top: 0.35rem; color: var(--text-muted); font-size: 0.82rem; }
.theme-effect-chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.theme-effect-chip { position: relative; cursor: pointer; }
.theme-effect-chip input { position: absolute; inline-size: 1px; block-size: 1px; opacity: 0; }
.theme-effect-chip span { display: block; padding: 0.35rem 0.55rem; border: 1px solid var(--border-control); border-radius: 0.55rem; font-size: 0.83rem; }
.theme-effect-chip input:checked + span { border-color: var(--accent); color: var(--accent); background: var(--surface-soft); }
.theme-effect-chip input:focus-visible + span { outline: 2px solid var(--accent); outline-offset: 2px; }
.theme-effect-chip input:disabled + span { opacity: 0.65; }
.theme-library-footer { display: flex; justify-content: flex-end; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
#theme-library-status:empty { display: none; }
#theme-library-status { font-size: 0.85rem; color: var(--text-muted); }
</style>"""
