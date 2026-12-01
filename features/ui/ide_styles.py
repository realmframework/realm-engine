"""IDE workbench styling: Code Editor gutter, File Tree filter, pinned tabs, Highlight-to-Copilot & #file chips."""

IDE_STYLES_CSS: str = r"""<style id="realm-ide-styles">
.cf-lang-badge { display: inline-flex; align-items: center; padding: 0.14rem 0.52rem; border-radius: 999px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; background: color-mix(in oklab, var(--accent) 14%, transparent); color: var(--accent); border: 1px solid color-mix(in oklab, var(--accent) 28%, transparent); flex-shrink: 0; }
.cf-code-wrap { flex: 1 1 auto; min-height: 0; height: 100%; display: flex; overflow: hidden; background: var(--background); }
.cf-code-gutter { flex: none; min-width: 3.3rem; padding: 0.9rem 0.78rem 0.9rem 0.6rem; margin: 0; border-inline-end: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 44%, var(--background)); color: color-mix(in oklab, var(--text-subtle) 78%, transparent); font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: calc(0.86rem * var(--ui-scale, 1)); line-height: 1.65; text-align: right; user-select: none; -webkit-user-select: none; overflow: hidden; white-space: pre; }
.cf-g-act { color: var(--accent); font-weight: 600; }
.cf-code-stage { position: relative; flex: 1 1 auto; min-width: 0; min-height: 0; height: 100%; overflow: hidden; background: var(--background); }
.cf-active-line { position: absolute; left: 0; right: 0; top: 0; pointer-events: none; background: color-mix(in oklab, var(--accent) 7%, transparent); border-inline-start: 2px solid color-mix(in oklab, var(--accent) 55%, transparent); z-index: 0; will-change: transform; }
.cf-code-hl, .cf-code-stage .cf-editor-overlay { position: absolute; inset: 0; width: 100%; height: 100%; margin: 0; padding: 0.9rem 1.25rem; border: 0; box-sizing: border-box; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: calc(0.86rem * var(--ui-scale, 1)); line-height: 1.65; letter-spacing: normal; tab-size: 2; white-space: pre; overflow: auto; }
.cf-code-hl { z-index: 1; pointer-events: none; background: transparent; color: #DCE6F7; overflow: hidden; }
.cf-code-stage .cf-editor-overlay { z-index: 2; background: transparent; color: transparent; -webkit-text-fill-color: transparent; caret-color: var(--accent); resize: none; outline: none; }
.cf-code-stage .cf-editor-overlay::selection { background: color-mix(in oklab, var(--accent) 28%, transparent); -webkit-text-fill-color: transparent; }
.tok-kw { color: #C792EA; font-weight: 500; }
.tok-str { color: #8CE99A; }
.tok-cm { color: #6B7C97; font-style: italic; }
.tok-num { color: #F7B267; }
.tok-fn { color: #7CC7FF; }
.tok-prop { color: #8BE9FD; }
.tok-type { color: #FFD166; }
.tok-const { color: #F4978E; }
.tok-tag { color: #FF7B93; }
.tok-attr { color: #F7B267; }
.tok-dec { color: #F9A8D4; }
[data-theme="light"] .cf-code-hl { color: #1E293B; }
[data-theme="light"] .tok-kw { color: #7C3AED; }
[data-theme="light"] .tok-str { color: #15803D; }
[data-theme="light"] .tok-cm { color: #64748B; }
[data-theme="light"] .tok-num { color: #C2410C; }
[data-theme="light"] .tok-fn { color: #0369A1; }
[data-theme="light"] .tok-prop { color: #0F766E; }
[data-theme="light"] .tok-type { color: #B45309; }
[data-theme="light"] .tok-const { color: #BE123C; }
[data-theme="light"] .tok-tag { color: #BE123C; }
[data-theme="light"] .tok-attr { color: #B45309; }
[data-theme="light"] .tok-dec { color: #A21CAF; }
.cf-sb-lang { color: var(--accent); font-weight: 600; }
.ft-filter-wrap { position: relative; display: flex; align-items: center; padding: 0.2rem 0.35rem 0.45rem; flex-shrink: 0; }
.ft-filter-ico { position: absolute; left: 0.85rem; width: 0.85rem; height: 0.85rem; color: var(--text-subtle); pointer-events: none; }
.ft-filter-input { width: 100%; height: 1.9rem; padding: 0 1.7rem 0 1.95rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-soft) 72%, transparent); color: var(--text); font-size: calc(0.79rem * var(--ui-scale, 1)); outline: none; transition: border-color 0.14s ease, background-color 0.14s ease; }
.ft-filter-input::placeholder { color: var(--text-subtle); }
.ft-filter-input:focus { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: var(--surface-raised); }
.ft-filter-clear { position: absolute; right: 0.6rem; width: 1.25rem; height: 1.25rem; border: 0; border-radius: 999px; background: transparent; color: var(--text-subtle); font-size: 0.72rem; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
.ft-filter-clear:hover { background: var(--hover-tint); color: var(--text); }
.ft-filter-clear[hidden] { display: none !important; }
.wb-zone-tab.is-pinned { padding-inline-end: 0.6rem; }
.wb-tab-pin { width: 0.8rem; height: 0.8rem; color: var(--accent); flex-shrink: 0; opacity: 0.9; }
.wb-zone-tab.is-pinned .wb-tab-x { display: none !important; }
.cf-sel-pill { position: fixed; z-index: 65; display: inline-flex; align-items: center; gap: 0.2rem; padding: 0.22rem; border-radius: 999px; background: color-mix(in oklab, var(--surface-raised) 92%, transparent); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid color-mix(in oklab, var(--accent) 36%, var(--border)); box-shadow: var(--dialog-shadow); }
.cf-sel-pill[hidden] { display: none !important; }
.cf-sel-btn { display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.28rem 0.65rem; border: 0; border-radius: 999px; background: transparent; color: var(--text); font-size: calc(0.77rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; white-space: nowrap; transition: background-color 0.12s ease, color 0.12s ease; }
.cf-sel-btn:hover { background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); }
.cf-sel-btn-primary { background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); }
.cf-sel-btn-primary:hover { background: var(--accent); color: var(--text-on-accent); }
.cp-compose-wrap { position: relative; }
.cp-chips { display: flex; flex-wrap: wrap; gap: 0.3rem; padding: 0 0.75rem 0.38rem; }
.cp-chips:empty { display: none; padding: 0; }
.cp-chip { display: inline-flex; align-items: center; gap: 0.3rem; max-width: 100%; padding: 0.16rem 0.42rem 0.16rem 0.55rem; border-radius: 999px; background: color-mix(in oklab, var(--accent) 13%, var(--surface-soft)); border: 1px solid color-mix(in oklab, var(--accent) 30%, var(--border-subtle)); color: var(--text); font-size: calc(0.73rem * var(--ui-scale, 1)); line-height: 1.3; }
.cp-chip-sel { background: color-mix(in oklab, var(--accent) 20%, var(--surface-soft)); border-color: color-mix(in oklab, var(--accent) 44%, transparent); color: var(--accent); }
.cp-chip-lbl { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 13.5rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.cp-chip-x { width: 1.05rem; height: 1.05rem; border: 0; border-radius: 999px; background: transparent; color: var(--text-muted); font-size: 0.68rem; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; }
.cp-chip-x:hover { background: var(--hover-tint); color: var(--text); }
.cp-file-menu { position: absolute; left: 0.75rem; right: 0.75rem; bottom: calc(100% + 0.35rem); z-index: 60; max-height: 13.5rem; overflow-y: auto; padding: 0.3rem; border-radius: 0.85rem; background: color-mix(in oklab, var(--surface-raised) 96%, transparent); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); border: 1px solid var(--border); box-shadow: var(--dialog-shadow); display: flex; flex-direction: column; gap: 0.12rem; }
.cp-file-menu[hidden] { display: none !important; }
.cp-file-opt { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding: 0.4rem 0.6rem; border: 0; border-radius: 0.55rem; background: transparent; color: var(--text-muted); font-size: calc(0.79rem * var(--ui-scale, 1)); text-align: left; cursor: pointer; }
.cp-file-opt:hover, .cp-file-opt.is-active { background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--text); }
.cp-file-opt-name { font-weight: 500; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cp-file-opt-sub { font-family: ui-monospace, monospace; font-size: calc(0.7rem * var(--ui-scale, 1)); color: var(--text-subtle); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 9rem; }
.ft-pop-sep { height: 1px; margin: 0.25rem 0.4rem; background: var(--border-subtle); }
@keyframes wb-spin { to { transform: rotate(360deg); } }
.wb-tab-spin { width: 0.85rem; height: 0.85rem; color: var(--accent); flex-shrink: 0; animation: wb-spin 0.85s linear infinite; }
.wb-tab-unread { width: 0.46rem; height: 0.46rem; border-radius: 999px; background: var(--accent); box-shadow: 0 0 0 2.5px color-mix(in oklab, var(--accent) 24%, transparent); flex-shrink: 0; }
.wb-tab-dirty-dot { width: 0.48rem; height: 0.48rem; border-radius: 999px; background: var(--accent); flex-shrink: 0; margin-inline: 0.28rem; }
.wb-zone-tab.is-dirty:not(.is-pinned):not(:hover) .wb-tab-x { display: none; }
.wb-zone-tab.is-dirty:not(.is-pinned):hover .wb-tab-dirty-dot { display: none; }
.ft-dirty-dot { width: 0.44rem; height: 0.44rem; border-radius: 999px; background: var(--accent); flex-shrink: 0; }
.cf-statusbar { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.65rem; padding: 0.24rem 0.9rem; border-top: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 72%, transparent); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.71rem * var(--ui-scale, 1)); color: var(--text-subtle); white-space: nowrap; overflow: hidden; }
.cf-statusbar-grp { display: inline-flex; align-items: center; gap: 0.7rem; min-width: 0; white-space: nowrap; }
.wb-zone-tab { -webkit-user-select: none; user-select: none; }
.wb-zone-tab.is-dragging { opacity: 0.45; background: color-mix(in oklab, var(--accent) 12%, transparent); border-radius: 0.4rem; }
html.is-tab-dragging, html.is-tab-dragging * { cursor: grabbing !important; }
.wb-tab-strip[data-drop]::after { content: ""; position: absolute; left: var(--drop-x, 0px); top: 6px; bottom: 6px; width: 2.5px; margin-left: -1.25px; border-radius: 999px; background: var(--accent); box-shadow: 0 0 8px color-mix(in oklab, var(--accent) 70%, transparent); pointer-events: none; z-index: 30; }
.git-branch-bar { display: flex; align-items: center; gap: 0.4rem; padding: 0.35rem 0.5rem; margin-bottom: 0.45rem; border-radius: 0.55rem; background: color-mix(in oklab, var(--surface-soft) 72%, transparent); border: 1px solid var(--border-subtle); font-family: ui-monospace, monospace; font-size: calc(0.74rem * var(--ui-scale, 1)); }
.git-branch-ico { display: inline-flex; color: var(--accent); flex-shrink: 0; }
.git-branch-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--text); font-weight: 600; }
.git-sync-badge { flex-shrink: 0; padding: 0.06rem 0.38rem; border-radius: 999px; background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); font-size: calc(0.68rem * var(--ui-scale, 1)); }
.git-commit-box { display: flex; flex-direction: column; gap: 0.4rem; padding-bottom: 0.5rem; border-bottom: 1px solid var(--border-subtle); margin-bottom: 0.45rem; flex-shrink: 0; }
.git-msg-inp { width: 100%; resize: none; padding: 0.45rem 0.55rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 82%, transparent); color: var(--text); font-size: calc(0.79rem * var(--ui-scale, 1)); line-height: 1.4; outline: none; }
.git-msg-inp:focus { border-color: var(--accent); }
.git-commit-acts { display: flex; align-items: center; gap: 0.35rem; }
.git-primary-btn { flex: 1 1 auto; height: 1.85rem; padding: 0 0.65rem; border: 0; border-radius: 0.5rem; background: var(--accent); color: var(--text-on-accent); font-size: calc(0.77rem * var(--ui-scale, 1)); font-weight: 600; cursor: pointer; transition: filter 0.14s ease; }
.git-primary-btn:hover { filter: brightness(1.08); }
.git-sync-act { height: 1.85rem; white-space: nowrap; }
.git-status-msg { margin: 0; min-height: 0.9rem; font-size: calc(0.7rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.git-status-msg.is-err { color: var(--status-danger); }
.git-tree-scroll { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; display: flex; flex-direction: column; gap: 0.55rem; padding-bottom: 1.5rem; }
.git-sec-wrap { display: flex; flex-direction: column; gap: 0.12rem; }
.git-sec-wrap[hidden] { display: none !important; }
.git-sec-bar { display: flex; align-items: center; gap: 0.35rem; padding: 0.15rem 0.3rem; }
.git-sec-lbl { flex: 1; font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); }
.git-cnt { font-family: ui-monospace, monospace; font-size: calc(0.66rem * var(--ui-scale, 1)); padding: 0.02rem 0.36rem; border-radius: 999px; background: color-mix(in oklab, var(--text) 8%, transparent); color: var(--text-muted); }
.git-sec-act { width: 1.35rem; height: 1.35rem; border: 0; border-radius: 0.35rem; background: transparent; color: var(--text-muted); font-size: 0.9rem; line-height: 1; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
.git-sec-act:hover { background: var(--hover-tint); color: var(--accent); }
.git-list { display: flex; flex-direction: column; gap: 1px; }
.git-row { display: flex; align-items: center; gap: 0.25rem; padding: 0.22rem 0.35rem; border-radius: 0.45rem; transition: background-color 0.1s ease; }
.git-row:hover { background: var(--hover-tint); }
.git-row-main { flex: 1; min-width: 0; display: flex; align-items: baseline; gap: 0.35rem; border: 0; background: transparent; color: var(--text); text-align: left; cursor: pointer; padding: 0.1rem 0; font-size: calc(0.79rem * var(--ui-scale, 1)); }
.git-row-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.git-row-dir { font-size: calc(0.69rem * var(--ui-scale, 1)); color: var(--text-subtle); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.git-row-acts { display: inline-flex; align-items: center; gap: 0.1rem; opacity: 0; transition: opacity 0.1s ease; flex-shrink: 0; }
.git-row:hover .git-row-acts, .git-row:focus-within .git-row-acts { opacity: 1; }
.git-row-act { width: 1.3rem; height: 1.3rem; border: 0; border-radius: 0.32rem; background: transparent; color: var(--text-muted); font-size: 0.78rem; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
.git-row-act:hover { background: color-mix(in oklab, var(--accent) 18%, transparent); color: var(--text); }
.git-row-act.is-danger:hover { background: color-mix(in oklab, var(--status-danger) 18%, transparent); color: var(--status-danger); }
.git-badge { width: 1.1rem; text-align: center; flex-shrink: 0; font-family: ui-monospace, monospace; font-size: calc(0.69rem * var(--ui-scale, 1)); font-weight: 700; }
.git-badge.is-m { color: #F7B267; }
.git-badge.is-u, .git-badge.is-a { color: #38D399; }
.git-badge.is-d { color: #FCA5A5; }
.git-badge.is-r { color: #7CC7FF; }
.git-empty { padding: 0.25rem 0.35rem; font-size: calc(0.74rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.git-sec-details { border-top: 1px solid var(--border-subtle); padding-top: 0.4rem; }
.git-sec-sum { display: flex; align-items: center; gap: 0.35rem; padding: 0.18rem 0.3rem; cursor: pointer; font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); list-style: none; }
.git-sec-sum > span:first-child { flex: 1; }
.git-sec-sum::-webkit-details-marker { display: none; }
.git-sec-sum::before { content: "▸"; margin-inline-end: 0.35rem; transition: transform 0.12s ease; }
.git-sec-details[open] > .git-sec-sum::before { transform: rotate(90deg); }
.git-graph-list { display: flex; flex-direction: column; margin-top: 0.2rem; }
.git-commit-row { display: flex; align-items: stretch; gap: 0.45rem; padding: 0.25rem 0.35rem; border: 0; border-radius: 0.45rem; background: transparent; color: var(--text); text-align: left; cursor: pointer; }
.git-commit-row:hover { background: var(--hover-tint); }
.git-rail-col { position: relative; width: 0.85rem; flex-shrink: 0; display: flex; flex-direction: column; align-items: center; padding-top: 0.32rem; }
.git-dot { width: 0.48rem; height: 0.48rem; border-radius: 999px; background: var(--accent); flex-shrink: 0; }
.git-dot.is-head { box-shadow: 0 0 0 3px color-mix(in oklab, var(--accent) 26%, transparent); }
.git-stem { width: 1.5px; flex: 1; min-height: 0.9rem; margin-top: 2px; background: color-mix(in oklab, var(--accent) 34%, var(--border)); }
.git-commit-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 0.1rem; }
.git-commit-subj { font-size: calc(0.76rem * var(--ui-scale, 1)); color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.git-commit-meta { display: flex; align-items: center; gap: 0.35rem; font-family: ui-monospace, monospace; font-size: calc(0.66rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.git-commit-hash { color: var(--accent); }
.git-ref-tag { padding: 0.02rem 0.32rem; border-radius: 999px; background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); max-width: 5.5rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.git-diff-pre { margin: 0.75rem 0 0; padding: 0.85rem 1rem; max-height: 68vh; overflow: auto; border-radius: 0.75rem; background: var(--background); border: 1px solid var(--border-subtle); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.78rem * var(--ui-scale, 1)); line-height: 1.55; white-space: pre; }
.gd-add { color: #8CE99A; background: rgba(56, 211, 153, 0.1); display: inline-block; width: 100%; }
.gd-del { color: #FCA5A5; background: rgba(239, 68, 68, 0.12); display: inline-block; width: 100%; }
.gd-hunk { color: #7CC7FF; }
.gd-hdr { color: #FFD166; font-weight: 600; }
.gd-meta { color: var(--text-subtle); }
@media (forced-colors: active) { .wb-tab-strip[data-drop]::after { background: Highlight; box-shadow: none; } }
@media (prefers-reduced-motion: reduce) { .wb-tab-spin { animation: none; opacity: 0.85; } .wb-zone-tab.is-dragging { box-shadow: none; } }
</style>"""
