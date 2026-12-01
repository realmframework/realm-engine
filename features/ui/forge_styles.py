"""Styles for AI Engineering & Forge Hub (Skills, MCP Client Hub & A2A Delegation)."""

FORGE_STYLES_CSS: str = r"""<style id="realm-forge-styles">
#forge-modal[open] { display: flex; flex-direction: column; width: min(64rem, calc(100vw - 2rem)); max-height: min(52rem, 88dvh); padding: 0; overflow: hidden; }
.fg-split { display: grid; grid-template-columns: minmax(15rem, 1fr) minmax(22rem, 1.45fr); gap: 0.9rem; align-items: start; }
@media (max-width: 820px) { .fg-split { grid-template-columns: 1fr; } }
.fg-inp { width: 100%; border-radius: 0.6rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 82%, transparent); color: var(--text); padding: 0.44rem 0.68rem; font-size: calc(0.8rem * var(--ui-scale, 1)); outline: none; }
.fg-inp:focus { border-color: var(--accent); }
.fg-grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.5rem; }
.fg-tool-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding: 0.45rem 0.6rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 65%, transparent); flex-wrap: wrap; }
.fg-chip { display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.25rem 0.6rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 82%, transparent); color: var(--text-muted); font-size: calc(0.74rem * var(--ui-scale, 1)); cursor: pointer; transition: border-color 0.12s ease, color 0.12s ease; }
.fg-chip:hover { border-color: var(--accent); color: var(--text); }
.fg-approval { display: flex; flex-direction: column; gap: 0.5rem; padding: 0.85rem 1rem; border-radius: 0.8rem; border: 1px solid color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 10%, var(--background)); }
.fg-approval[hidden], .mem-card[hidden], #fg-mcp-result[hidden] { display: none !important; }
.fg-err { color: var(--status-danger); font-size: calc(0.76rem * var(--ui-scale, 1)); }
.fg-ok { color: var(--status-ok, #38D399); font-size: calc(0.76rem * var(--ui-scale, 1)); }
.fg-party-map { width: 100%; height: auto; max-height: 14.5rem; border-radius: 0.72rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 72%, transparent); display: block; }
.fg-node { cursor: pointer; }
.fg-node rect { fill: color-mix(in oklab, var(--background) 88%, transparent); stroke: var(--border-subtle); stroke-width: 1.25; transition: stroke 0.14s ease, fill 0.14s ease; }
.fg-node:hover rect, .fg-node.is-selected rect { stroke: var(--accent); stroke-width: 1.8; fill: color-mix(in oklab, var(--accent) 14%, var(--background)); }
.fg-node-name { fill: var(--text); font-size: 11px; font-weight: 600; font-family: inherit; }
.fg-node-cls { fill: var(--accent); font-size: 8.5px; font-weight: 700; font-family: ui-monospace, monospace; letter-spacing: 0.04em; }
.fg-edge-sel { fill: none; stroke: var(--accent); stroke-width: 1.6; stroke-dasharray: 5 4; opacity: 0.75; }
.fg-edge-hot { fill: none; stroke: var(--accent); stroke-width: 2.2; opacity: 0.92; }
.fg-edge-blk { fill: none; stroke: var(--status-danger); stroke-width: 1.8; stroke-dasharray: 4 3; opacity: 0.88; }
.fg-chk-list { display: flex; flex-direction: column; gap: 0.25rem; max-height: 7.5rem; overflow-y: auto; padding: 0.4rem 0.5rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 70%, transparent); margin-top: 0.25rem; }
.fg-chk-item { display: flex; align-items: center; gap: 0.4rem; font-size: calc(0.76rem * var(--ui-scale, 1)); color: var(--text-muted); cursor: pointer; }
.fg-chk-item:hover { color: var(--text); }
</style>"""
