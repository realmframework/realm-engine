"""CSS for Main-Chat Live Voice Stage, Non-Blocking Copilot Orb Dock & 4-Step Verbosity Switch."""

LIVE_VOICE_STYLES_CSS: str = r"""<style id="realm-live-voice-stage-styles">
/* Main Chat Full-Canvas Live Voice Stage */
html.is-main-live-voice #main-content { overflow: hidden !important; }
#live-voice-stage[hidden], #cp-live-voice-bar[hidden] { display: none !important; }
.lv-stage {
  position: absolute; inset: 0; z-index: 45; display: flex; flex-direction: column; justify-content: space-between;
  padding: clamp(1rem, 2.4vw, 1.75rem) clamp(1.1rem, 3vw, 2.25rem) clamp(1.25rem, 3vh, 2.25rem);
  background: radial-gradient(120% 90% at 50% 42%, color-mix(in oklab, var(--accent) 14%, var(--background)) 0%, color-mix(in oklab, var(--background) 96%, #02040b) 68%);
  backdrop-filter: blur(18px) saturate(130%); -webkit-backdrop-filter: blur(18px) saturate(130%);
  overflow: hidden; isolation: isolate;
}
.lv-stage-bg { position: absolute; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
.lv-nebula { position: absolute; border-radius: 999px; filter: blur(72px); opacity: 0.42; will-change: transform, opacity; }
.lv-nebula.is-a { width: 28rem; height: 28rem; left: 50%; top: 44%; translate: -64% -56%; background: radial-gradient(circle, color-mix(in oklab, var(--accent) 72%, #7dd3fc), transparent 70%); }
.lv-nebula.is-b { width: 24rem; height: 24rem; left: 50%; top: 48%; translate: -32% -42%; background: radial-gradient(circle, color-mix(in oklab, var(--accent-glow, #6366f1) 70%, #38bdf8), transparent 72%); }
.lv-stage-top { position: relative; z-index: 2; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; }
.lv-stage-id { display: inline-flex; align-items: center; gap: 0.55rem; min-width: 0; }
.lv-stage-dot { width: 0.6rem; height: 0.6rem; border-radius: 999px; background: var(--accent); box-shadow: 0 0 12px var(--accent); flex-shrink: 0; }
.lv-stage-agent { font-size: calc(0.86rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); white-space: nowrap; }
.lv-stage-pill {
  padding: 0.18rem 0.62rem; border-radius: 999px; font-family: ui-monospace, monospace; font-size: calc(0.7rem * var(--ui-scale, 1));
  background: color-mix(in oklab, var(--accent) 16%, transparent); border: 1px solid color-mix(in oklab, var(--accent) 40%, transparent); color: var(--accent);
}
.lv-stage-top-actions { display: inline-flex; align-items: center; gap: 0.45rem; }
.lv-stage-ghost {
  display: inline-flex; align-items: center; gap: 0.38rem; padding: 0.36rem 0.72rem; border-radius: 999px;
  border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 74%, transparent);
  color: var(--text-muted); font-size: calc(0.75rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer;
  transition: border-color 0.14s ease, color 0.14s ease, background-color 0.14s ease;
}
.lv-stage-ghost:hover { border-color: var(--accent); color: var(--text); }
.lv-stage-ghost[aria-pressed="true"] { border-color: var(--accent); color: var(--accent); background: color-mix(in oklab, var(--accent) 14%, transparent); }
.lv-stage-center {
  position: relative; z-index: 2; flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 1.35rem; padding-block: 0.5rem;
}
.lv-stage-orb-btn {
  position: relative; width: min(21rem, 74vw); height: min(21rem, 74vw); max-height: 44vh; max-width: 44vh;
  display: flex; align-items: center; justify-content: center; border: 0; background: transparent; cursor: pointer; border-radius: 999px; padding: 0;
}
.lv-stage-orb-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 6px; }
.lv-stage-canvas { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }

/* Luminous Fluid Plasma Orb (shared by Main Stage .is-lg & Copilot Dock .is-sm) */
.lv-plasma-orb {
  position: relative; border-radius: 999px; overflow: hidden; isolation: isolate; flex-shrink: 0;
  background: radial-gradient(circle at 32% 28%, #eef8ff 0%, color-mix(in oklab, var(--accent) 82%, #60a5fa) 38%, color-mix(in oklab, var(--accent-glow, #3b82f6) 86%, #1d4ed8) 76%, #0b1636 100%);
  box-shadow: 0 0 42px color-mix(in oklab, var(--accent) 44%, transparent), inset 0 0 24px rgba(255, 255, 255, 0.34);
  transition: transform 0.14s ease, opacity 0.2s ease, box-shadow 0.22s ease; will-change: transform, opacity;
}
.lv-plasma-orb.is-lg { width: 9.25rem; height: 9.25rem; }
.lv-plasma-orb.is-sm { width: 3.65rem; height: 3.65rem; box-shadow: 0 6px 26px color-mix(in oklab, var(--accent) 42%, transparent), inset 0 0 14px rgba(255, 255, 255, 0.38); }
.lv-plasma-layer { position: absolute; inset: -30%; border-radius: 999px; pointer-events: none; will-change: transform; }
.lv-plasma-layer.is-a { background: radial-gradient(circle at 68% 72%, rgba(255, 255, 255, 0.92) 0%, rgba(224, 242, 254, 0.56) 28%, transparent 58%), radial-gradient(circle at 26% 24%, color-mix(in oklab, var(--accent) 65%, #93c5fd) 0%, transparent 56%); }
.lv-plasma-layer.is-b { background: radial-gradient(circle at 34% 76%, rgba(255, 255, 255, 0.72) 0%, transparent 48%), radial-gradient(circle at 74% 26%, color-mix(in oklab, var(--accent-glow, #6366f1) 70%, #2563eb) 0%, transparent 54%); mix-blend-mode: screen; opacity: 0.78; }
.lv-plasma-sheen { position: absolute; inset: 0; border-radius: 999px; pointer-events: none; background: radial-gradient(circle at 30% 22%, rgba(255, 255, 255, 0.45) 0%, transparent 46%); }
.lv-plasma-orb.is-muted { opacity: 0.46; filter: saturate(0.35); }
.lv-stage-captions { width: min(38rem, 100%); text-align: center; display: flex; flex-direction: column; gap: 0.42rem; min-height: 4.2rem; padding-inline: 0.5rem; }
.lv-stage-user { margin: 0; font-size: calc(0.84rem * var(--ui-scale, 1)); color: var(--text-subtle); min-height: 1.2rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lv-stage-reply { margin: 0; font-size: calc(1rem * var(--ui-scale, 1)); line-height: 1.55; color: var(--text); max-height: 5.2rem; overflow-y: auto; }
.lv-stage-dock {
  position: relative; z-index: 2; align-self: center; display: inline-flex; align-items: center; gap: 0.7rem;
  padding: 0.45rem 0.65rem; border-radius: 999px; border: 1px solid var(--border-subtle);
  background: color-mix(in oklab, var(--surface-raised) 84%, transparent); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  box-shadow: 0 12px 34px rgba(0, 0, 0, 0.38);
}
.lv-dock-btn, .cp-lv-btn {
  border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 78%, transparent);
  color: var(--text-muted); display: inline-flex; align-items: center; justify-content: center; cursor: pointer;
  transition: border-color 0.14s ease, background-color 0.14s ease, color 0.14s ease, transform 0.12s ease;
}
.lv-dock-btn { width: 2.9rem; height: 2.9rem; }
.lv-dock-btn:hover, .cp-lv-btn:hover { border-color: var(--accent); color: var(--text); }
.lv-dock-btn .lv-ico-off, .cp-lv-btn .lv-ico-off { display: none; }
.lv-dock-btn.is-off .lv-ico-on, .cp-lv-btn.is-off .lv-ico-on { display: none; }
.lv-dock-btn.is-off .lv-ico-off, .cp-lv-btn.is-off .lv-ico-off { display: inline-flex; }
.lv-dock-btn.is-off, .cp-lv-btn.is-off { color: #fca5a5; border-color: rgba(239, 68, 68, 0.48); background: rgba(239, 68, 68, 0.14); }
.lv-dock-btn.is-close, .cp-lv-btn.is-close { background: #eef2f8; border-color: #eef2f8; color: #04060f; }
.lv-dock-btn.is-close:hover, .cp-lv-btn.is-close:hover { background: #ffffff; border-color: #ffffff; transform: scale(1.05); }

/* Non-Blocking Copilot Inline Live Voice Plasma Orb Dock */
.cp-lv-bar {
  display: flex; flex-direction: column; align-items: center; gap: 0.55rem; padding: 0.72rem 0.72rem 0.5rem;
  border-top: 1px solid color-mix(in oklab, var(--cp-accent, var(--accent)) 28%, var(--border-subtle));
  background: radial-gradient(120% 100% at 50% 0%, color-mix(in oklab, var(--cp-accent, var(--accent)) 14%, transparent) 0%, color-mix(in oklab, var(--surface-glass-strong) 92%, transparent) 78%);
}
.cp-lv-orb-stage { position: relative; display: flex; align-items: center; justify-content: center; padding-block: 0.25rem; }
.cp-lv-orb-btn { position: relative; border: 0; background: transparent; padding: 0; border-radius: 999px; cursor: pointer; display: inline-flex; align-items: center; justify-content: center; }
.cp-lv-orb-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 4px; }
.cp-lv-ring { position: absolute; inset: -0.45rem; border-radius: 999px; pointer-events: none; opacity: 0.38; border: 1.5px solid color-mix(in oklab, var(--cp-accent, var(--accent)) 65%, #93c5fd); transition: transform 0.12s ease, opacity 0.18s ease; }
.cp-lv-foot { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; min-width: 0; }
.cp-lv-meta { min-width: 0; flex: 1 1 auto; display: flex; flex-direction: column; gap: 0.08rem; }
.cp-lv-status { font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; color: var(--cp-accent, var(--accent)); }
.cp-lv-caption { font-size: calc(0.73rem * var(--ui-scale, 1)); color: var(--text-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cp-lv-actions { display: inline-flex; align-items: center; gap: 0.35rem; flex-shrink: 0; }
.cp-lv-btn { width: 1.95rem; height: 1.95rem; }

/* 4-Step Per-Agent Answer Size / Verbosity Segmented Switch */
.verb-seg {
  display: flex; align-items: stretch; gap: 0.16rem; padding: 0.2rem; width: 100%;
  border-radius: 0.72rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 86%, transparent);
}
.verb-seg button {
  flex: 1 1 auto; padding: 0.34rem 0.45rem; border: 0; border-radius: 0.52rem; background: transparent; color: var(--text-muted);
  font-size: calc(0.74rem * var(--ui-scale, 1)); font-weight: 500; cursor: pointer; white-space: nowrap; text-align: center;
  transition: background-color 0.13s ease, color 0.13s ease;
}
.verb-seg button:hover { color: var(--text); }
.verb-seg button[aria-pressed="true"] { background: var(--accent); color: var(--text-on-accent, #04060f); font-weight: 600; }
.verb-seg.is-compact { padding: 0.14rem; border-radius: 0.58rem; gap: 0.1rem; }
.verb-seg.is-compact button { padding: 0.22rem 0.38rem; font-size: calc(0.68rem * var(--ui-scale, 1)); border-radius: 0.42rem; }
.agent-verb-strip { display: flex; flex-direction: column; gap: 0.25rem; }
.agent-verb-lbl { font-size: calc(0.66rem * var(--ui-scale, 1)); font-family: ui-monospace, monospace; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-subtle); }

/* Motion-Safe Animations (Compositor-Only transform & opacity) */
@media (prefers-reduced-motion: no-preference) {
  html:not(.realm-reduce-motion) .lv-stage:not(.is-motion-paused) .lv-plasma-layer.is-a,
  html:not(.realm-reduce-motion) .cp-lv-bar .lv-plasma-layer.is-a { animation: lv-plasma-swirl 8.5s linear infinite; }
  html:not(.realm-reduce-motion) .lv-stage:not(.is-motion-paused) .lv-plasma-layer.is-b,
  html:not(.realm-reduce-motion) .cp-lv-bar .lv-plasma-layer.is-b { animation: lv-plasma-swirl-rev 11s linear infinite; }
  html:not(.realm-reduce-motion) .lv-stage:not(.is-motion-paused) .lv-nebula.is-a { animation: lv-nebula-drift 12s ease-in-out infinite alternate; }
  html:not(.realm-reduce-motion) .lv-stage:not(.is-motion-paused) .lv-plasma-orb.is-speaking,
  html:not(.realm-reduce-motion) .cp-lv-bar .lv-plasma-orb.is-speaking { animation: lv-orb-speak 1.15s ease-in-out infinite; }
  html:not(.realm-reduce-motion) .lv-stage:not(.is-motion-paused) .lv-plasma-orb.is-thinking,
  html:not(.realm-reduce-motion) .cp-lv-bar .lv-plasma-orb.is-thinking { animation: lv-orb-think 1.55s ease-in-out infinite; }
}
@keyframes lv-plasma-swirl { from { transform: rotate(0deg) scale(1); } 50% { transform: rotate(180deg) scale(1.08); } to { transform: rotate(360deg) scale(1); } }
@keyframes lv-plasma-swirl-rev { from { transform: rotate(360deg) scale(1.06); } 50% { transform: rotate(180deg) scale(0.96); } to { transform: rotate(0deg) scale(1.06); } }
@keyframes lv-nebula-drift { from { transform: translate3d(-16px, -10px, 0) scale(0.96); opacity: 0.34; } to { transform: translate3d(18px, 12px, 0) scale(1.08); opacity: 0.52; } }
@keyframes lv-orb-speak { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.08); } }
@keyframes lv-orb-think { 0%, 100% { transform: scale(0.97); opacity: 0.88; } 50% { transform: scale(1.04); opacity: 1; } }
</style>"""
