"""Modules Hub dialog styles and global module-gate visibility rules (Dark & Light WCAG AA)."""

MODULES_STYLES_CSS: str = r"""<style id="realm-modules-styles">
.rail-btn[hidden], .bp-check-item[hidden], [data-mod-gate][hidden] { display: none !important; }
#modules-modal[open] { display: flex; flex-direction: column; width: min(54rem, calc(100vw - 2rem)); max-height: min(46rem, 86dvh); padding: 0; overflow: hidden; }
.mod-head { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 1.05rem 1.35rem; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); }
.mod-head-left { display: flex; align-items: center; gap: 0.65rem; min-width: 0; flex-wrap: wrap; }
.mod-head-actions { display: flex; align-items: center; gap: 0.45rem; flex-shrink: 0; }
.mod-pill { display: inline-flex; align-items: center; padding: 0.16rem 0.56rem; border-radius: 999px; border: 1px solid color-mix(in oklab, var(--accent) 36%, transparent); background: color-mix(in oklab, var(--accent) 13%, transparent); color: var(--accent); font-family: ui-monospace, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); font-weight: 600; white-space: nowrap; }
.mod-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 1.15rem 1.35rem 1.4rem; display: flex; flex-direction: column; gap: 1.25rem; }
.mod-sec-head { display: flex; align-items: baseline; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.55rem; flex-wrap: wrap; }
.mod-sec-title { font-family: ui-monospace, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); }
.mod-sec-sub { font-size: calc(0.78rem * var(--ui-scale, 1)); color: var(--text-muted); }
.mod-core-strip { display: flex; flex-wrap: wrap; gap: 0.45rem; }
.mod-core-chip { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.32rem 0.68rem; border-radius: 0.6rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 80%, transparent); font-size: calc(0.77rem * var(--ui-scale, 1)); color: var(--text-muted); }
.mod-core-dot { width: 0.42rem; height: 0.42rem; border-radius: 999px; background: var(--accent); flex-shrink: 0; }
.mod-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(21.5rem, 1fr)); gap: 0.75rem; }
.mod-card { display: flex; flex-direction: column; gap: 0.55rem; padding: 0.9rem 1rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 86%, transparent); transition: border-color 0.14s ease, background-color 0.14s ease; }
.mod-card.is-enabled { border-color: color-mix(in oklab, var(--accent) 44%, transparent); background: color-mix(in oklab, var(--background) 80%, var(--accent) 6%); }
.mod-card.is-planned { opacity: 0.78; }
.mod-card-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.75rem; }
.mod-card-title { font-size: calc(0.92rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); line-height: 1.3; }
.mod-card-tag { font-size: calc(0.79rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.45; }
.mod-badges { display: flex; flex-wrap: wrap; gap: 0.32rem; align-items: center; }
.mod-badge { display: inline-flex; align-items: center; padding: 0.1rem 0.48rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 70%, transparent); font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); color: var(--text-muted); }
.mod-badge-cls { border-color: color-mix(in oklab, var(--accent) 34%, transparent); color: var(--accent); background: color-mix(in oklab, var(--accent) 10%, transparent); text-transform: uppercase; letter-spacing: 0.04em; }
.mod-badge-priv { border-color: color-mix(in oklab, #10B981 36%, transparent); color: light-dark(#15803D, #34D399); background: color-mix(in oklab, #10B981 10%, transparent); }
.mod-badge-soon { border-style: dashed; color: var(--text-subtle); }
.mod-caps { display: flex; flex-wrap: wrap; gap: 0.3rem; }
.mod-cap { font-size: calc(0.72rem * var(--ui-scale, 1)); color: var(--text-subtle); padding: 0.1rem 0.45rem; border-radius: 0.4rem; background: color-mix(in oklab, var(--surface-raised) 62%, transparent); }
.mod-agent-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding-top: 0.45rem; margin-top: auto; border-top: 1px solid var(--border-subtle); }
.mod-agent-lbl { font-size: calc(0.74rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.mod-agent-sel { max-width: 11.5rem; height: 1.75rem; padding: 0 1.65rem 0 0.5rem; border-radius: 0.48rem; border: 1px solid var(--border-subtle); background-color: var(--surface-raised); color: var(--text); font-size: calc(0.76rem * var(--ui-scale, 1)); cursor: pointer; }
.mod-foot { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.8rem 1.35rem; border-top: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); flex-wrap: wrap; }
.mod-foot-note { font-size: calc(0.75rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.rail-mod-count { position: absolute; bottom: 3px; right: 3px; min-width: 14px; height: 14px; padding: 0 3px; border-radius: 999px; background: var(--accent); color: var(--text-on-accent); font-family: ui-monospace, monospace; font-size: 9px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; line-height: 1; }
.rail-mod-count[hidden] { display: none !important; }
.ob-mod-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr)); gap: 0.45rem; }
.ob-mod-chip { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding: 0.5rem 0.7rem; border-radius: 0.7rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent); text-align: left; cursor: pointer; transition: border-color 0.13s ease, background-color 0.13s ease; }
.ob-mod-chip[aria-pressed="true"] { border-color: color-mix(in oklab, var(--accent) 48%, transparent); background: color-mix(in oklab, var(--accent) 12%, transparent); }
@media (max-width: 640px) { .mod-grid { grid-template-columns: minmax(0, 1fr); } }
</style>"""
