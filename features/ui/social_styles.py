"""Modern Creator Studio CSS: Visual Carousel Designer & Multi-Track 9:16 Reels Video Editor."""

SOCIAL_STYLES_CSS: str = r"""<style id="realm-social-styles">
#social-modal.is-canvas-page[open] > .mem-body > * { max-inline-size: min(92rem, 100%); }
#social-modal [hidden] { display: none !important; }

/* Visual Carousel Designer */
.car-layout { display: grid; grid-template-columns: minmax(19rem, 0.95fr) minmax(22rem, 1.15fr); gap: 1.15rem; align-items: start; }
@media (max-width: 960px) { .car-layout { grid-template-columns: minmax(0, 1fr); } }
.car-stage-wrap { display: flex; flex-direction: column; align-items: center; gap: 0.75rem; }
.car-canvas {
  width: min(21.5rem, 100%); aspect-ratio: 4 / 5; border-radius: 1.15rem; position: relative; overflow: hidden;
  display: flex; flex-direction: column; justify-content: space-between; padding: 1.45rem 1.35rem;
  border: 1px solid color-mix(in oklab, var(--accent) 42%, var(--border-subtle)); box-shadow: 0 22px 54px rgba(0, 0, 0, 0.45);
  transition: aspect-ratio 0.18s ease, background 0.18s ease;
}
.car-canvas.is-sq { aspect-ratio: 1 / 1; }
.car-canvas.is-wide { aspect-ratio: 16 / 9; width: 100%; }
.car-canvas.is-th-obsidian, .reel-card-layer.is-th-obsidian { background: linear-gradient(160deg, #070B18 0%, #101D36 100%); color: #EEF2F8; }
.car-canvas.is-th-sunset, .reel-card-layer.is-th-sunset { background: linear-gradient(160deg, #1A0B22 0%, #441A33 100%); color: #FFF4F0; }
.car-canvas.is-th-emerald, .reel-card-layer.is-th-emerald { background: linear-gradient(160deg, #061614 0%, #0D332B 100%); color: #ECFDF5; }
.car-canvas.is-th-studio_light, .reel-card-layer.is-th-studio_light { background: linear-gradient(160deg, #F5F8FD 0%, #DCE6F4 100%); color: #0F172A; }
.car-canvas::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 4px; background: var(--accent); }
.car-canvas-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; font-family: ui-monospace, monospace; font-size: 0.72rem; color: var(--accent); letter-spacing: 0.05em; text-transform: uppercase; }
.car-canvas-main { display: flex; flex-direction: column; gap: 0.65rem; margin-block: auto; }
.car-canvas-h { margin: 0; font-size: 1.35rem; font-weight: 700; line-height: 1.2; letter-spacing: -0.02em; }
.car-canvas-b { margin: 0; font-size: 0.88rem; line-height: 1.55; opacity: 0.82; white-space: pre-wrap; }
.car-canvas-foot { font-family: ui-monospace, monospace; font-size: 0.72rem; opacity: 0.68; border-top: 1px solid currentColor; border-top-color: color-mix(in oklab, currentColor 18%, transparent); padding-top: 0.55rem; }
.car-nav-row { display: flex; align-items: center; justify-content: center; gap: 0.5rem; width: 100%; }
.car-strip { display: flex; gap: 0.45rem; overflow-x: auto; width: 100%; padding: 0.2rem 0.1rem 0.35rem; scrollbar-width: thin; }
.car-thumb {
  flex: 0 0 6.8rem; padding: 0.48rem 0.55rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle);
  background: color-mix(in oklab, var(--surface-raised) 82%, transparent); color: var(--text); text-align: left; cursor: pointer;
  display: flex; flex-direction: column; gap: 0.18rem; transition: border-color 0.14s ease, background-color 0.14s ease;
}
.car-thumb.is-active { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 14%, var(--surface-raised)); }
.car-thumb-n { font-family: ui-monospace, monospace; font-size: 0.65rem; color: var(--accent); }
.car-thumb-t { font-size: 0.72rem; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Dedicated 9:16 Reels Video Editor (NLE Workbench) */
.reel-topbar { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; padding: 0.78rem 1rem; border-radius: 0.95rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); }
.reel-top-grid { display: grid; grid-template-columns: minmax(15rem, 0.85fr) minmax(17.5rem, 0.95fr) minmax(18.5rem, 1.05fr); gap: 1rem; align-items: start; }
@media (max-width: 1080px) { .reel-top-grid { grid-template-columns: minmax(0, 1fr); } }
.reel-pane { display: flex; flex-direction: column; gap: 0.65rem; padding: 0.9rem 1rem; border-radius: 1rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); box-shadow: var(--card-shadow); min-width: 0; }
.reel-bin-list { display: flex; flex-direction: column; gap: 0.45rem; max-height: 22rem; overflow-y: auto; }
.reel-asset-row {
  display: flex; align-items: center; gap: 0.55rem; padding: 0.45rem 0.55rem; border-radius: 0.65rem;
  border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 82%, transparent); font-size: calc(0.75rem * var(--ui-scale, 1));
}
.reel-asset-kind { font-family: ui-monospace, monospace; font-size: 0.64rem; text-transform: uppercase; padding: 0.1rem 0.4rem; border-radius: 0.4rem; background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); flex-shrink: 0; }
.reel-asset-meta { min-width: 0; flex: 1; display: flex; flex-direction: column; }
.reel-asset-name { font-weight: 500; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.reel-asset-sub { font-family: ui-monospace, monospace; font-size: 0.66rem; color: var(--text-subtle); }

/* 9:16 Live Phone Preview Monitor */
.reel-monitor-col { display: flex; flex-direction: column; align-items: center; gap: 0.6rem; min-width: 0; }
.reel-phone {
  width: min(16.5rem, 100%); aspect-ratio: 9 / 16; border-radius: 1.5rem; padding: 0.4rem;
  background: #060912; border: 2px solid color-mix(in oklab, var(--border-control) 85%, transparent);
  box-shadow: 0 24px 54px rgba(0, 0, 0, 0.55); position: relative;
}
.reel-viewport { position: relative; width: 100%; height: 100%; border-radius: 1.25rem; overflow: hidden; background: #050811; }
.reel-media-el { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transition: transform 0.2s linear; }
.reel-card-layer { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: center; gap: 0.55rem; padding: 1.4rem 1.2rem; text-align: left; }
.reel-card-brand { font-family: ui-monospace, monospace; font-size: 0.64rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); }
.reel-card-h { margin: 0; font-size: 1.15rem; font-weight: 700; line-height: 1.22; }
.reel-card-sub { margin: 0; font-size: 0.78rem; line-height: 1.45; opacity: 0.82; }
.reel-cap-wrap { position: absolute; inset-inline: 0.7rem; z-index: 6; display: flex; justify-content: center; pointer-events: none; }
.reel-cap-wrap.is-pos-top { top: 15%; }
.reel-cap-wrap.is-pos-center { top: 50%; transform: translateY(-50%); }
.reel-cap-wrap.is-pos-bottom { bottom: 17%; }
.reel-cap-box { max-width: 100%; text-align: center; font-weight: 700; font-size: 0.84rem; line-height: 1.3; word-break: break-word; }
.reel-cap-box.is-cap-glass_pill { padding: 0.45rem 0.75rem; border-radius: 0.75rem; background: rgba(7, 11, 24, 0.8); border: 1px solid color-mix(in oklab, var(--accent) 70%, transparent); color: #F4F7FC; backdrop-filter: blur(8px); }
.reel-cap-box.is-cap-bold_pop { color: #FFFFFF; font-size: 0.94rem; text-shadow: 0 2px 6px rgba(0,0,0,0.95), 0 0 2px rgba(0,0,0,0.95); }
.reel-cap-box.is-cap-subtitle_bar { width: 100%; padding: 0.45rem 0.6rem; background: rgba(4, 6, 15, 0.86); border-top: 2px solid var(--accent); color: #F4F7FC; }
.reel-safezone { position: absolute; inset: 0; z-index: 8; pointer-events: none; border: 1px dashed rgba(255, 255, 255, 0.25); }
.reel-safezone::after { content: "SAFE ZONE"; position: absolute; right: 0.45rem; bottom: 18%; writing-mode: vertical-rl; font-family: ui-monospace, monospace; font-size: 0.56rem; color: rgba(255,255,255,0.45); letter-spacing: 0.1em; }
.reel-transport { width: min(18rem, 100%); max-width: 100%; display: flex; flex-direction: column; gap: 0.42rem; padding: 0.55rem 0.7rem; border-radius: 0.85rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 86%, transparent); box-sizing: border-box; }
.reel-tr-scrub-row { display: flex; align-items: center; gap: 0.5rem; width: 100%; min-width: 0; }
.reel-tr-btns-row { display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; width: 100%; }
.reel-timecode { font-family: ui-monospace, monospace; font-size: 0.7rem; color: var(--accent); white-space: nowrap; flex-shrink: 0; }
.reel-scrub { flex: 1 1 auto; min-width: 0; width: 100%; accent-color: var(--accent); cursor: pointer; }
.reel-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.45rem; }

/* Bottom Multi-Track NLE Timeline */
.reel-timeline { display: flex; flex-direction: column; gap: 0.5rem; padding: 0.85rem 1rem; border-radius: 1rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 90%, var(--surface-raised)); box-shadow: var(--card-shadow); }
.reel-tl-head { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; }
.reel-track-row { display: grid; grid-template-columns: 5.5rem minmax(0, 1fr); gap: 0.65rem; align-items: stretch; }
.reel-track-lbl { font-family: ui-monospace, monospace; font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-subtle); display: flex; align-items: center; }
.reel-track-lane { display: flex; gap: 0.35rem; overflow-x: auto; padding: 0.28rem; border-radius: 0.65rem; background: color-mix(in oklab, var(--surface-raised) 55%, transparent); border: 1px solid var(--border-subtle); min-height: 3.2rem; align-items: stretch; }
.reel-clip {
  min-width: 7.2rem; padding: 0.38rem 0.55rem; border-radius: 0.52rem; border: 1px solid var(--border-subtle);
  border-inline-start: 3px solid var(--accent); background: color-mix(in oklab, var(--background) 88%, transparent);
  color: var(--text); text-align: left; cursor: pointer; display: flex; flex-direction: column; justify-content: space-between; gap: 0.16rem; transition: border-color 0.13s ease, background-color 0.13s ease;
}
.reel-clip.is-kind-video { border-inline-start-color: #A78BFA; }
.reel-clip.is-kind-image { border-inline-start-color: #38D399; }
.reel-clip.is-active { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 16%, var(--surface-raised)); box-shadow: 0 0 0 1px color-mix(in oklab, var(--accent) 36%, transparent); }
.reel-clip-top { display: flex; align-items: center; justify-content: space-between; gap: 0.3rem; font-family: ui-monospace, monospace; font-size: 0.64rem; color: var(--text-subtle); }
.reel-clip-cap { font-size: 0.72rem; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.reel-cap-seg { min-width: 7.2rem; padding: 0.32rem 0.5rem; border-radius: 0.45rem; background: color-mix(in oklab, var(--accent) 10%, transparent); border: 1px solid color-mix(in oklab, var(--accent) 26%, transparent); font-size: 0.7rem; color: var(--text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; display: flex; align-items: center; }
.reel-audio-pill { flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 0.55rem; padding: 0.35rem 0.68rem; border-radius: 0.5rem; background: color-mix(in oklab, #38D399 12%, transparent); border: 1px solid color-mix(in oklab, #38D399 35%, transparent); font-size: 0.74rem; color: var(--text); }
.reel-rendered-box { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; padding: 0.85rem 1rem; border-radius: 0.9rem; border: 1px solid color-mix(in oklab, #38D399 42%, var(--border-subtle)); background: color-mix(in oklab, #38D399 8%, var(--surface-glass)); }
.reel-rendered-video { width: 9.5rem; aspect-ratio: 9 / 16; border-radius: 0.75rem; background: #000; border: 1px solid var(--border-subtle); }
</style>"""
