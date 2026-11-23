"""Styles for Programming Studio (Warrior + Mage) & REALM v2.0 Autonomy Tiers Switcher."""

PROG_STYLES_CSS: str = r"""<style id="realm-prog-styles">
#prog-modal[open] { display: flex; flex-direction: column; width: min(68rem, calc(100vw - 2rem)); max-height: min(54rem, 88dvh); padding: 0; overflow: hidden; }
#prog-modal .mod-agent-sel { width: 100%; max-width: none; }
.pr-tier { display: inline-flex; align-items: center; padding: 0.1rem 0.48rem; border-radius: 999px; font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; border: 1px solid var(--border-subtle); }
.pr-tier.is-tier_1 { border-color: color-mix(in oklab, var(--status-ok, #38D399) 55%, transparent); background: color-mix(in oklab, var(--status-ok, #38D399) 12%, transparent); color: var(--status-ok, #38D399); }
.pr-tier.is-tier_2 { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 12%, transparent); color: var(--accent); }
.pr-tier.is-tier_3 { border-color: color-mix(in oklab, light-dark(#B45309, #F59E0B) 55%, transparent); background: color-mix(in oklab, light-dark(#B45309, #F59E0B) 12%, transparent); color: light-dark(#B45309, #F59E0B); }
.pr-ceil-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 0.55rem; }
.pr-ceil-card { display: flex; flex-direction: column; gap: 0.3rem; padding: 0.65rem 0.78rem; border-radius: 0.75rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 75%, transparent); text-align: left; cursor: pointer; transition: border-color 0.15s ease, background-color 0.15s ease; }
.pr-ceil-card:hover { border-color: var(--accent); }
.pr-ceil-card[aria-pressed="true"] { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 12%, var(--surface-raised)); }
.pr-ceil-name { font-size: calc(0.84rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.pr-ceil-sub { font-size: calc(0.74rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.4; }
.pr-diff-pre { margin: 0; padding: 0.75rem 0.85rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 85%, transparent); color: var(--text); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.75rem * var(--ui-scale, 1)); line-height: 1.5; max-height: 22rem; overflow: auto; white-space: pre-wrap; word-break: break-word; }
.pr-approval-bar { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; padding: 0.65rem 0.85rem; border-radius: 0.75rem; border: 1px solid color-mix(in oklab, light-dark(#B45309, #F59E0B) 55%, transparent); background: color-mix(in oklab, light-dark(#B45309, #F59E0B) 12%, var(--surface-raised)); }
.pr-preset-btn { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.42rem 0.7rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 80%, transparent); color: var(--text); font-size: calc(0.78rem * var(--ui-scale, 1)); cursor: pointer; }
.pr-preset-btn:hover { border-color: var(--accent); }
#pr-approval-box[hidden], #pr-ev-wrap[hidden] { display: none !important; }
</style>"""
