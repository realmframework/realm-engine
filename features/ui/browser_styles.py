"""Styles for Antigravity/VS Code-style Edge-to-Edge Split-Pane Built-In Browser."""

BROWSER_STYLES_CSS: str = r"""<style id="realm-browser-styles">
.bp-split-shell { flex: 1 1 auto; min-width: 0; min-height: 0; height: 100%; display: flex; flex-direction: column; overflow: hidden; background: var(--background); border-inline-start: 1px solid var(--border-subtle); }
#center-editor-row.is-split-solo .bp-split-shell { border-inline-start: 0; }
.bp-split-shell[hidden] { display: none !important; }
.bp-tab-row { gap: 0.3rem; overflow: hidden; }
.bp-tab-chip { display: inline-flex; align-items: center; gap: 0.42rem; min-width: 0; max-width: 19rem; height: 2rem; padding: 0 0.65rem; border-radius: 0.55rem; background: color-mix(in oklab, var(--surface-raised) 88%, transparent); border: 1px solid var(--border-subtle); color: var(--text); font-size: calc(0.8rem * var(--ui-scale, 1)); font-weight: 500; }
.bp-tab-ico { display: inline-flex; align-items: center; color: var(--accent); flex-shrink: 0; }
.bp-tab-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bp-engine-tag { flex-shrink: 0; padding: 0.08rem 0.42rem; border-radius: 999px; font-size: calc(0.66rem * var(--ui-scale, 1)); font-family: ui-monospace, monospace; color: var(--text-subtle); background: color-mix(in oklab, var(--text) 6%, transparent); border: 1px solid var(--border-subtle); }
.bp-engine-tag.is-live { color: var(--accent); border-color: color-mix(in oklab, var(--accent) 40%, var(--border-subtle)); background: color-mix(in oklab, var(--accent) 12%, transparent); }
.bp-addr-bar { flex: none; display: flex; align-items: center; gap: 0.4rem; padding: 0.38rem 0.65rem; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 74%, var(--background)); }
.bp-nav-btns { display: inline-flex; align-items: center; gap: 0.12rem; flex-shrink: 0; }
.bp-nav-btn { width: 1.8rem !important; height: 1.8rem !important; border-radius: 0.48rem !important; }
.bp-stop-btn { color: var(--status-danger) !important; }
.bp-omnibox { flex: 1 1 auto; min-width: 0; height: 2rem; display: flex; align-items: center; gap: 0.42rem; padding: 0 0.35rem 0 0.65rem; border-radius: 999px; background: color-mix(in oklab, var(--background) 82%, transparent); border: 1px solid var(--border-subtle); transition: border-color 0.15s ease, box-shadow 0.15s ease; }
.bp-omnibox:focus-within { border-color: color-mix(in oklab, var(--accent) 62%, var(--border)); box-shadow: 0 0 0 2px color-mix(in oklab, var(--accent) 16%, transparent); }
.bp-omni-ico { display: inline-flex; align-items: center; color: var(--text-subtle); flex-shrink: 0; }
.bp-omni-inp { flex: 1 1 auto; min-width: 0; border: 0; outline: none; background: transparent; color: var(--text); font-size: calc(0.81rem * var(--ui-scale, 1)); }
.bp-omni-inp::placeholder { color: var(--text-subtle); }
.bp-omni-act { width: 1.65rem; height: 1.65rem; border: 0; border-radius: 999px; background: transparent; color: var(--text-subtle); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; transition: color 0.14s ease, background-color 0.14s ease; }
.bp-omni-act:hover, .bp-omni-act.is-saved { color: var(--accent); background: color-mix(in oklab, var(--accent) 14%, transparent); }
.bp-banner { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.65rem; padding: 0.5rem 0.75rem; border-bottom: 1px solid color-mix(in oklab, var(--accent) 34%, var(--border-subtle)); background: color-mix(in oklab, var(--accent) 10%, var(--surface-raised)); font-size: calc(0.76rem * var(--ui-scale, 1)); }
.bp-banner-txt { color: var(--text); line-height: 1.45; }
.bp-approval-copy { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; }
.bp-approval-copy strong { color: var(--text); font-weight: 600; }
.bp-approval-copy span { color: var(--text-muted); }
.bp-approval-acts { display: flex; align-items: center; gap: 0.4rem; flex-shrink: 0; }
.bp-primary-btn { padding: 0.34rem 0.72rem; border: 0; border-radius: 0.5rem; background: var(--accent); color: var(--text-on-accent); font-size: calc(0.76rem * var(--ui-scale, 1)); font-weight: 600; cursor: pointer; white-space: nowrap; }
.bp-primary-btn:hover { filter: brightness(1.08); }
.bp-pilot-drawer { flex: none; display: flex; flex-direction: column; gap: 0.5rem; padding: 0.55rem 0.7rem; border-bottom: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--accent) 7%, var(--surface-raised)); }
.bp-pilot-row { display: flex; align-items: center; gap: 0.45rem; }
.bp-pilot-ico { display: inline-flex; align-items: center; color: var(--accent); flex-shrink: 0; }
.bp-pilot-inp { flex: 1 1 auto; min-width: 0; height: 2rem; padding: 0 0.65rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 82%, transparent); color: var(--text); font-size: calc(0.79rem * var(--ui-scale, 1)); outline: none; }
.bp-pilot-inp:focus { border-color: color-mix(in oklab, var(--accent) 60%, var(--border)); }
.bp-pilot-trace { display: flex; flex-direction: column; gap: 0.35rem; padding: 0.55rem 0.65rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 70%, transparent); max-height: 10.5rem; overflow-y: auto; }
.bp-trace-head { display: flex; align-items: center; justify-content: space-between; font-size: calc(0.74rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.bp-trace-steps { display: flex; flex-direction: column; gap: 0.2rem; }
.bp-trace-sum { margin: 0; padding-top: 0.35rem; border-top: 1px solid var(--border-subtle); font-size: calc(0.76rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.45; }
.bp-stage { position: relative; flex: 1 1 auto; min-width: 0; min-height: 0; width: 100%; display: flex; flex-direction: column; overflow: hidden; background-color: var(--background); background-image: radial-gradient(ellipse 70% 44% at 52% -8%, color-mix(in oklab, var(--accent-glow, var(--accent)) 14%, transparent), transparent 68%), radial-gradient(color-mix(in oklab, var(--text) 7%, transparent) 1px, transparent 1px); background-size: 100% 100%, 24px 24px; }
.bp-launchpad { flex: 1 1 auto; min-height: 0; width: 100%; overflow-y: auto; overscroll-behavior: contain; display: flex; justify-content: center; align-items: flex-start; padding: clamp(2rem, 7vh, 4.5rem) 1.5rem 2.5rem; }
.bp-launch-inner { width: 100%; max-width: 28rem; display: flex; flex-direction: column; gap: 1.35rem; }
.bp-home-omni { display: flex; align-items: center; gap: 0.55rem; height: 2.65rem; padding: 0 0.9rem; border-radius: 0.72rem; background: color-mix(in oklab, var(--surface-raised) 88%, transparent); border: 1px solid color-mix(in oklab, var(--accent) 42%, var(--border-subtle)); box-shadow: 0 10px 28px color-mix(in oklab, var(--background) 42%, transparent); transition: border-color 0.16s ease, box-shadow 0.16s ease; }
.bp-home-omni:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px color-mix(in oklab, var(--accent) 18%, transparent), 0 12px 32px color-mix(in oklab, var(--background) 48%, transparent); }
.bp-home-omni input { flex: 1 1 auto; min-width: 0; border: 0; outline: none; background: transparent; color: var(--text); font-size: calc(0.88rem * var(--ui-scale, 1)); }
.bp-home-omni input::placeholder { color: var(--text-subtle); }
.bp-launch-group { display: flex; flex-direction: column; gap: 0.2rem; }
.bp-launch-label { padding: 0 0.55rem 0.25rem; font-size: calc(0.71rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); }
.bp-launch-list { display: flex; flex-direction: column; gap: 0.12rem; }
.bp-launch-row { width: 100%; display: flex; align-items: center; gap: 0.55rem; padding: 0.45rem 0.6rem; border: 0; border-radius: 0.55rem; background: transparent; color: var(--text-muted); font-size: calc(0.83rem * var(--ui-scale, 1)); text-align: left; cursor: pointer; transition: background-color 0.12s ease, color 0.12s ease; }
.bp-launch-row:hover { background: var(--hover-tint); color: var(--text); }
.bp-launch-row svg { color: var(--text-subtle); flex-shrink: 0; }
.bp-launch-row:hover svg { color: var(--accent); }
.bp-launch-row span { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.bp-launch-row small { flex-shrink: 0; font-size: calc(0.72rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.bp-launch-note { margin: 0.35rem 0 0; padding: 0 0.55rem; font-size: calc(0.73rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.bp-vp-wrap { flex: 1 1 auto; min-height: 0; width: 100%; height: 100%; overflow: hidden; display: block; outline: none; background: var(--background); contain: layout style paint; overscroll-behavior: contain; }
.bp-vp-wrap:focus-visible { box-shadow: inset 0 0 0 2px color-mix(in oklab, var(--accent) 55%, transparent); }
#bp-viewport-img { width: 100%; height: 100%; object-fit: contain; object-position: top center; display: block; cursor: default; -webkit-user-select: none; user-select: none; }
.bp-page-dock { flex: none; display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; min-height: 2.25rem; padding: 0.28rem 0.65rem; border-top: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 82%, var(--background)); }
.bp-dock-ctrl { display: flex; align-items: center; gap: 0.28rem; flex-shrink: 0; }
.bp-type-form { display: flex; align-items: center; gap: 0.28rem; }
.bp-type-inp { width: 10.5rem; height: 1.65rem; padding: 0 0.5rem; border-radius: 0.45rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 82%, transparent); color: var(--text); font-size: calc(0.74rem * var(--ui-scale, 1)); outline: none; }
.bp-type-inp:focus { border-color: var(--accent); }
.bp-status-txt { flex: 1 1 auto; min-width: 0; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: calc(0.72rem * var(--ui-scale, 1)); color: var(--text-subtle); }
.bp-bm-pop { width: 18.5rem; max-height: 24rem; overflow-y: auto; padding: 0.5rem; }
.bp-pop-sec { display: flex; flex-direction: column; gap: 0.25rem; }
.bp-pop-sep { margin-top: 0.55rem; padding-top: 0.55rem; border-top: 1px solid var(--border-subtle); }
.bp-pop-head { padding: 0 0.35rem; font-size: calc(0.69rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); }
.bp-pop-list { display: flex; flex-direction: column; gap: 0.12rem; }
.bp-side-item { display: flex; align-items: center; justify-content: space-between; gap: 0.3rem; font-size: calc(0.77rem * var(--ui-scale, 1)); }
.bp-side-link { flex: 1; min-width: 0; text-align: left; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; cursor: pointer; background: transparent; border: 0; padding: 0.28rem 0.4rem; border-radius: 0.42rem; }
.bp-side-link:hover { color: var(--accent); background: color-mix(in oklab, var(--accent) 10%, transparent); }
#bp-lock-banner[hidden], #bp-approval-box[hidden], #bp-pilot-drawer[hidden], #bp-empty-state[hidden], #bp-viewport-wrap[hidden], #bp-viewport-img[hidden], #bp-live-controls[hidden], #bp-stop-btn[hidden], #bp-restore-chat-btn[hidden], #bp-pilot-stop-btn[hidden], #bp-pilot-card[hidden], #bp-pilot-summary[hidden], #bp-home-bms-wrap[hidden], #bp-home-hist-wrap[hidden] { display: none !important; }
@media (forced-colors: active) {
  .bp-stage { background: Canvas; background-image: none; }
  .bp-omnibox, .bp-home-omni, .bp-tab-chip { border-color: ButtonBorder; }
}
</style>"""
