"""Single-bar Bottom Panel & xterm.js Terminal styles (Theme-Synced & Classic Neutral)."""

TERMINAL_STYLES_CSS: str = r"""<style id="realm-terminal-styles">
:root {
  --term-bg-solid: color-mix(in oklab, var(--surface-raised) 94%, var(--accent-seed) 6%);
  --term-text: var(--text); --term-muted: var(--text-muted); --term-subtle: var(--text-subtle); --term-prompt: var(--accent);
  --term-selection: color-mix(in oklab, var(--accent) 28%, transparent);
  --term-pill-bg: color-mix(in oklab, var(--accent) 16%, transparent); --term-pill-border: color-mix(in oklab, var(--accent) 38%, transparent);
  --term-red: #C53030; --term-green: #15803D; --term-yellow: #A16207; --term-blue: #1D4ED8; --term-magenta: #7E22CE; --term-cyan: #0369A1;
}
#bottom-terminal-pane[data-term-theme="neutral"] {
  --term-bg-solid: #FAFAFB; --term-text: #1F2328; --term-muted: #59636E; --term-subtle: #656D76; --term-prompt: #1F2328;
  --term-selection: rgba(9, 105, 218, 0.22);
  --term-red: #CF222E; --term-green: #1A7F37; --term-yellow: #9A6700; --term-blue: #0969DA; --term-magenta: #8250DF; --term-cyan: #1B7C83;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) { --term-bg-solid: color-mix(in oklab, var(--background) 92%, var(--accent-seed) 8%); --term-red: #F87171; --term-green: #4ADE80; --term-yellow: #FBBF24; --term-blue: #60A5FA; --term-magenta: #C084FC; --term-cyan: #38BDF8; }
  :root:not([data-theme="light"]) #bottom-terminal-pane[data-term-theme="neutral"] { --term-bg-solid: #0D1117; --term-text: #E6EDF3; --term-muted: #8B949E; --term-subtle: #6E7681; --term-prompt: #E6EDF3; --term-selection: rgba(88, 166, 255, 0.28); --term-red: #FF7B72; --term-green: #3FB950; --term-yellow: #D29922; --term-blue: #58A6FF; --term-magenta: #BC8CFF; --term-cyan: #39C5CF; }
}
:root[data-theme="dark"] { --term-bg-solid: color-mix(in oklab, var(--background) 92%, var(--accent-seed) 8%); --term-red: #F87171; --term-green: #4ADE80; --term-yellow: #FBBF24; --term-blue: #60A5FA; --term-magenta: #C084FC; --term-cyan: #38BDF8; }
:root[data-theme="dark"] #bottom-terminal-pane[data-term-theme="neutral"] { --term-bg-solid: #0D1117; --term-text: #E6EDF3; --term-muted: #8B949E; --term-subtle: #6E7681; --term-prompt: #E6EDF3; --term-selection: rgba(88, 166, 255, 0.28); --term-red: #FF7B72; --term-green: #3FB950; --term-yellow: #D29922; --term-blue: #58A6FF; --term-magenta: #BC8CFF; --term-cyan: #39C5CF; }
@supports (color: light-dark(white, black)) {
  :root {
    --term-bg-solid: light-dark(color-mix(in oklab, var(--surface-raised) 94%, var(--accent-seed) 6%), color-mix(in oklab, var(--background) 92%, var(--accent-seed) 8%));
    --term-red: light-dark(#C53030, #F87171); --term-green: light-dark(#15803D, #4ADE80); --term-yellow: light-dark(#A16207, #FBBF24);
    --term-blue: light-dark(#1D4ED8, #60A5FA); --term-magenta: light-dark(#7E22CE, #C084FC); --term-cyan: light-dark(#0369A1, #38BDF8);
  }
  #bottom-terminal-pane[data-term-theme="neutral"] {
    --term-bg-solid: light-dark(#FAFAFB, #0D1117); --term-text: light-dark(#1F2328, #E6EDF3); --term-muted: light-dark(#59636E, #8B949E);
    --term-subtle: light-dark(#656D76, #6E7681); --term-prompt: light-dark(#1F2328, #E6EDF3); --term-selection: light-dark(rgba(9, 105, 218, 0.22), rgba(88, 166, 255, 0.28));
    --term-red: light-dark(#CF222E, #FF7B72); --term-green: light-dark(#1A7F37, #3FB950); --term-yellow: light-dark(#9A6700, #D29922);
    --term-blue: light-dark(#0969DA, #58A6FF); --term-magenta: light-dark(#8250DF, #BC8CFF); --term-cyan: light-dark(#1B7C83, #39C5CF);
  }
}
#bottom-terminal-pane[hidden], #bottom-panel-frame[hidden], .wb-embed-frame[hidden], #bp-term-actions[hidden] { display: none !important; }
#bottom-panel > .wb-zone-bar { height: 36px; min-height: 36px; padding: 0 0.55rem; }
.term-inline-acts { display: inline-flex; align-items: center; gap: 0.24rem; flex-shrink: 0; }
.term-ses-select {
  max-width: 9.5rem; height: 1.65rem; padding: 0 1.45rem 0 0.5rem !important; border-radius: 0.45rem;
  border: 1px solid var(--border-subtle); background-color: var(--surface-raised); color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.73rem * var(--ui-scale, 1));
  cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  appearance: none !important; -webkit-appearance: none !important;
  background-position: right 0.45rem center; background-size: 0.65rem;
}
.term-hdr-btn { width: 1.7rem !important; height: 1.7rem !important; border-radius: 0.42rem !important; }
.term-hdr-pill { height: 1.65rem; padding: 0 0.5rem !important; font-size: calc(0.73rem * var(--ui-scale, 1)) !important; }
#term-theme-btn[aria-pressed="true"] { border-color: var(--term-pill-border); background: var(--term-pill-bg); color: var(--term-prompt); }
.bp-bar-sep { inline-size: 1px; block-size: 1rem; background: var(--border-subtle); margin-inline: 0.2rem; flex-shrink: 0; }
.term-pane { flex: 1 1 auto; min-height: 0; height: 100%; display: flex; flex-direction: column; overflow: hidden; background: var(--term-bg-solid); color: var(--term-text); }
.term-stage { position: relative; flex: 1 1 auto; min-height: 0; width: 100%; height: 100%; padding: 0.35rem 0.65rem 0.4rem; overflow: hidden; background: var(--term-bg-solid); }
.term-empty { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.65rem; }
.term-empty[hidden] { display: none !important; }
.term-slot { width: 100%; height: 100%; display: block; }
.term-slot[hidden] { display: none !important; }
.term-stage .xterm { height: 100%; }
.term-stage .xterm-viewport { background-color: transparent !important; scrollbar-width: thin; }
.term-stage .xterm-viewport::-webkit-scrollbar { display: block; width: 6px; }
.term-stage .xterm-viewport::-webkit-scrollbar-thumb { background: var(--border); border-radius: 999px; }
@media (max-width: 1060px) { .term-ses-select { max-width: 6.5rem; } }
.ts-popover { width: min(29rem, calc(100vw - 2rem)) !important; max-width: min(29rem, calc(100vw - 2rem)) !important; max-height: min(28rem, 68vh); padding: 0.78rem 0.85rem; overflow: hidden; }
.ts-popover:is(:popover-open, .\:popover-open) { display: flex; flex-direction: column; gap: 0.55rem; }
#term-snippets-popover [hidden] { display: none !important; }
.ts-list { display: flex; flex-direction: column; gap: 0.42rem; overflow-y: auto; max-height: 17.5rem; padding-right: 0.1rem; }
.ts-card { display: flex; flex-direction: column; gap: 0.32rem; padding: 0.52rem 0.62rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 88%, transparent); }
.ts-card:hover { border-color: color-mix(in oklab, var(--accent) 45%, var(--border-subtle)); }
.ts-cmd-pre { margin: 0; padding: 0.34rem 0.48rem; border-radius: 0.45rem; background: color-mix(in oklab, var(--surface-raised) 70%, #02040a); color: #93C5FD; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.71rem; line-height: 1.4; white-space: pre-wrap; word-break: break-all; max-height: 4.5rem; overflow: hidden; cursor: pointer; }
</style>"""
