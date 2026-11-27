"""Responsive named theme editor with dark and light previews."""

THEME_LIBRARY_STYLES = r"""<style id="theme-library-styles">
.agent-class-theme-summary { margin-inline-start: 0.65rem; color: var(--text-muted); font-size: 0.88em; font-weight: normal; }
.agent-theme-follow, .agent-theme-actions { display: flex; align-items: center; gap: 0.8rem; flex-wrap: wrap; }
.agent-theme-actions { align-items: end; }
.agent-theme-actions > label { display: grid; gap: 0.3rem; flex: 1 1 13rem; color: var(--text-muted); font-size: 0.84rem; }
.theme-starter-label { color: var(--text-muted); font-size: 0.72rem; }
.theme-library-actions, #theme-manage-group:not([hidden]) { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.theme-library-actions { margin-block: 0.15rem; }
.theme-library-dialog { inline-size: min(32rem, calc(100% - 2rem)); max-block-size: calc(100% - 2rem); margin: auto; padding: 1.25rem; border: 1px solid var(--border); border-radius: 1rem; background: var(--surface-raised); color: var(--text); overflow-y: auto; }
#theme-library-dialog { background-color: var(--surface-raised) !important; }
#theme-library-dialog [hidden] { display: none !important; }
.theme-library-dialog:modal { overscroll-behavior: contain; }
.theme-library-dialog::backdrop { overflow: hidden; overscroll-behavior: contain; background: rgb(4 6 15 / 0.62); }
.theme-library-dialog form { display: grid; gap: 0.65rem; }
.theme-library-dialog h1 { font-size: 1.18rem; font-weight: 650; }
#theme-library-name, #theme-manage-select, #theme-library-seed { inline-size: 100%; min-inline-size: 0; padding: 0.5rem 0.65rem; background: var(--background); color: var(--text); border: 1px solid var(--border-control); border-radius: 0.5rem; }
#theme-manage-select { inline-size: auto; max-inline-size: 13rem; }
#theme-library-seed-label:not([hidden]) { display: grid; gap: 0.25rem; }
.theme-preset-button { display: inline-flex; align-items: center; gap: 0.35rem; }
.theme-preset-button[aria-pressed="true"] { border-color: var(--accent); }
.theme-preset-swatch { display: inline-block; inline-size: 0.85rem; block-size: 0.85rem; border-radius: 50%; }
.theme-library-colors, .theme-library-preview { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 10rem), 1fr)); gap: 0.6rem; }
.theme-library-colors label { display: flex; align-items: center; justify-content: space-between; padding: 0.45rem 0.55rem; border: 1px solid var(--border); border-radius: 0.6rem; }
.theme-library-colors input { inline-size: 2rem; block-size: 2rem; cursor: pointer; }
.theme-library-preview > div { display: flex; align-items: center; justify-content: space-between; gap: 0.45rem; min-block-size: 3.8rem; padding: 0.6rem; border-radius: 0.7rem; font-size: 0.84rem; }
.theme-preview-dark { color: #eef2f8; border: 1px solid #516071; background: radial-gradient(ellipse at bottom right, color-mix(in oklab, var(--preview-glow) 38%, #10151e), #10151e 78%); }
.theme-preview-light { color: #111827; border: 1px solid #a3afbd; background: radial-gradient(ellipse at bottom right, color-mix(in oklab, var(--preview-glow) 17%, #f7f6f4), #f7f6f4 78%); }
.theme-preview-pill { border-radius: 0.4rem; padding: 0.25rem 0.55rem; font-weight: 650; background: var(--preview-accent); color: var(--preview-ink); }
.theme-library-footer { display: flex; justify-content: flex-end; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
#theme-library-status:empty { display: none; }
#theme-library-status { font-size: 0.85rem; color: var(--text-muted); }
</style>"""
