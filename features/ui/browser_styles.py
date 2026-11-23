"""Styles for Built-In Browser & Web Pilot (Hunter + Isolated CDP Viewport)."""

BROWSER_STYLES_CSS: str = r"""<style id="realm-browser-styles">
#browser-modal[open] { display: flex; flex-direction: column; width: min(74rem, calc(100vw - 2rem)); max-height: min(56rem, 90dvh); padding: 0; overflow: hidden; }
.bp-bar { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; }
.bp-tools { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; }
.bp-workspace { display: grid; grid-template-columns: minmax(0, 1fr) 15.5rem; gap: 0.75rem; align-items: start; }
@media (max-width: 900px) { .bp-workspace { grid-template-columns: 1fr; } }
.bp-stage { position: relative; border-radius: 0.75rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 90%, transparent); overflow: hidden; min-height: 22rem; display: flex; align-items: center; justify-content: center; }
#bp-viewport-img { width: 100%; height: auto; display: block; cursor: crosshair; user-select: none; }
.bp-empty { display: flex; flex-direction: column; align-items: center; gap: 0.65rem; padding: 2rem 1.5rem; text-align: center; max-width: 30rem; }
.bp-side-item { display: flex; align-items: center; justify-content: space-between; gap: 0.35rem; font-size: calc(0.76rem * var(--ui-scale, 1)); }
.bp-side-link { flex: 1; min-width: 0; text-align: left; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; cursor: pointer; background: transparent; border: 0; padding: 0.2rem 0.3rem; border-radius: 0.4rem; }
.bp-side-link:hover { color: var(--accent); background: color-mix(in oklab, var(--accent) 10%, transparent); }
#bp-lock-banner[hidden], #bp-approval-box[hidden], #bp-empty-state[hidden], #bp-viewport-img[hidden], #bp-pilot-stop-btn[hidden], #bp-pilot-card[hidden], #bp-pilot-summary[hidden] { display: none !important; }
</style>"""
