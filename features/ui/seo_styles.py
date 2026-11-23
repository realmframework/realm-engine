"""Styles for SEO, AEO & GEO Studio (Bard + Hunter)."""

SEO_STYLES_CSS: str = r"""<style id="realm-seo-styles">
#seo-modal[open] { display: flex; flex-direction: column; width: min(68rem, calc(100vw - 2rem)); max-height: min(54rem, 88dvh); padding: 0; overflow: hidden; }
#seo-modal .mod-agent-sel { width: 100%; max-width: none; }
#seo-modal select[data-seo-st] { width: auto; padding: 0.15rem 1.8rem 0.15rem 0.45rem; font-size: 0.72rem; }
.seo-score-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(11.5rem, 1fr)); gap: 0.65rem; }
.seo-score-grid .mem-card-top { flex-wrap: nowrap; gap: 0.35rem; }
.seo-score-grid .mem-card-title { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.seo-score-grid .req-score { flex-shrink: 0; }
.seo-pillar { display: inline-flex; align-items: center; padding: 0.1rem 0.48rem; border-radius: 999px; font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; border: 1px solid var(--border-subtle); }
.seo-pillar.is-seo { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 12%, transparent); color: var(--accent); }
.seo-pillar.is-aeo { border-color: color-mix(in oklab, light-dark(#6D28D9, #A78BFA) 50%, transparent); background: color-mix(in oklab, light-dark(#6D28D9, #A78BFA) 12%, transparent); color: light-dark(#6D28D9, #A78BFA); }
.seo-pillar.is-geo { border-color: color-mix(in oklab, var(--status-ok, #38D399) 55%, transparent); background: color-mix(in oklab, var(--status-ok, #38D399) 12%, transparent); color: var(--status-ok, #38D399); }
.seo-bar-aeo { background: light-dark(#6D28D9, #A78BFA); }
.seo-bar-geo { background: var(--status-ok, #38D399); }
.seo-chips { display: flex; flex-wrap: wrap; gap: 0.4rem; align-items: center; }
.seo-hist-btn { display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.25rem 0.55rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 75%, transparent); color: var(--text); font-size: calc(0.75rem * var(--ui-scale, 1)); cursor: pointer; }
.seo-hist-btn:hover, .seo-hist-btn.is-active { border-color: var(--accent); }
#seo-live-hint[hidden], #seo-qa-box[hidden], #seo-steps-box[hidden], #seo-bots-row[hidden] { display: none !important; }
</style>"""
