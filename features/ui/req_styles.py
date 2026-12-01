"""Styles for Requirements Engineering Studio (Mage + Hunter), MoSCoW badges & responsive Traceability Matrix."""

REQ_STYLES_CSS: str = r"""<style id="realm-req-styles">
#req-modal[open] { display: flex; flex-direction: column; width: min(68rem, calc(100vw - 2rem)); max-height: min(54rem, 88dvh); padding: 0; overflow: hidden; }
.req-kpi-row { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
.req-filter-bar { display: grid; grid-template-columns: minmax(10rem, 1.5fr) repeat(3, minmax(7.5rem, 1fr)); gap: 0.45rem; }
.req-filter-bar .mod-agent-sel, #rq-item-form .mod-agent-sel { width: 100%; max-width: none; }
@media (max-width: 720px) { .req-filter-bar { grid-template-columns: 1fr 1fr; } }
.req-prio, .req-score, .req-sev { display: inline-flex; align-items: center; padding: 0.1rem 0.48rem; border-radius: 999px; font-family: ui-monospace, monospace; font-size: calc(0.69rem * var(--ui-scale, 1)); font-weight: 600; border: 1px solid var(--border-subtle); text-transform: uppercase; letter-spacing: 0.03em; }
.req-prio.is-must, .req-score.is-bad, .req-sev.is-high { border-color: color-mix(in oklab, var(--status-danger) 55%, transparent); background: color-mix(in oklab, var(--status-danger) 12%, transparent); color: var(--status-danger); }
.req-prio.is-should { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 12%, transparent); color: var(--accent); }
.req-prio.is-could { border-color: color-mix(in oklab, light-dark(#6D28D9, #A78BFA) 45%, transparent); background: color-mix(in oklab, light-dark(#6D28D9, #A78BFA) 12%, transparent); color: light-dark(#6D28D9, #A78BFA); }
.req-prio.is-wont, .req-sev.is-low { color: var(--text-muted); background: color-mix(in oklab, var(--surface-raised) 80%, transparent); }
.req-score.is-good { border-color: color-mix(in oklab, var(--status-ok, #38D399) 55%, transparent); background: color-mix(in oklab, var(--status-ok, #38D399) 12%, transparent); color: var(--status-ok, #38D399); }
.req-score.is-warn, .req-sev.is-medium { border-color: color-mix(in oklab, light-dark(#B45309, #F59E0B) 50%, transparent); background: color-mix(in oklab, light-dark(#B45309, #F59E0B) 12%, transparent); color: light-dark(#B45309, #F59E0B); }
.req-ac-row { display: flex; flex-direction: column; gap: 0.35rem; padding: 0.55rem 0.65rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 65%, transparent); }
.req-table-wrap { overflow: auto; max-inline-size: 100%; max-block-size: min(26rem, 52dvh); container-type: inline-size; border: 1px solid var(--border-subtle); border-radius: 0.75rem; background: var(--surface-raised); }
.req-table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: calc(0.8rem * var(--ui-scale, 1)); text-align: left; }
.req-table thead { position: sticky; inset-block-start: 0; z-index: 2; background: var(--surface-raised); }
.req-table th { padding: 0.55rem 0.7rem; font-weight: 600; color: var(--text-muted); border-bottom: 1px solid var(--border-subtle); white-space: nowrap; }
.req-table td { padding: 0.52rem 0.7rem; color: var(--text); border-bottom: 1px solid var(--border-subtle); vertical-align: middle; }
.req-table tbody th { position: sticky; inset-inline-start: 0; z-index: 1; background: var(--surface-raised); font-family: ui-monospace, monospace; color: var(--accent); border-right: 1px solid var(--border-subtle); }
@container (width < 600px) {
  .req-table, .req-table thead, .req-table tbody, .req-table tr, .req-table th, .req-table td { display: block; }
  .req-table thead { display: none; }
  .req-table tr { margin: 0.5rem; border: 1px solid var(--border-subtle); border-radius: 0.65rem; overflow: hidden; }
  .req-table tbody th { position: sticky; inset-block-start: 0; z-index: 2; border-right: 0; }
  .req-table td::before { content: attr(data-col) ": "; font-weight: 600; color: var(--text-muted); margin-right: 0.35rem; }
}
.req-drift-row { display: flex; flex-wrap: wrap; gap: 0.4rem; font-size: calc(0.75rem * var(--ui-scale, 1)); }
</style>"""
