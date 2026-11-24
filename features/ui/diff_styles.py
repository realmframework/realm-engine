"""Styles for VS Code-style Side-by-Side / Inline Git Diff Tab, Commit File Tree & Link Hover Bar."""

DIFF_STYLES_CSS: str = r"""<style id="realm-diff-styles">
.gd-tab-bar { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.65rem; padding: 0.42rem 0.9rem; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 76%, var(--background)); }
.gd-tab-head { display: flex; align-items: center; gap: 0.45rem; min-width: 0; font-size: calc(0.79rem * var(--ui-scale, 1)); color: var(--text); }
.gd-tab-path { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.gd-rev-pill { padding: 0.1rem 0.48rem; border-radius: 999px; background: color-mix(in oklab, var(--accent) 14%, transparent); border: 1px solid color-mix(in oklab, var(--accent) 28%, transparent); color: var(--accent); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.69rem * var(--ui-scale, 1)); white-space: nowrap; flex-shrink: 0; }
.gd-stat { display: inline-flex; align-items: center; gap: 0.35rem; font-family: ui-monospace, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); font-weight: 600; flex-shrink: 0; }
.gd-stat-add { color: #38D399; }
.gd-stat-del { color: #FCA5A5; }
.gd-tab-ctrls { display: inline-flex; align-items: center; gap: 0.35rem; flex-shrink: 0; }
.gd-col-headers { flex: none; display: grid; grid-template-columns: 1fr 1fr; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-soft) 58%, var(--background)); font-family: ui-monospace, monospace; font-size: calc(0.7rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.gd-col-headers > div { padding: 0.28rem 0.85rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.gd-col-headers > div:first-child { border-inline-end: 1px solid var(--border-subtle); }
.gd-scroll { flex: 1 1 auto; min-height: 0; overflow: auto; overscroll-behavior: contain; background: var(--background); font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: calc(0.81rem * var(--ui-scale, 1)); line-height: 1.58; tab-size: 2; }
.gd-split-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); min-width: 100%; }
.gd-pane-cell { display: flex; min-width: 0; border-bottom: 1px solid color-mix(in oklab, var(--border-subtle) 30%, transparent); }
.gd-pane-left { border-inline-end: 1px solid var(--border-subtle); }
.gd-ln { flex: none; width: 3.1rem; padding: 0 0.55rem 0 0.35rem; text-align: right; color: color-mix(in oklab, var(--text-subtle) 72%, transparent); user-select: none; -webkit-user-select: none; font-size: calc(0.74rem * var(--ui-scale, 1)); }
.gd-sig { flex: none; width: 1.1rem; text-align: center; user-select: none; -webkit-user-select: none; font-weight: 700; opacity: 0.85; }
.gd-code { flex: 1 1 auto; min-width: 0; padding-inline-end: 0.8rem; white-space: pre-wrap; word-break: break-word; color: var(--text); }
.gd-row-del { background: rgba(239, 68, 68, 0.13); }
.gd-row-del .gd-sig { color: #FCA5A5; }
.gd-row-add { background: rgba(56, 211, 153, 0.13); }
.gd-row-add .gd-sig { color: #38D399; }
.gd-row-pad { background: repeating-linear-gradient(-45deg, transparent, transparent 6px, color-mix(in oklab, var(--text) 4%, transparent) 6px, color-mix(in oklab, var(--text) 4%, transparent) 12px); }
.gd-tok-del { background: rgba(239, 68, 68, 0.34); border-radius: 3px; padding: 0 1px; }
.gd-tok-add { background: rgba(56, 211, 153, 0.32); border-radius: 3px; padding: 0 1px; }
[data-theme="light"] .gd-row-del { background: rgba(220, 38, 38, 0.1); }
[data-theme="light"] .gd-row-add { background: rgba(22, 163, 74, 0.11); }
[data-theme="light"] .gd-tok-del { background: rgba(220, 38, 38, 0.25); }
[data-theme="light"] .gd-tok-add { background: rgba(22, 163, 74, 0.25); }
.gd-inline-row { display: flex; min-width: 0; border-bottom: 1px solid color-mix(in oklab, var(--border-subtle) 28%, transparent); }
.gd-empty-box { padding: 2.2rem 1.5rem; text-align: center; color: var(--text-subtle); font-family: system-ui, -apple-system, sans-serif; font-size: calc(0.86rem * var(--ui-scale, 1)); }
.git-commit-group { display: flex; flex-direction: column; }
.git-commit-row.is-expanded { background: color-mix(in oklab, var(--accent) 10%, transparent); }
.git-commit-files { display: flex; flex-direction: column; margin-inline-start: 0.72rem; padding-inline-start: 0.55rem; border-inline-start: 1.5px solid color-mix(in oklab, var(--accent) 34%, var(--border)); padding-block: 0.12rem 0.3rem; gap: 1px; }
.git-cf-row { display: flex; align-items: center; gap: 0.32rem; width: 100%; padding: 0.2rem 0.35rem; border: 0; border-radius: 0.42rem; background: transparent; color: var(--text-muted); text-align: left; cursor: pointer; font-size: calc(0.75rem * var(--ui-scale, 1)); }
.git-cf-row:hover { background: var(--hover-tint); color: var(--text); }
.git-cf-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.md-link-hover-bar { position: fixed; left: 0.75rem; bottom: 0.7rem; z-index: 75; max-width: min(40rem, calc(100vw - 2rem)); display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.32rem 0.72rem; border-radius: 0.55rem; background: color-mix(in oklab, var(--surface-raised) 95%, var(--background)); border: 1px solid color-mix(in oklab, var(--accent) 36%, var(--border)); box-shadow: 0 8px 24px rgba(0, 0, 0, 0.42); color: var(--text); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); pointer-events: none; overflow: hidden; }
.md-link-hover-bar[hidden], #md-link-context-menu [hidden] { display: none !important; }
.md-link-hover-url { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--accent); }
.md-link-hover-hint { flex-shrink: 0; color: var(--text-subtle); font-family: system-ui, -apple-system, sans-serif; font-size: calc(0.69rem * var(--ui-scale, 1)); }
.insp-src-seg { display: inline-flex; width: 100%; padding: 0.18rem; border-radius: 0.6rem; background: color-mix(in oklab, var(--background) 85%, transparent); border: 1px solid var(--border-subtle); gap: 0.18rem; }
.insp-src-btn { flex: 1; padding: 0.32rem 0.55rem; border: 0; border-radius: 0.45rem; background: transparent; color: var(--text-muted); font-size: calc(0.74rem * var(--ui-scale, 1)); font-weight: 600; cursor: pointer; transition: background-color 0.12s ease, color 0.12s ease; }
.insp-src-btn[aria-pressed="true"] { background: color-mix(in oklab, var(--accent) 18%, transparent); color: var(--accent); }
.chat-user-row { display: flex; align-items: flex-start; justify-content: flex-end; gap: 0.4rem; width: 100%; }
.chat-user-copy { opacity: 0; transition: opacity 0.14s ease, color 0.14s ease, background-color 0.14s ease; margin-top: 0.35rem; flex-shrink: 0; }
.chat-user-row:hover .chat-user-copy, .chat-user-row:focus-within .chat-user-copy, .chat-user-copy.is-copied { opacity: 1; }
.cp-msg-user-wrap { display: flex; align-items: flex-start; justify-content: flex-end; gap: 0.3rem; align-self: flex-end; max-width: 96%; }
.cp-msg-user-wrap .cp-msg-user { align-self: auto; max-width: 100%; }
.cp-msg-actions { display: flex; align-items: center; gap: 0.2rem; margin-top: 0.2rem; }
.cp-icon-btn { width: 1.55rem; height: 1.55rem; border: 0; border-radius: 0.4rem; background: transparent; color: var(--text-subtle); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: opacity 0.12s ease, background-color 0.12s ease, color 0.12s ease; }
.cp-icon-btn:hover { background: var(--hover-tint); color: var(--text); }
.cp-icon-btn.is-copied { color: #38D399; }
.cp-user-copy { opacity: 0; margin-top: 0.28rem; }
.cp-msg-user-wrap:hover .cp-user-copy, .cp-msg-user-wrap:focus-within .cp-user-copy, .cp-user-copy.is-copied { opacity: 1; }
.cp-tier-pill { height: 1.7rem; padding: 0 0.48rem; border-radius: 999px; border: 1px solid color-mix(in oklab, var(--accent) 36%, var(--border-subtle)); background: color-mix(in oklab, var(--accent) 12%, transparent); color: var(--accent); font-family: ui-monospace, monospace; font-size: calc(0.67rem * var(--ui-scale, 1)); font-weight: 700; cursor: pointer; white-space: nowrap; transition: background-color 0.12s ease, border-color 0.12s ease; }
.cp-tier-pill:hover { background: color-mix(in oklab, var(--accent) 22%, transparent); }
.cp-tier-pill.is-ask { color: #FBBF24; border-color: rgba(251, 191, 36, 0.4); background: rgba(251, 191, 36, 0.1); }
.cp-tier-pill.is-full { color: #38D399; border-color: rgba(56, 211, 153, 0.4); background: rgba(56, 211, 153, 0.12); }
.cp-opt-col { display: flex; flex-direction: column; gap: 0.38rem; padding: 0.4rem 0.45rem; border-bottom: 1px solid var(--border-subtle); margin-bottom: 0.3rem; }
.cp-opt-col strong { display: block; font-size: calc(0.79rem * var(--ui-scale, 1)); color: var(--text); }
.cp-opt-col small { display: block; font-size: calc(0.7rem * var(--ui-scale, 1)); color: var(--text-subtle); line-height: 1.35; }
.cp-tier-select { width: 100%; height: 1.95rem; padding: 0 0.55rem; border-radius: 0.48rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 86%, transparent); color: var(--text); font-size: calc(0.76rem * var(--ui-scale, 1)); outline: none; cursor: pointer; }
.cp-tier-select:focus { border-color: var(--accent); }
.cp-mic-btn { width: 1.85rem; height: 1.85rem; border: 0; border-radius: 999px; background: transparent; color: var(--text-muted); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: background-color 0.14s ease, color 0.14s ease, box-shadow 0.14s ease; }
.cp-mic-btn:hover { background: var(--hover-tint); color: var(--text); }
.cp-mic-btn[aria-pressed="true"], #mic-btn[aria-pressed="true"] { color: var(--accent) !important; background: color-mix(in oklab, var(--accent) 18%, transparent) !important; box-shadow: 0 0 0 3px color-mix(in oklab, var(--accent) 26%, transparent); }
.cp-select-sm { padding-right: 1.55rem !important; text-overflow: ellipsis; overflow: hidden; white-space: nowrap; }
</style>"""
