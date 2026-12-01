"""Modules Hub dialog styles and global module-gate visibility rules (Dark & Light WCAG AA)."""

MODULES_STYLES_CSS: str = r"""<style id="realm-modules-styles">
.rail-btn[hidden], .bp-check-item[hidden], [data-mod-gate][hidden] { display: none !important; }
#modules-modal[open] { display: flex; flex-direction: column; width: min(56rem, calc(100vw - 2rem)); max-height: min(47rem, 86dvh); padding: 0; overflow: hidden; }
.mod-head { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 1.05rem 1.4rem; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); }
.mod-head-left { display: flex; align-items: center; gap: 0.65rem; min-width: 0; flex-wrap: wrap; }
.mod-head-actions { display: flex; align-items: center; gap: 0.5rem; flex-shrink: 0; }
.mod-pill { display: inline-flex; align-items: center; padding: 0.16rem 0.56rem; border-radius: 999px; border: 1px solid color-mix(in oklab, var(--accent) 36%, transparent); background: color-mix(in oklab, var(--accent) 13%, transparent); color: var(--accent); font-family: ui-monospace, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); font-weight: 600; white-space: nowrap; }
.mod-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 1.25rem 1.4rem 1.5rem; display: flex; flex-direction: column; gap: 1.35rem; }
.mod-sec-head { display: flex; align-items: baseline; justify-content: space-between; gap: 0.5rem 1.25rem; margin-bottom: 0.85rem; flex-wrap: wrap; }
.mod-sec-title { font-family: ui-monospace, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); margin: 0; }
.mod-sec-sub { font-size: calc(0.78rem * var(--ui-scale, 1)); color: var(--text-muted); }
.mod-packs-bar { display: flex; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 1.15rem; }
.mod-packs-lbl { font-size: calc(0.76rem * var(--ui-scale, 1)); color: var(--text-subtle); margin-right: 0.25rem; }
.mod-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(19.5rem, 1fr)); gap: 1rem; }
.mod-card { display: flex; flex-direction: column; gap: 0.65rem; padding: 1.05rem 1.15rem; border-radius: 0.95rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); background-image: var(--accent-sheen); backdrop-filter: blur(16px) saturate(125%); -webkit-backdrop-filter: blur(16px) saturate(125%); box-shadow: var(--card-shadow); transition: border-color 0.16s ease, background-color 0.16s ease, transform 0.16s ease, box-shadow 0.16s ease; }
.mod-card:hover { transform: translateY(-1px); border-color: color-mix(in oklab, var(--accent) 42%, var(--border)); box-shadow: var(--card-shadow-hover); }
.mod-card.is-enabled { border-color: color-mix(in oklab, var(--accent) 52%, transparent); background: color-mix(in oklab, var(--surface-glass) 88%, var(--accent) 12%); }
.mod-card.is-planned { opacity: 0.78; }
.mod-card-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.85rem; }
.mod-card-title { font-size: calc(0.93rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); line-height: 1.3; }
.mod-card-tag { font-size: calc(0.79rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.48; margin: 0.3rem 0 0; }
.mod-badges { display: flex; flex-wrap: wrap; gap: 0.35rem; align-items: center; }
.mod-badge { display: inline-flex; align-items: center; padding: 0.12rem 0.52rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 70%, transparent); font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); color: var(--text-muted); }
.mod-badge-cls { border-color: color-mix(in oklab, var(--accent) 34%, transparent); color: var(--accent); background: color-mix(in oklab, var(--accent) 10%, transparent); text-transform: uppercase; letter-spacing: 0.04em; }
.mod-badge-priv { border-color: color-mix(in oklab, #10B981 36%, transparent); color: light-dark(#15803D, #34D399); background: color-mix(in oklab, #10B981 10%, transparent); }
.mod-badge-labs { border-color: color-mix(in oklab, #F59E0B 40%, transparent); color: #FCD34D; color: light-dark(#B45309, #FCD34D); background: color-mix(in oklab, #F59E0B 12%, transparent); text-transform: uppercase; letter-spacing: 0.04em; }
.mod-badge-soon { border-style: dashed; color: var(--text-subtle); }
.mod-labs-sec { padding-top: 1.25rem; border-top: 1px dashed var(--border-subtle); }
.mod-card.is-labs:not(.is-enabled) { border-style: dashed; opacity: 0.9; }
.mod-caps { display: flex; flex-wrap: wrap; gap: 0.38rem; margin-top: auto; padding-top: 0.35rem; }
.mod-cap { font-size: calc(0.72rem * var(--ui-scale, 1)); color: var(--text-subtle); padding: 0.14rem 0.5rem; border-radius: 0.42rem; background: color-mix(in oklab, var(--surface-raised) 62%, transparent); }
.mod-agent-sel { max-width: 11.5rem; height: 1.75rem; padding: 0 1.65rem 0 0.5rem; border-radius: 0.48rem; border: 1px solid var(--border-subtle); background-color: var(--surface-raised); color: var(--text); font-size: calc(0.76rem * var(--ui-scale, 1)); cursor: pointer; }
.mod-foot { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.85rem 1.4rem; border-top: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); flex-wrap: wrap; }
.mod-foot-note { font-size: calc(0.75rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.rail-mod-count { position: absolute; bottom: 3px; right: 3px; min-width: 14px; height: 14px; padding: 0 3px; border-radius: 999px; background: var(--accent); color: var(--text-on-accent); font-family: ui-monospace, monospace; font-size: 9px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; line-height: 1; }
.rail-mod-count[hidden] { display: none !important; }
.ob-mod-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr)); gap: 0.5rem; }
.ob-mod-chip { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding: 0.52rem 0.72rem; border-radius: 0.7rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent); text-align: left; cursor: pointer; transition: border-color 0.13s ease, background-color 0.13s ease; }
.ob-mod-chip[aria-pressed="true"] { border-color: color-mix(in oklab, var(--accent) 48%, transparent); background: color-mix(in oklab, var(--accent) 12%, transparent); }
@media (max-width: 640px) { .mod-grid { grid-template-columns: minmax(0, 1fr); } }
</style>"""
