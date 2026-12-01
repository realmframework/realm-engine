"""Theme-adaptive CSS for Native Local Workflow & Agent Pipeline Studio (Interactive Canvas + Gateways)."""

WORKFLOW_STUDIO_STYLES_CSS: str = r"""<style id="realm-workflow-studio-styles">
#workflows-view [hidden], #wf-templates-modal [hidden], #wf-run-modal [hidden], #wf-add-modal [hidden] { display: none !important; }
#workflows-view {
  container: workflow-studio / inline-size;
  block-size: 100%;
  min-block-size: 0 !important;
  padding: 0.75rem clamp(0.65rem, 1.8vw, 1.3rem) !important;
  gap: 0.55rem !important;
}
.wf-studio-header, .wf-toolbar, .wf-studio-identity, .wf-studio-actions, .wf-tb-group {
  display: flex; align-items: center; gap: 0.45rem; min-inline-size: 0;
}
.wf-studio-header, .wf-toolbar { justify-content: space-between; flex-wrap: wrap; flex: 0 0 auto; }
.wf-studio-identity { flex: 1 1 15rem; gap: 0.7rem; }
.wf-studio-actions, .wf-tb-group { flex-wrap: wrap; }
#wf-select { min-inline-size: 0; inline-size: min(100%, 38rem); padding-block: 0.35rem; font-weight: 620; }
.wf-trigger-summary { flex: 0 0 auto; color: var(--text-muted); font-size: calc(0.76rem * var(--ui-scale, 1)); }
.wf-toolbar { padding-block-end: 0.45rem; border-block-end: 1px solid var(--border-subtle); }
.wf-view-switch { display: flex; gap: 0.15rem; padding: 0.12rem; border: 1px solid var(--border-subtle); border-radius: 0.62rem; background: var(--surface-soft); }
.wf-view-switch .wf-tb-btn { border-color: transparent; background: transparent; min-block-size: 1.8rem; }
.wf-tb-btn { min-inline-size: 2rem; min-block-size: 2rem; padding: 0.3rem 0.62rem; border-radius: 0.5rem; border: 1px solid transparent; color: var(--text-muted); font-size: calc(0.82rem * var(--ui-scale, 1)); font-weight: 550; cursor: pointer; display: inline-flex; align-items: center; gap: 0.35rem; }
.wf-tb-btn:is([aria-pressed="true"], [aria-expanded="true"]), .wf-add-step { background: var(--surface-raised); color: var(--text); border-color: var(--border-subtle); }
.wf-view-switch .wf-tb-btn[aria-pressed="true"] { background: var(--surface-raised); color: var(--text); border-color: var(--border-subtle); }
.wf-tb-btn[aria-expanded="true"] { color: var(--accent); border-color: var(--accent); }
.wf-tb-btn:focus-visible, .wf-drag-handle:focus-visible, .wf-step-card:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
@media (hover: hover) { .wf-tb-btn:hover { background: var(--hover-tint); color: var(--text); } }
@media (pointer: coarse) { .wf-tb-btn { min-block-size: 2.5rem; } }
@media (prefers-reduced-motion: no-preference) { .wf-tb-btn, .wf-node-card { transition: border-color 0.16s ease, box-shadow 0.16s ease, background-color 0.16s ease; } }
@media (forced-colors: active) { .wf-tb-btn:is([aria-pressed="true"],[aria-expanded="true"]) { background: Highlight; color: HighlightText; border-color: Highlight; } }
.wf-more-menu { min-inline-size: 10rem; }
.wf-empty-state { flex: 1; display: grid; place-content: center; justify-items: center; gap: 0.75rem; }
.wf-empty-state > p { margin: 0; }
.wf-workspace-grid { flex: 1 1 0; display: grid; grid-template-columns: minmax(0, 1fr); grid-template-rows: minmax(0, 1fr); gap: 0.55rem; min-block-size: 12rem; }
.wf-workspace-grid.has-panel { grid-template-columns: minmax(0, 1fr) minmax(16rem, 30%); }
.wf-canvas-viewport { position: relative; overflow: hidden; min-inline-size: 0; min-block-size: 0; border-radius: 0.75rem; border: 1px solid var(--border-subtle); background-color: var(--surface-soft); background-image: radial-gradient(color-mix(in oklab, var(--text-subtle) 24%, transparent) 1px, transparent 1px); background-size: 20px 20px; cursor: grab; touch-action: none; }
.wf-canvas-viewport.is-panning { cursor: grabbing; }
.wf-canvas-viewport.is-step-mode { overflow: auto; overscroll-behavior: contain; cursor: default; touch-action: auto; background-image: none; }
@container workflow-studio (max-width: 48rem) {
  .wf-workspace-grid.has-panel { grid-template-columns: minmax(0, 1fr); grid-template-rows: minmax(7rem, 1fr) minmax(7rem, 45%); min-block-size: 14.5rem; }
}
@container workflow-studio (max-width: 31rem) {
  .wf-trigger-summary { display: none; }
  .wf-studio-identity { flex-basis: 100%; }
}
.wf-canvas-stage { position: absolute; inset: 0; width: 100%; height: 100%; transform-origin: 0 0; overflow: visible; }
.wf-svg-layer { position: absolute; inset: 0; width: 1px; height: 1px; pointer-events: none; overflow: visible; }
.wf-edge-path { fill: none; stroke: color-mix(in oklab, var(--accent) 68%, var(--border)); stroke-width: 2.3; }
.wf-edge-path.is-true { stroke: var(--status-ok); }
.wf-edge-path.is-false { stroke: var(--status-danger); stroke-dasharray: 6 4; }
.wf-edge-path.is-draft { stroke: var(--accent); stroke-dasharray: 5 4; opacity: 0.85; }
.wf-edge-pill { pointer-events: auto; cursor: pointer; }
.wf-edge-pill rect { fill: var(--surface-raised); stroke: var(--border); stroke-width: 1; }
.wf-edge-pill.is-true rect { stroke: var(--status-ok); }
.wf-edge-pill.is-false rect { stroke: var(--status-danger); }
.wf-edge-pill:hover rect { stroke: var(--status-danger); }
.wf-edge-label { font-family: ui-monospace, monospace; font-size: 10px; font-weight: 600; fill: var(--text-muted); text-anchor: middle; dominant-baseline: central; pointer-events: none; }
.wf-edge-pill.is-true .wf-edge-label { fill: var(--status-ok); }
.wf-edge-pill.is-false .wf-edge-label { fill: var(--status-danger); }
.wf-node-card { position: absolute; width: 12.75rem; min-height: 6rem; border-radius: 0.9rem; background: var(--surface-raised); border: 1.5px solid var(--border); box-shadow: 0 6px 18px rgba(4, 6, 15, 0.16); padding: 0.6rem 0.8rem; display: flex; flex-direction: column; gap: 0.32rem; cursor: grab; user-select: none; -webkit-user-select: none; touch-action: none; }
.wf-node-card.is-dragging { cursor: grabbing; z-index: 20; box-shadow: 0 12px 28px rgba(4, 6, 15, 0.28); }
.wf-node-card.is-gateway { border-style: dashed; border-color: color-mix(in oklab, var(--status-warn) 65%, var(--border)); }
.wf-node-card.is-selected { border-style: solid; border-color: var(--accent); box-shadow: 0 0 0 2px color-mix(in oklab, var(--accent) 28%, transparent); }
.wf-node-card.is-drop-target { border-color: var(--status-ok); box-shadow: 0 0 0 3px color-mix(in oklab, var(--status-ok) 32%, transparent); }
.wf-node-card.is-running { border-color: var(--accent); box-shadow: 0 0 0 4px color-mix(in oklab, var(--accent) 32%, transparent); }
.wf-node-card.is-completed { border-color: var(--status-ok); }
.wf-node-card.is-failed { border-color: var(--status-danger); }
.wf-node-card.is-skipped { opacity: 0.56; border-style: dashed; }
.wf-node-head { display: flex; align-items: center; justify-content: space-between; gap: 0.3rem; }
.wf-node-badge { font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); text-transform: uppercase; letter-spacing: 0.04em; padding: 0.14rem 0.45rem; border-radius: 999px; background: var(--surface-soft); color: var(--accent); border: 1px solid var(--border-subtle); white-space: nowrap; flex-shrink: 0; max-width: 100%; overflow: hidden; text-overflow: ellipsis; }
.wf-node-card.is-gateway .wf-node-badge { color: var(--status-warn); border-color: color-mix(in oklab, var(--status-warn) 40%, transparent); }
.wf-drag-handle { cursor: grab; border: 0; background: transparent; color: var(--text-subtle); width: 1.5rem; height: 1.5rem; border-radius: 0.4rem; display: inline-flex; align-items: center; justify-content: center; }
.wf-node-title { font-size: calc(0.9rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); line-height: 1.3; word-break: break-word; }
.wf-node-sub { font-size: calc(0.78rem * var(--ui-scale, 1)); color: var(--text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.wf-port { position: absolute; width: 0.85rem; height: 0.85rem; border-radius: 999px; border: 2px solid var(--surface-raised); background: var(--accent); padding: 0; cursor: crosshair; z-index: 5; transition: transform 0.12s ease; }
.wf-port:hover { transform: scale(1.3); }
.wf-port-in { left: -0.46rem; top: 50%; margin-top: -0.425rem; background: var(--border-control); pointer-events: none; }
.wf-port-out { right: -0.46rem; top: 50%; margin-top: -0.425rem; }
.wf-port-true { right: -0.46rem; top: 38%; margin-top: -0.425rem; background: var(--status-ok); }
.wf-port-false { right: -0.46rem; top: 76%; margin-top: -0.425rem; background: var(--status-danger); }
.wf-port-tag { position: absolute; right: 0.75rem; font-family: ui-monospace, monospace; font-size: 9px; font-weight: 700; letter-spacing: 0.03em; pointer-events: none; }
.wf-port-tag.is-true { top: calc(38% - 0.42rem); color: var(--status-ok); }
.wf-port-tag.is-false { top: calc(76% - 0.42rem); color: var(--status-danger); }
.wf-zoom-hud { position: absolute; right: 0.75rem; bottom: 0.75rem; z-index: 25; display: inline-flex; align-items: center; gap: 0.15rem; padding: 0.22rem; border-radius: 999px; background: color-mix(in oklab, var(--surface-raised) 92%, transparent); border: 1px solid var(--border); backdrop-filter: blur(8px); box-shadow: 0 4px 14px rgba(4, 6, 15, 0.22); }
.wf-hud-btn { min-width: 1.85rem; height: 1.85rem; padding: 0 0.45rem; border: 0; border-radius: 999px; background: transparent; color: var(--text-muted); font-size: calc(0.84rem * var(--ui-scale, 1)); font-weight: 600; cursor: pointer; display: inline-flex; align-items: center; justify-content: center; }
.wf-hud-btn:hover { background: var(--hover-tint); color: var(--text); }
.wf-hud-fit { font-size: calc(0.75rem * var(--ui-scale, 1)); font-weight: 500; padding: 0 0.6rem; }
.wf-hud-pct { min-width: 2.9rem; text-align: center; font-family: ui-monospace, monospace; font-size: calc(0.75rem * var(--ui-scale, 1)); color: var(--text-muted); }
.wf-step-list { display: flex; flex-direction: column; gap: 0.55rem; padding: 0.9rem; }
.wf-step-card { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.85rem 1rem; border-radius: 0.9rem; background: var(--surface-raised); border: 1.5px solid var(--border-subtle); cursor: pointer; text-align: start; min-inline-size: 0; }
.wf-step-card > .wb-chip { flex: 0 1 auto; min-inline-size: 0; overflow-wrap: anywhere; white-space: normal; }
.wf-step-card .wf-node-head { justify-content: flex-start; flex-wrap: wrap; min-inline-size: 0; }
.wf-step-card.is-selected { border-color: var(--accent); }
.wf-step-card.is-completed { border-color: var(--status-ok); }
.wf-step-card.is-running { border-color: var(--accent); }
.wf-side-panel {
  min-inline-size: 0; min-block-size: 0; display: flex; flex-direction: column;
  border-radius: 0.75rem; border: 1px solid var(--border-subtle); background: var(--surface-raised); overflow: hidden;
}
.wf-side-heading { display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; padding: 0.5rem 0.65rem; border-block-end: 1px solid var(--border-subtle); }
.wf-side-heading h2 { margin: 0; font-size: calc(0.92rem * var(--ui-scale, 1)); font-weight: 650; }
.wf-side-body { padding: 0.65rem; min-block-size: 0; overflow: auto; overscroll-behavior: contain; overflow-wrap: anywhere; }
.wf-panel-body, #wf-sched-wrap { display: grid; gap: 0.65rem; min-inline-size: 0; }
.wf-weekdays { display: flex; flex-wrap: wrap; gap: 0.45rem 0.75rem; }
.wf-weekdays label { display: inline-flex; align-items: center; gap: 0.3rem; }
.wf-weekdays input { accent-color: var(--accent); }
.wf-panel-body :is(input, select, textarea) { min-inline-size: 0; max-inline-size: 100%; }
.wf-settings-danger { margin-block-start: 0.25rem; padding-block-start: 0.6rem; border-block-start: 1px solid var(--border-subtle); }
.wf-add-dialog:modal { inline-size: min(30rem, calc(100% - 2rem)); overscroll-behavior: contain; }
.wf-add-dialog::backdrop { overflow: hidden; overscroll-behavior: contain; }
.wf-add-dialog .wf-side-heading { padding-inline: 0; }
.wf-step-picker { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 11rem), 1fr)); gap: 0.45rem; padding-block-start: 0.7rem; }
.wf-step-picker button { justify-content: flex-start; text-align: start; }
.wf-branch-row { display: flex; align-items: center; gap: 0.4rem; }
.wf-branch-row select { flex: 1; min-width: 0; }
.wf-branch-lbl-true { color: var(--status-ok) !important; font-weight: 600 !important; }
.wf-branch-lbl-false { color: var(--status-danger) !important; font-weight: 600 !important; }
.wf-run-step { padding: 0.65rem 0.75rem; border-radius: 0.75rem; background: var(--surface-soft); border: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 0.28rem; font-size: calc(0.84rem * var(--ui-scale, 1)); }
.wf-tpl-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); gap: 0.8rem; }
.wf-tpl-card { background: var(--surface-soft); border: 1px solid var(--border-subtle); border-radius: 0.9rem; padding: 0.95rem 1rem; display: flex; flex-direction: column; gap: 0.5rem; }
</style>"""
