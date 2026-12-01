"""Styles for Living Memory (USER.md / MEMORY.md), Curation Queue & Proactive Briefings."""

MEMORY_STYLES_CSS: str = r"""<style id="realm-memory-styles">
#memory-modal[open] { display: flex; flex-direction: column; width: min(54rem, calc(100vw - 2rem)); max-height: min(47rem, 86dvh); padding: 0; overflow: hidden; }
.mem-head { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 1rem 1.35rem; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); }
.mem-tabs { flex: none; display: flex; align-items: center; gap: 0.35rem; padding: 0.55rem 1.35rem; border-bottom: 1px solid var(--border-subtle); overflow-x: auto; scrollbar-width: none; background: color-mix(in oklab, var(--background) 60%, transparent); }
.mem-tabs::-webkit-scrollbar { display: none; }
.mem-tab { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.38rem 0.78rem; border-radius: 0.65rem; border: 1px solid transparent; background: transparent; color: var(--text-muted); font-size: calc(0.8rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; white-space: nowrap; transition: background-color 0.12s ease, color 0.12s ease; }
.mem-tab:hover { background: var(--hover-tint); color: var(--text); }
.mem-tab[aria-selected="true"] { background: color-mix(in oklab, var(--accent) 16%, transparent); border-color: color-mix(in oklab, var(--accent) 38%, transparent); color: var(--accent); font-weight: 600; }
.mem-tab-cnt { font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); padding: 0.04rem 0.36rem; border-radius: 999px; background: color-mix(in oklab, var(--accent) 18%, transparent); color: var(--accent); }
.mem-tab-cnt[hidden] { display: none !important; }
.mem-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 1.1rem 1.35rem 1.4rem; display: flex; flex-direction: column; gap: 1rem; }
.mem-panel[hidden] { display: none !important; }
.mem-panel { display: flex; flex-direction: column; gap: 0.9rem; }
.mem-card { display: flex; flex-direction: column; gap: 0.45rem; padding: 0.95rem 1.1rem; border-radius: 0.95rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); background-image: var(--accent-sheen); backdrop-filter: blur(16px) saturate(125%); -webkit-backdrop-filter: blur(16px) saturate(125%); box-shadow: var(--card-shadow); }
.mem-card.is-unread { border-color: color-mix(in oklab, var(--accent) 44%, transparent); background: color-mix(in oklab, var(--surface-glass) 88%, var(--accent) 12%); }
.mem-card.is-urgent { border-color: color-mix(in oklab, var(--status-danger) 50%, transparent); }
.mem-card-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; }
.mem-card-title { font-size: calc(0.9rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.mem-card-copy { font-size: calc(0.81rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.48; margin: 0; }
.mem-card-foot { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; padding-top: 0.35rem; }
.mem-hb-box { display: flex; flex-direction: column; gap: 0.6rem; padding: 0.95rem 1.1rem; border-radius: 0.95rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); box-shadow: var(--card-shadow); }
.mem-hb-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr)); gap: 0.68rem 1.45rem; }
.mem-switch-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; font-size: calc(0.8rem * var(--ui-scale, 1)); color: var(--text-muted); cursor: pointer; }
.mem-doc-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(21rem, 1fr)); gap: 0.85rem; }
.mem-ta { width: 100%; min-height: 13rem; resize: vertical; border-radius: 0.72rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 82%, transparent); color: var(--text); padding: 0.72rem 0.85rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.8rem * var(--ui-scale, 1)); line-height: 1.55; outline: none; }
.mem-ta:focus { border-color: var(--accent); }
.mem-daily-pre { margin: 0; padding: 0.85rem 1rem; border-radius: 0.78rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 86%, transparent); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.8rem * var(--ui-scale, 1)); line-height: 1.58; color: var(--text); white-space: pre-wrap; max-height: 20rem; overflow-y: auto; }
.mem-foot { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.78rem 1.35rem; border-top: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); flex-wrap: wrap; }
#channels-modal[open] { display: flex; flex-direction: column; width: min(56rem, calc(100vw - 2rem)); max-height: min(49rem, 88dvh); padding: 0; overflow: hidden; }
#channels-modal .mem-tab { position: relative; }
#channels-modal .mem-tab[aria-selected="true"]::after { content: ""; position: absolute; inset: auto 0.55rem 0; border-block-end: 2px solid currentColor; }
#ch-tg-lock[hidden], #ch-tg-approval[hidden], #ch-wh-new-tok[hidden], #ch-pend-pill[hidden] { display: none !important; }
#ch-tg-poll-btn:disabled { opacity: 0.45; cursor: not-allowed; }
.ch-badge { display: inline-flex; align-items: center; gap: 0.25rem; padding: 0.12rem 0.5rem; border-radius: 999px; font-size: calc(0.71rem * var(--ui-scale, 1)); font-weight: 600; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 85%, transparent); color: var(--text-muted); }
.ch-badge-ok { border-color: color-mix(in oklab, #38D399 45%, transparent); color: light-dark(#047857, #38D399); background: color-mix(in oklab, #38D399 12%, transparent); }
.ch-badge-pend { border-color: color-mix(in oklab, #F59E0B 48%, transparent); color: light-dark(#B45309, #FBBF24); background: color-mix(in oklab, #F59E0B 12%, transparent); }
.pc-chip-row { display: flex; flex-wrap: wrap; gap: 0.35rem; padding-top: 0.25rem; }
.pc-chip { display: inline-flex; align-items: center; padding: 0.18rem 0.58rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: transparent; color: var(--text-muted); font-size: calc(0.72rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; transition: all 0.12s ease; }
.pc-chip:hover { border-color: var(--accent); color: var(--text); }
.pc-chip.is-on { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); font-weight: 600; }
.pc-access-box { display: flex; flex-direction: column; gap: 0.55rem; padding: 0.55rem 0.72rem; border-radius: 0.72rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 62%, transparent); }
.pc-access-bar { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
.pc-access-lbl { font-size: calc(0.74rem * var(--ui-scale, 1)); font-weight: 500; color: var(--text-muted); flex-shrink: 0; }
.pc-access-tags { display: flex; align-items: center; gap: 0.3rem; flex-wrap: wrap; flex: 1 1 auto; min-width: 0; }
.pc-sum-tag { padding: 0.12rem 0.5rem; border-radius: 999px; font-size: calc(0.71rem * var(--ui-scale, 1)); font-weight: 500; background: color-mix(in oklab, var(--accent) 14%, transparent); color: var(--accent); border: 1px solid color-mix(in oklab, var(--accent) 34%, transparent); }
.pc-sum-ag { background: color-mix(in oklab, var(--surface-raised) 80%, transparent); color: var(--text); border-color: var(--border-control); }
.pc-sum-more, .pc-access-empty { font-size: calc(0.73rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.pc-picker-panel { display: flex; flex-direction: column; gap: 0.65rem; padding-top: 0.55rem; border-top: 1px solid var(--border-subtle); }
.pc-picker-sec { display: flex; flex-direction: column; gap: 0.38rem; }
.pc-picker-head { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; }
.pc-picker-lbl { font-size: calc(0.71rem * var(--ui-scale, 1)); font-family: ui-monospace, monospace; text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-subtle); }
.pc-picker-search { width: min(15rem, 100%); min-block-size: 1.9rem !important; padding: 0.25rem 0.65rem !important; border-radius: 999px !important; border: 1px solid var(--border-control) !important; background: var(--surface-raised) !important; color: var(--text) !important; font-size: calc(0.76rem * var(--ui-scale, 1)) !important; outline: none; }
.pc-picker-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(10.5rem, 1fr)); gap: 0.28rem 0.5rem; max-height: 11rem; overflow-y: auto; overscroll-behavior: contain; padding: 0.35rem; border-radius: 0.55rem; background: color-mix(in oklab, var(--background) 70%, transparent); border: 1px solid var(--border-subtle); }
.pc-picker-row { display: flex; align-items: center; gap: 0.45rem; padding: 0.3rem 0.45rem; border-radius: 0.42rem; cursor: pointer; font-size: calc(0.78rem * var(--ui-scale, 1)); color: var(--text); }
.pc-picker-row:hover { background: var(--hover-tint); }
.pc-picker-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pc-picker-more { font-size: calc(0.71rem * var(--ui-scale, 1)); color: var(--text-subtle); font-family: ui-monospace, monospace; }
.pc-ta { min-height: 4.5rem !important; font-family: inherit !important; }
.pc-prev-pre { max-height: 11rem !important; font-size: calc(0.75rem * var(--ui-scale, 1)) !important; }
.pc-withheld { color: light-dark(#B45309, #FBBF24); font-size: calc(0.73rem * var(--ui-scale, 1)); font-weight: 500; margin-top: 0.35rem; }
.rt-tpl-pill { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.34rem 0.72rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 85%, transparent); color: var(--text); font-size: calc(0.76rem * var(--ui-scale, 1)); cursor: pointer; transition: border-color 0.12s ease; }
.rt-tpl-pill:hover { border-color: var(--accent); }
.rt-tpl-pill:disabled { opacity: 0.45; cursor: not-allowed; }
.rt-grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr)); gap: 0.65rem; }
#rt-form-box[hidden], #rt-plan-box[hidden], #rt-policy-banner[hidden] { display: none !important; }
#social-modal[open] { display: flex; flex-direction: column; width: min(58rem, calc(100vw - 2rem)); max-height: min(50rem, 88dvh); padding: 0; overflow: hidden; }
#social-modal .mem-tab { position: relative; }
#social-modal .mem-tab[aria-selected="true"]::after { content: ""; position: absolute; inset: auto 0.55rem 0; border-block-end: 2px solid currentColor; }
#soc-reel-approval[hidden], #soc-drafts-cnt[hidden] { display: none !important; }
.soc-score-hi { border-color: color-mix(in oklab, #38D399 45%, transparent); color: light-dark(#047857, #38D399); background: color-mix(in oklab, #38D399 12%, transparent); }
.soc-score-mid { border-color: color-mix(in oklab, #F59E0B 48%, transparent); color: light-dark(#B45309, #FBBF24); background: color-mix(in oklab, #F59E0B 12%, transparent); }
.soc-score-lo { border-color: color-mix(in oklab, #EF4444 48%, transparent); color: light-dark(#B91C1C, #FCA5A5); background: color-mix(in oklab, #EF4444 12%, transparent); }
.soc-slide-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(12rem, 1fr)); gap: 0.6rem; }
.soc-slide-card { padding: 0.65rem 0.78rem; border-radius: 0.75rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 86%, transparent); display: flex; flex-direction: column; gap: 0.25rem; }
#finance-modal[open] { display: flex; flex-direction: column; width: min(56rem, calc(100vw - 2rem)); max-height: min(49rem, 88dvh); padding: 0; overflow: hidden; }
#finance-modal .mem-tab { position: relative; }
#finance-modal .mem-tab[aria-selected="true"]::after { content: ""; position: absolute; inset: auto 0.55rem 0; border-block-end: 2px solid currentColor; }
.fin-kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(10.5rem, 1fr)); gap: 0.65rem; }
.fin-kpi { padding: 0.72rem 0.9rem; border-radius: 0.82rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent); display: flex; flex-direction: column; gap: 0.18rem; }
#cmp-pair-panel[hidden], #stt-install-row[hidden], #hr-verify-wrap[hidden], #hr-worktree-wrap[hidden], #hr-sandbox-wrap[hidden], #hr-specs-wrap[hidden], #hr-rewind-last-btn[hidden] { display: none !important; }
.cp-head-actions { display: inline-flex; align-items: center; gap: 0.3rem; flex-shrink: 0; }
#cp-options-btn { position: relative; }
#cp-options-btn.is-tools-on { color: var(--accent); background: color-mix(in oklab, var(--accent) 13%, transparent); }
#cp-options-btn.is-tools-on::after { content: ""; position: absolute; top: 4px; right: 4px; width: 6px; height: 6px; border-radius: 999px; background: var(--accent); }
.cp-opts-popover { min-width: 15.5rem; width: 16.5rem; max-width: min(17.5rem, calc(100vw - 2rem)); padding: 0.55rem; }
.cp-opt-row { display: flex; align-items: center; justify-content: space-between; gap: 0.65rem; padding: 0.5rem 0.5rem; border-radius: 0.6rem; cursor: pointer; transition: background-color 0.12s ease; }
.cp-opt-row:hover { background: var(--hover-tint); }
.cp-opt-row strong { display: block; font-size: calc(0.81rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.cp-opt-row small { display: block; font-size: calc(0.71rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.35; margin-top: 0.1rem; }
.hr-card { border-radius: 0.8rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 85%, transparent); padding: 0.62rem 0.78rem; display: flex; flex-direction: column; gap: 0.42rem; font-size: calc(0.76rem * var(--ui-scale, 1)); }
.hr-approval-card { border-color: color-mix(in oklab, #F59E0B 55%, transparent); background: color-mix(in oklab, #F59E0B 10%, var(--background)); }
.hr-tool-row { border-radius: 0.62rem; border: 1px solid var(--border-subtle); padding: 0.36rem 0.56rem; background: color-mix(in oklab, var(--surface-raised) 70%, transparent); }
.hr-tool-row summary { cursor: pointer; display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; list-style: none; font-family: ui-monospace, monospace; font-size: calc(0.72rem * var(--ui-scale, 1)); }
.hr-tool-pre { margin: 0.35rem 0 0; padding: 0.45rem; border-radius: 0.5rem; background: var(--background); color: var(--text-muted); font-family: ui-monospace, monospace; font-size: calc(0.69rem * var(--ui-scale, 1)); white-space: pre-wrap; max-height: 11rem; overflow-y: auto; }
.hr-plan-item { display: flex; align-items: center; gap: 0.42rem; font-size: calc(0.75rem * var(--ui-scale, 1)); color: var(--text-muted); }
.hr-plan-item.is-done { color: light-dark(#047857, #38D399); }
.hr-plan-item.is-in_progress { color: var(--accent); font-weight: 600; }
</style>"""
