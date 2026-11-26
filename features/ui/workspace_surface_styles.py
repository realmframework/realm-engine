"""True-DRY Full-Canvas Workspace Pages (Codex/Antigravity 2-Column Settings & Studios)."""

WORKSPACE_SURFACE_STYLES_CSS: str = r"""<style id="realm-workspace-surfaces">
dialog.is-canvas-page {
  margin: 0 !important; padding: 0 !important; border: 0 !important; border-radius: 0 !important;
  box-shadow: none !important; max-inline-size: none !important; max-block-size: none !important;
  background-color: var(--background) !important;
  background-image: radial-gradient(64% 48% at 14% 0%, color-mix(in oklab, var(--accent-seed) 14%, transparent) 0%, transparent 72%), radial-gradient(54% 46% at 92% 96%, color-mix(in oklab, var(--accent-glow) 13%, transparent) 0%, transparent 70%), radial-gradient(color-mix(in oklab, var(--text) 7%, transparent) 1px, transparent 1px) !important;
  background-size: 100% 100%, 100% 100%, 26px 26px !important;
  color: var(--text) !important;
}
dialog.is-canvas-page[open] {
  position: fixed !important; inset: 0 0 0 var(--rail-w, 52px) !important;
  inline-size: calc(100% - var(--rail-w, 52px)) !important; block-size: 100vh !important; block-size: 100dvh !important;
  z-index: 55 !important; display: flex !important; flex-direction: column; overflow: hidden !important;
  border-inline-start: 1px solid var(--border-subtle) !important;
  transition: left 0.18s ease, inline-size 0.18s ease;
}
dialog.is-canvas-page.keeps-drawer[open] {
  inset: 0 0 0 var(--shell-left, 300px) !important;
  inline-size: calc(100% - var(--shell-left, 300px)) !important;
  z-index: 44 !important;
}
body:has(#modules-modal[open]) #sidebar { visibility: hidden; }
html.is-embed dialog.is-canvas-page[open] { inset: 0 !important; inline-size: 100% !important; border-inline-start: 0 !important; }
dialog.is-canvas-page::backdrop { display: none; }

/* Codex / Antigravity Full-Canvas 2-Column Settings */
#settings-modal.is-canvas-page[open] { display: grid !important; grid-template-columns: 256px minmax(0, 1fr); grid-template-rows: minmax(0, 1fr); }
.cfg-rail {
  display: flex; flex-direction: column; min-block-size: 0; block-size: 100%;
  background: var(--surface-glass-strong); backdrop-filter: blur(20px) saturate(135%); -webkit-backdrop-filter: blur(20px) saturate(135%);
  border-inline-end: 1px solid var(--border-subtle); padding: 0.9rem 0.75rem; gap: 0.65rem;
}
.cfg-rail-head { display: flex; align-items: center; justify-content: space-between; gap: 0.45rem; padding: 0 0.25rem; }
.cfg-back-btn {
  display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.34rem 0.62rem; border-radius: 0.55rem;
  border: 0; background: transparent; color: var(--text-muted); font-size: calc(0.82rem * var(--ui-scale, 1));
  font-weight: 500; cursor: pointer; transition: background-color 0.12s ease, color 0.12s ease;
}
.cfg-back-btn:hover { background: var(--hover-tint); color: var(--text); }
.cfg-search-wrap { position: relative; display: flex; align-items: center; }
.cfg-search-ico { position: absolute; inset-inline-start: 0.68rem; color: var(--text-subtle); pointer-events: none; display: inline-flex; }
.cfg-search-inp {
  width: 100%; min-block-size: 2.15rem !important; padding: 0.35rem 0.75rem 0.35rem 2.1rem !important;
  border-radius: 999px !important; border: 1px solid var(--border-subtle) !important;
  background: color-mix(in oklab, var(--background) 80%, transparent) !important;
  color: var(--text) !important; font-size: calc(0.83rem * var(--ui-scale, 1)) !important; outline: none;
}
.cfg-search-inp:focus { border-color: var(--accent) !important; }
.cfg-nav { flex: 1 1 auto; min-block-size: 0; overflow-y: auto; overscroll-behavior: contain; display: flex; flex-direction: column; gap: 0.14rem; padding-inline-end: 0.15rem; }
.cfg-group-lbl { font-size: calc(0.7rem * var(--ui-scale, 1)); font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; color: var(--text-subtle); padding: 0.7rem 0.65rem 0.25rem; }
.cfg-group-lbl:first-child { padding-top: 0.2rem; }
.cfg-nav-btn {
  width: 100%; display: flex; align-items: center; gap: 0.6rem; padding: 0.5rem 0.7rem;
  border: 0; border-radius: 0.58rem; background: transparent; color: var(--text-muted);
  font-size: calc(0.86rem * var(--ui-scale, 1)); font-weight: 500; text-align: left; cursor: pointer;
  transition: background-color 0.12s ease, color 0.12s ease;
}
.cfg-nav-btn svg { flex-shrink: 0; opacity: 0.8; }
.cfg-nav-btn:hover { background: var(--hover-tint); color: var(--text); }
.cfg-nav-btn[aria-selected="true"] { background: color-mix(in oklab, var(--accent) 14%, transparent); color: var(--accent); font-weight: 600; }
.cfg-nav-btn[aria-selected="true"] svg { opacity: 1; }
.cfg-nav-btn[hidden], .cfg-group-lbl[hidden], .cfg-search-empty[hidden] { display: none !important; }
.cfg-rail-foot { flex: none; border-top: 1px solid var(--border-subtle); padding-top: 0.55rem; display: flex; flex-direction: column; gap: 0.12rem; }
.cfg-content {
  min-inline-size: 0; min-block-size: 0; block-size: 100%; overflow-y: auto; overscroll-behavior: contain;
  scrollbar-gutter: stable; padding: 2rem clamp(1.5rem, 4.5vw, 3.75rem) 4.5rem !important;
}
#settings-modal .cfg-content .bg-\[\#04060F\] { background-color: var(--surface-glass) !important; background-image: var(--accent-sheen); backdrop-filter: blur(16px) saturate(125%); -webkit-backdrop-filter: blur(16px) saturate(125%); box-shadow: var(--card-shadow); }
#settings-modal .cfg-content input:not([type="checkbox"]):not([type="range"]):not([type="color"]),
#settings-modal .cfg-content select, #settings-modal .cfg-content textarea { background-color: color-mix(in oklab, var(--background) 85%, var(--surface-raised)) !important; background-image: none; box-shadow: none; }
.cfg-content-inner { max-inline-size: 56rem; width: 100%; margin-inline: auto; }
.cfg-content-inner:has(#settings-panel-ai:not([hidden])) { max-inline-size: 74rem; }
.cfg-page-head { margin-bottom: 1.5rem; padding-bottom: 1rem; border-bottom: 1px solid var(--border-subtle); }
.cfg-page-title { margin: 0; font-size: calc(1.55rem * var(--ui-scale, 1)) !important; font-weight: 600; letter-spacing: -0.02em; color: var(--text); }
.cfg-page-sub { margin: 0.35rem 0 0; font-size: calc(0.88rem * var(--ui-scale, 1)); color: var(--text-muted); }
.cfg-search-empty { padding: 2rem 0; text-align: center; font-size: calc(0.88rem * var(--ui-scale, 1)); color: var(--text-subtle); }

/* Full-Canvas 2-Column Split for ALL Multi-Tab Studios */
dialog.is-canvas-page[open]:has(> .mem-tabs) {
  display: grid !important; grid-template-columns: 236px minmax(0, 1fr);
  grid-template-rows: auto minmax(0, 1fr) auto;
  grid-template-areas: "head head" "nav body" "foot foot";
}
dialog.is-canvas-page[open] > .mem-head, dialog.is-canvas-page[open] > .mod-head { grid-area: head; padding: 0.85rem 1.5rem; background: var(--surface-glass-strong); backdrop-filter: blur(20px) saturate(135%); -webkit-backdrop-filter: blur(20px) saturate(135%); }
dialog.is-canvas-page[open] > .mem-tabs {
  grid-area: nav; flex-direction: column; align-items: stretch; justify-content: flex-start;
  padding: 0.9rem 0.65rem; gap: 0.22rem; border-bottom: 0; border-inline-end: 1px solid var(--border-subtle);
  background: var(--surface-glass-strong); backdrop-filter: blur(18px) saturate(130%); -webkit-backdrop-filter: blur(18px) saturate(130%); overflow-y: auto; overflow-x: hidden;
}
dialog.is-canvas-page[open] > .mem-tabs .mem-tab { width: 100%; justify-content: space-between; padding: 0.56rem 0.78rem; border-radius: 0.6rem; font-size: calc(0.86rem * var(--ui-scale, 1)); text-align: left; }
dialog.is-canvas-page[open] > .mem-tabs .mem-tab[aria-selected="true"]::after { display: none !important; }
dialog.is-canvas-page[open] > .mem-body, dialog.is-canvas-page[open] > .mod-body { grid-area: body; padding: 1.65rem clamp(1.5rem, 3.8vw, 3.25rem) 3.5rem; scrollbar-gutter: stable; }
dialog.is-canvas-page[open] > .mem-body > * { max-inline-size: 66rem; width: 100%; margin-inline: auto; }
dialog.is-canvas-page[open] > .mod-body > * { max-inline-size: 76rem; width: 100%; margin-inline: auto; }
dialog.is-canvas-page[open] > .mem-foot, dialog.is-canvas-page[open] > .mod-foot { grid-area: foot; padding: 0.72rem 1.5rem; background: var(--surface-glass-strong); backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); }

/* Single-Column Full-Canvas Studios */
#agent-studio-modal.is-canvas-page[open], #format-studio-modal.is-canvas-page[open],
#guide-modal.is-canvas-page[open], #study-modal.is-canvas-page[open],
#briefing-modal.is-canvas-page[open], #cross-examine-modal.is-canvas-page[open],
#gap-analysis-modal.is-canvas-page[open] { padding: 1.5rem clamp(1.5rem, 4.5vw, 3.75rem) 2rem !important; gap: 1rem; }
#agent-studio-modal.is-canvas-page[open] > *, #format-studio-modal.is-canvas-page[open] > *,
#guide-modal.is-canvas-page[open] > *, #study-modal.is-canvas-page[open] > *,
#briefing-modal.is-canvas-page[open] > *, #cross-examine-modal.is-canvas-page[open] > *,
#gap-analysis-modal.is-canvas-page[open] > * { max-inline-size: 66rem; width: 100%; margin-inline: auto; }
#guide-modal.is-canvas-page #guide-modal-body { max-block-size: none; }
.canvas-head-back {
  display: inline-flex; align-items: center; gap: 0.32rem; padding: 0.28rem 0.58rem; border-radius: 0.55rem;
  border: 1px solid var(--border-subtle); background: transparent; color: var(--text-muted);
  font-size: calc(0.79rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; flex-shrink: 0;
  transition: border-color 0.12s ease, color 0.12s ease, background-color 0.12s ease;
}
.canvas-head-back:hover { border-color: var(--accent); color: var(--text); background: var(--hover-tint); }

@media (max-width: 900px) {
  dialog.is-canvas-page[open], dialog.is-canvas-page.keeps-drawer[open] { inset: 0 !important; inline-size: 100% !important; border-inline-start: 0 !important; }
  #settings-modal.is-canvas-page[open] { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); }
  .cfg-rail { border-inline-end: 0; border-bottom: 1px solid var(--border-subtle); max-block-size: 12rem; }
  .cfg-nav { flex-direction: row; flex-wrap: nowrap; overflow-x: auto; overflow-y: hidden; }
  .cfg-group-lbl, .cfg-rail-foot { display: none; }
  .cfg-nav-btn { width: auto; white-space: nowrap; flex-shrink: 0; }
  dialog.is-canvas-page[open]:has(> .mem-tabs) { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto auto minmax(0, 1fr) auto; grid-template-areas: "head" "nav" "body" "foot"; }
  dialog.is-canvas-page[open] > .mem-tabs { flex-direction: row; overflow-x: auto; overflow-y: hidden; border-inline-end: 0; border-bottom: 1px solid var(--border-subtle); padding: 0.5rem 0.9rem; }
  dialog.is-canvas-page[open] > .mem-tabs .mem-tab { width: auto; flex-shrink: 0; }
}
@media (forced-colors: active) {
  dialog.is-canvas-page { background-color: Canvas !important; background-image: none !important; }
  .cfg-rail, dialog.is-canvas-page[open] > .mem-tabs, dialog.is-canvas-page[open] > .mem-head, dialog.is-canvas-page[open] > .mod-head { background: Canvas !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }
}
</style>"""
