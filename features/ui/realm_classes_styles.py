"""Styles for the REALM 5-Class Agent Framework (picker cards, What/Why guide, and semantic class badges)."""

REALM_CLASSES_STYLES_CSS: str = r"""<style id="realm-classes-styles">
.rc-filter-row { display: flex; align-items: center; justify-content: space-between; gap: 0.45rem; flex-wrap: wrap; }
.rc-filter-pills { display: flex; align-items: center; gap: 0.3rem; flex-wrap: wrap; }
.rc-pill { display: inline-flex; align-items: center; gap: 0.32rem; padding: 0.24rem 0.6rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent); color: var(--text-muted); font-size: calc(0.74rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; transition: border-color 0.13s ease, background-color 0.13s ease, color 0.13s ease; }
.rc-pill:hover { border-color: var(--border); color: var(--text); }
.rc-pill[aria-pressed="true"] { border-color: color-mix(in oklab, var(--rc-fg, var(--accent)) 48%, transparent); background: color-mix(in oklab, var(--rc-fg, var(--accent)) 14%, transparent); color: var(--rc-fg, var(--accent)); font-weight: 600; }
.rc-guide-panel { display: grid; grid-template-columns: repeat(auto-fill, minmax(15.5rem, 1fr)); gap: 0.55rem; padding: 0.75rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 88%, transparent); }
.rc-guide-panel[hidden] { display: none !important; }
.rc-guide-card { display: flex; flex-direction: column; gap: 0.32rem; padding: 0.68rem 0.78rem; border-radius: 0.72rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 74%, transparent); }
.rc-guide-head { display: flex; align-items: center; gap: 0.42rem; color: var(--rc-fg, var(--text)); font-size: calc(0.82rem * var(--ui-scale, 1)); font-weight: 600; }
.rc-guide-arch { font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); color: var(--accent); }
.rc-guide-copy { font-size: calc(0.75rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.42; margin: 0; }
.rc-picker-wrap { display: flex; flex-direction: column; gap: 0.55rem; }
.rc-picker-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(7.6rem, 1fr)); gap: 0.42rem; }
.rc-pick-card { display: flex; flex-direction: column; align-items: flex-start; gap: 0.22rem; padding: 0.55rem 0.65rem; border-radius: 0.75rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 86%, transparent); color: var(--text-muted); text-align: left; cursor: pointer; transition: border-color 0.13s ease, background-color 0.13s ease, color 0.13s ease; }
.rc-pick-card:hover { border-color: var(--border); color: var(--text); }
.rc-pick-card[aria-pressed="true"] { border-color: color-mix(in oklab, var(--rc-fg, var(--accent)) 55%, transparent); background: color-mix(in oklab, var(--rc-fg, var(--accent)) 13%, transparent); color: var(--text); }
.rc-pick-top { display: flex; align-items: center; gap: 0.38rem; font-size: calc(0.81rem * var(--ui-scale, 1)); font-weight: 600; color: inherit; }
.rc-pick-card[aria-pressed="true"] .rc-pick-top { color: var(--rc-fg, var(--accent)); }
.rc-pick-sub { font-size: calc(0.69rem * var(--ui-scale, 1)); color: var(--text-subtle); line-height: 1.3; }
.rc-detail-card { display: flex; flex-direction: column; gap: 0.45rem; padding: 0.75rem 0.9rem; border-radius: 0.85rem; border: 1px solid color-mix(in oklab, var(--rc-fg, var(--accent)) 32%, var(--border-subtle)); background: color-mix(in oklab, var(--background) 86%, var(--rc-fg, var(--accent)) 5%); }
.rc-detail-card[hidden] { display: none !important; }
.rc-detail-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; }
.rc-detail-row { font-size: calc(0.77rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.45; margin: 0; }
.rc-detail-row strong { color: var(--text); font-weight: 600; }
.rc-detail-chips { display: flex; flex-wrap: wrap; gap: 0.3rem; }
.rc-chip { font-size: calc(0.7rem * var(--ui-scale, 1)); padding: 0.12rem 0.48rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 70%, transparent); color: var(--text-muted); }
[data-rc="warrior"] { --rc-fg: light-dark(#0369A1, #38BDF8); }
[data-rc="mage"] { --rc-fg: light-dark(#5B21B6, #A78BFA); }
[data-rc="hunter"] { --rc-fg: light-dark(#B45309, #FBBF24); }
[data-rc="cleric"] { --rc-fg: light-dark(#047857, #34D399); }
[data-rc="bard"] { --rc-fg: light-dark(#BE185D, #F472B6); }
.rc-badge { display: inline-flex; align-items: center; gap: 0.28rem; padding: 0.1rem 0.48rem; border-radius: 999px; border: 1px solid color-mix(in oklab, var(--rc-fg, var(--accent)) 34%, transparent); background: color-mix(in oklab, var(--rc-fg, var(--accent)) 11%, transparent); color: var(--rc-fg, var(--accent)); font-family: ui-monospace, monospace; font-size: calc(0.67rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; white-space: nowrap; line-height: 1.3; }
.rc-badge.is-compact { padding: 0.06rem 0.4rem; font-size: calc(0.62rem * var(--ui-scale, 1)); gap: 0.24rem; }
.rc-icon-inline { display: inline-flex; align-items: center; color: var(--rc-fg, var(--accent)); vertical-align: middle; flex-shrink: 0; }
.rc-badge svg, .rc-pick-top svg, .rc-pill svg, .rc-guide-head svg, .rc-icon-inline svg { width: 13px; height: 13px; flex-shrink: 0; }
.rc-badge.is-compact svg { width: 11.5px; height: 11.5px; }
</style>"""
