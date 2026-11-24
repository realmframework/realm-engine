"""Dedicated CSS for Per-Provider AI Cards, Decision Models Playground & Live Voice Overlay."""

AI_CARDS_STYLES_CSS: str = r"""<style id="realm-ai-cards-styles">
.prov-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(12.25rem, 1fr)); gap: 0.55rem; width: 100%; }
.prov-card {
  display: flex; align-items: flex-start; gap: 0.65rem; padding: 0.68rem 0.78rem; text-align: left;
  border-radius: 0.85rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent);
  color: var(--text); cursor: pointer; transition: border-color 0.14s ease, background-color 0.14s ease, box-shadow 0.14s ease;
}
.prov-card:hover:not(:disabled) { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 6%, var(--surface-raised)); }
.prov-card.is-active { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 12%, var(--surface-raised)); box-shadow: 0 0 0 1px color-mix(in oklab, var(--accent) 30%, transparent); }
.prov-card:disabled { opacity: 0.42; cursor: not-allowed; }
.prov-logo {
  width: 2rem; height: 2rem; border-radius: 0.58rem; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 92%, transparent); color: var(--text);
}
.prov-card.is-active .prov-logo { border-color: color-mix(in oklab, var(--accent) 50%, transparent); color: var(--accent); }
.prov-meta { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 0.16rem; }
.prov-top { display: flex; align-items: center; justify-content: space-between; gap: 0.35rem; }
.prov-name { font-size: calc(0.81rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.prov-desc { font-size: calc(0.71rem * var(--ui-scale, 1)); color: var(--text-subtle); line-height: 1.3; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.prov-dot { width: 0.48rem; height: 0.48rem; border-radius: 999px; flex-shrink: 0; background: var(--text-subtle); opacity: 0.4; }
.prov-dot.is-ok { background: #38D399; opacity: 1; box-shadow: 0 0 8px rgba(56, 211, 153, 0.55); }
.prov-dot.is-bad { background: #EF4444; opacity: 1; }
.prov-detail-card {
  border-radius: 0.95rem; border: 1px solid color-mix(in oklab, var(--accent) 26%, var(--border-subtle));
  background: var(--surface-glass); padding: 1rem 1.1rem; display: flex; flex-direction: column; gap: 0.85rem;
}
.prov-detail-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; padding-bottom: 0.75rem; border-bottom: 1px solid var(--border-subtle); }
.prov-region-pill { font-size: calc(0.68rem * var(--ui-scale, 1)); font-family: ui-monospace, monospace; padding: 0.14rem 0.52rem; border-radius: 999px; border: 1px solid var(--border-subtle); color: var(--text-muted); }
.prov-model-chips { display: flex; flex-wrap: wrap; gap: 0.4rem; }
.prov-model-chip {
  padding: 0.28rem 0.62rem; border-radius: 0.55rem; border: 1px solid var(--border-subtle);
  background: color-mix(in oklab, var(--background) 80%, transparent); color: var(--text-muted);
  font-size: calc(0.74rem * var(--ui-scale, 1)); font-family: ui-monospace, monospace; cursor: pointer; transition: border-color 0.12s ease, color 0.12s ease, background-color 0.12s ease;
}
.prov-model-chip:hover { border-color: var(--accent); color: var(--text); }
.prov-model-chip.is-selected { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); font-weight: 600; }

/* Decision Models ("System One") Section */
.dec-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(11.5rem, 1fr)); gap: 0.5rem; }
.dec-result-box { border-radius: 0.75rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent); padding: 0.7rem 0.85rem; font-size: calc(0.76rem * var(--ui-scale, 1)); }
.dec-prob-row { display: flex; align-items: center; gap: 0.55rem; margin-top: 0.35rem; }
.dec-prob-bar { flex: 1; height: 0.42rem; border-radius: 999px; background: rgba(255,255,255,0.08); overflow: hidden; }
.dec-prob-fill { height: 100%; border-radius: 999px; background: var(--accent); transition: width 0.25s ease; }

/* OpenAI-Style Live Voice Conversation Overlay */
#live-voice-modal {
  margin: auto; padding: 0; border: 1px solid color-mix(in oklab, var(--accent) 30%, var(--border)); border-radius: 1.5rem;
  width: min(28rem, calc(100vw - 2rem)); background: color-mix(in oklab, var(--surface-raised) 96%, var(--background));
  color: var(--text); box-shadow: 0 28px 80px rgba(0, 0, 0, 0.65); overflow: hidden;
}
#live-voice-modal::backdrop { background: rgba(2, 6, 16, 0.72); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); }
.lv-shell { display: flex; flex-direction: column; align-items: center; gap: 1.15rem; padding: 1.6rem 1.5rem 1.45rem; text-align: center; }
.lv-orb-wrap { position: relative; width: 7.75rem; height: 7.75rem; display: flex; align-items: center; justify-content: center; margin: 0.35rem 0; }
.lv-orb-ring {
  position: absolute; inset: 0; border-radius: 999px; border: 2px solid color-mix(in oklab, var(--accent) 55%, transparent);
  opacity: 0.35; transform: scale(1); transition: transform 0.12s ease, opacity 0.2s ease;
}
.lv-orb {
  width: 5.5rem; height: 5.5rem; border-radius: 999px;
  background: radial-gradient(circle at 35% 30%, color-mix(in oklab, var(--accent) 92%, #ffffff), var(--accent) 55%, color-mix(in oklab, var(--accent-glow, #6366F1) 75%, #04060F));
  box-shadow: 0 0 36px color-mix(in oklab, var(--accent) 50%, transparent);
  display: flex; align-items: center; justify-content: center; color: #04060F; transition: transform 0.12s ease, box-shadow 0.2s ease;
}
.lv-orb.is-speaking { animation: lv-breathe 1.15s ease-in-out infinite; }
.lv-orb.is-thinking { animation: lv-spin-glow 1.6s ease-in-out infinite; opacity: 0.85; }
@keyframes lv-breathe { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.09); } }
@keyframes lv-spin-glow { 0%, 100% { box-shadow: 0 0 24px color-mix(in oklab, var(--accent) 40%, transparent); } 50% { box-shadow: 0 0 48px color-mix(in oklab, var(--accent) 85%, transparent); } }
.lv-transcript { min-height: 2.6rem; max-height: 6.5rem; overflow-y: auto; width: 100%; font-size: calc(0.84rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.45; }
.lv-controls { display: flex; align-items: center; justify-content: center; gap: 0.85rem; padding-top: 0.35rem; }
.lv-btn {
  width: 3rem; height: 3rem; border-radius: 999px; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent);
  color: var(--text); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; transition: border-color 0.14s ease, background-color 0.14s ease, transform 0.12s ease;
}
.lv-btn:hover { border-color: var(--accent); background: var(--hover-tint); }
.lv-btn.is-muted { color: #FCA5A5; border-color: rgba(239, 68, 68, 0.45); background: rgba(239, 68, 68, 0.12); }
.lv-btn.is-end { background: #EF4444; border-color: #EF4444; color: #FFFFFF; }
.lv-btn.is-end:hover { filter: brightness(1.1); transform: scale(1.04); }
/* Guarantee HTML [hidden] always beats Tailwind .flex/.grid utilities inside Settings & Decision panels */
#decision-models-panel [hidden], #provider-detail-card [hidden], #settings-modal [hidden] { display: none !important; }
.live-voice-btn[aria-pressed="true"] {
  color: var(--accent) !important;
  background: color-mix(in oklab, var(--accent) 16%, transparent) !important;
  box-shadow: inset 0 0 0 1px color-mix(in oklab, var(--accent) 55%, transparent);
}
</style>"""
