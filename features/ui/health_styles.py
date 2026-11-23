"""Styles for local-only Health & Vitality Hub, inline SVG Weight Sparkline & Health Calendar."""

HEALTH_STYLES_CSS: str = r"""<style id="realm-health-styles">
#health-modal[open] { display: flex; flex-direction: column; width: min(64rem, calc(100vw - 2rem)); max-height: min(52rem, 88dvh); padding: 0; overflow: hidden; }
.hl-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14.5rem, 1fr)); gap: 0.75rem; }
.hl-bar { width: 100%; height: 0.48rem; border-radius: 999px; background: color-mix(in oklab, var(--border-subtle) 85%, transparent); overflow: hidden; }
.hl-bar-fill { height: 100%; border-radius: 999px; background: var(--accent); transition: width 0.2s ease; }
.hl-bar-fill.is-posture { background: var(--status-ok, #38D399); }
.hl-alert { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.25rem 0.6rem; border-radius: 999px; font-size: calc(0.73rem * var(--ui-scale, 1)); border: 1px solid color-mix(in oklab, var(--status-danger) 48%, transparent); background: color-mix(in oklab, var(--status-danger) 12%, transparent); color: var(--status-danger); }
.hl-alert[hidden], #hl-cycle-box[hidden] { display: none !important; }
.hl-spark { width: 100%; height: 2.8rem; display: block; }
.hl-spark polyline { fill: none; stroke: var(--accent); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.hl-spark circle { fill: var(--accent); }
.hl-form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr)); gap: 0.55rem; }
.hl-field { display: flex; flex-direction: column; gap: 0.22rem; font-size: calc(0.74rem * var(--ui-scale, 1)); color: var(--text-muted); }
.hl-cal-head { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 0.3rem; text-align: center; font-size: calc(0.7rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.hl-cal-grid { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 0.3rem; }
.hl-cal-cell { min-height: 3.35rem; padding: 0.35rem 0.42rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 72%, transparent); color: var(--text); display: flex; flex-direction: column; justify-content: space-between; align-items: flex-start; cursor: pointer; text-align: left; transition: border-color 0.12s ease, background-color 0.12s ease; }
.hl-cal-cell:hover { border-color: var(--accent); }
.hl-cal-cell.is-today { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 12%, var(--surface-raised)); }
.hl-cal-cell.is-selected { outline: 2px solid var(--accent); outline-offset: -1px; }
.hl-cal-cell.is-pad { opacity: 0.25; cursor: default; pointer-events: none; }
.hl-cal-num { font-size: calc(0.76rem * var(--ui-scale, 1)); font-weight: 600; }
.hl-cal-dots { display: flex; align-items: center; gap: 3px; flex-wrap: wrap; }
.hl-dot { width: 6px; height: 6px; border-radius: 999px; display: inline-block; }
.hl-dot-appt { background: var(--accent); }
.hl-dot-wrk { background: var(--status-ok, #38D399); }
.hl-dot-sym { background: #F59E0B; }
.hl-dot-cyc { background: #EC4899; }
.hl-sev { font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); padding: 0.08rem 0.42rem; border-radius: 999px; border: 1px solid var(--border-subtle); color: var(--text-muted); }
.hl-sev.is-high { border-color: color-mix(in oklab, var(--status-danger) 55%, transparent); color: var(--status-danger); }
</style>"""
