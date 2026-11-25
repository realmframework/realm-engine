"""Modern Creator Studio CSS: Visual Carousel Designer & Full-Bleed Pro NLE Reels Video Editor."""

SOCIAL_STYLES_CSS: str = r"""<style id="realm-social-styles">
#social-modal.is-canvas-page[open] > .mem-body > * { max-inline-size: min(92rem, 100%); }
#social-modal.is-reels-mode > .mem-body { padding: 0.55rem 0.85rem 0.6rem !important; overflow: hidden !important; }
#social-modal.is-reels-mode > .mem-body > #soc-panel-reels { position: relative; max-inline-size: none !important; height: 100%; overflow: hidden; }
#social-modal [hidden] { display: none !important; }

/* Visual Carousel Designer */
.car-layout { display: grid; grid-template-columns: minmax(19rem, 0.95fr) minmax(22rem, 1.15fr); gap: 1.15rem; align-items: start; }
@media (max-width: 960px) { .car-layout { grid-template-columns: minmax(0, 1fr); } }
.car-stage-wrap { display: flex; flex-direction: column; align-items: center; gap: 0.75rem; }
.car-canvas {
  width: min(21.5rem, 100%); aspect-ratio: 4 / 5; border-radius: 1.15rem; position: relative; overflow: hidden;
  display: flex; flex-direction: column; justify-content: space-between; padding: 1.45rem 1.35rem;
  border: 1px solid color-mix(in oklab, var(--accent) 42%, var(--border-subtle)); box-shadow: 0 22px 54px rgba(0, 0, 0, 0.45);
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
.car-canvas-foot { font-family: ui-monospace, monospace; font-size: 0.72rem; opacity: 0.68; border-top: 1px solid color-mix(in oklab, currentColor 18%, transparent); padding-top: 0.55rem; }
.car-nav-row { display: flex; align-items: center; justify-content: center; gap: 0.5rem; width: 100%; }
.car-strip { display: flex; gap: 0.45rem; overflow-x: auto; width: 100%; padding: 0.2rem 0.1rem 0.35rem; scrollbar-width: thin; }
.car-thumb { flex: 0 0 6.8rem; padding: 0.48rem 0.55rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 82%, transparent); color: var(--text); text-align: left; cursor: pointer; display: flex; flex-direction: column; gap: 0.18rem; }
.car-thumb.is-active { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 14%, var(--surface-raised)); }
.car-thumb-n { font-family: ui-monospace, monospace; font-size: 0.65rem; color: var(--accent); }
.car-thumb-t { font-size: 0.72rem; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Full-Bleed Pro NLE Reels Video Editor */
.nle-shell { display: grid; grid-template-rows: auto minmax(0, 1fr) auto; gap: 0.55rem; height: 100%; min-height: 0; }
.nle-topbar { display: flex; align-items: center; justify-content: space-between; gap: 0.55rem; flex-wrap: nowrap; padding: 0.42rem 0.72rem; border-radius: 0.8rem; border: 1px solid var(--border-subtle); background: var(--surface-glass-strong); overflow-x: auto; }
.nle-title-inp { background: transparent; border: 1px solid transparent; border-radius: 0.5rem; color: var(--text); font-size: 0.88rem; font-weight: 600; padding: 0.24rem 0.48rem; width: 11rem; height: 2rem; outline: none; }
.nle-title-inp:hover, .nle-title-inp:focus { border-color: var(--border-control); background: color-mix(in oklab, var(--background) 85%, transparent); }
.nle-draft-sel { width: auto !important; max-width: 12.5rem; height: 2rem; padding: 0.2rem 1.7rem 0.2rem 0.55rem !important; font-size: 0.75rem !important; white-space: nowrap; }
.nle-seg { display: inline-flex; padding: 0.16rem; border-radius: 0.6rem; background: color-mix(in oklab, var(--background) 85%, transparent); border: 1px solid var(--border-subtle); gap: 0.14rem; flex-shrink: 0; }
.nle-seg button { padding: 0.24rem 0.58rem; border: 0; border-radius: 0.44rem; background: transparent; color: var(--text-muted); font-size: 0.73rem; font-weight: 600; white-space: nowrap; cursor: pointer; transition: background-color 0.12s ease, color 0.12s ease; }
.nle-seg button[aria-pressed="true"], .nle-seg button[aria-selected="true"] { background: var(--accent); color: var(--text-on-accent, #04060F); }
.nle-work { display: grid; grid-template-columns: clamp(12.5rem, 18vw, 16rem) minmax(0, 1fr) clamp(16rem, 22vw, 19.5rem); gap: 0.65rem; min-height: 0; height: 100%; overflow: hidden; }
@media (max-width: 1020px) { .nle-work { grid-template-columns: minmax(0, 1fr); overflow-y: auto; } }
.nle-panel { display: flex; flex-direction: column; gap: 0.55rem; padding: 0.7rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); min-width: 0; min-height: 0; overflow: hidden; }
.nle-dropzone {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.3rem; padding: 0.72rem 0.65rem;
  border-radius: 0.72rem; border: 1.5px dashed color-mix(in oklab, var(--accent) 45%, var(--border-subtle));
  background: color-mix(in oklab, var(--accent) 6%, var(--background)); color: var(--text-muted); text-align: center; cursor: pointer; font-size: 0.74rem; transition: border-color 0.14s ease, background-color 0.14s ease;
}
.nle-dropzone:hover, .nle-dropzone.is-drag { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 14%, var(--background)); color: var(--text); }
.nle-bin-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.45rem; flex: 1 1 0; min-height: 0; overflow-y: auto; align-content: start; padding-right: 0.1rem; }
.nle-asset-card { position: relative; border-radius: 0.65rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 88%, transparent); overflow: hidden; display: flex; flex-direction: column; cursor: pointer; transition: border-color 0.13s ease, transform 0.13s ease; }
.nle-asset-card:hover { border-color: var(--accent); transform: translateY(-1px); }
.nle-asset-thumb { position: relative; aspect-ratio: 16 / 10; background: #040710; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.nle-asset-thumb img, .nle-asset-thumb video { width: 100%; height: 100%; object-fit: cover; display: block; pointer-events: none; }
.nle-asset-badge { position: absolute; bottom: 0.22rem; right: 0.22rem; padding: 0.06rem 0.32rem; border-radius: 0.32rem; background: rgba(4, 6, 15, 0.86); color: #EEF2F8; font-family: ui-monospace, monospace; font-size: 0.61rem; }
.nle-asset-rm { position: absolute; top: 0.22rem; right: 0.22rem; width: 1.25rem; height: 1.25rem; border-radius: 999px; border: 0; background: rgba(4, 6, 15, 0.84); color: #FCA5A5; font-size: 0.66rem; cursor: pointer; display: inline-flex; align-items: center; justify-content: center; opacity: 0; transition: opacity 0.12s ease; }
.nle-asset-card:hover .nle-asset-rm { opacity: 1; }
.nle-asset-foot { padding: 0.3rem 0.42rem; display: flex; align-items: center; justify-content: space-between; gap: 0.22rem; font-size: 0.68rem; color: var(--text); }
.nle-asset-foot span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* Center Pro Monitor Stage — Viewport-Fit Grid (Zero Overlap) */
.nle-stage { display: grid; grid-template-rows: minmax(0, 1fr) auto; gap: 0.5rem; padding: 0.62rem 0.72rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: radial-gradient(circle at 50% 42%, rgba(20, 32, 56, 0.45), rgba(4, 6, 14, 0.96)); min-width: 0; min-height: 0; overflow: hidden; }
.nle-stage.is-drag { border-color: var(--accent); box-shadow: inset 0 0 0 2px color-mix(in oklab, var(--accent) 45%, transparent); }
.nle-canvas-wrap { min-height: 0; height: 100%; width: 100%; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.reel-viewport { position: relative; height: 100%; max-height: 100%; max-width: 100%; width: auto; aspect-ratio: 9 / 16; border-radius: 0.8rem; overflow: hidden; background: #03050B; border: 1px solid rgba(255, 255, 255, 0.14); box-shadow: 0 18px 44px rgba(0, 0, 0, 0.62); }
.reel-viewport.is-ar-1_1 { aspect-ratio: 1 / 1; height: 100%; width: auto; }
.reel-viewport.is-ar-16_9 { aspect-ratio: 16 / 9; width: min(100%, 40rem); height: auto; max-height: 100%; }
.reel-empty-stage { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.55rem; padding: 1.2rem; text-align: center; color: var(--text-muted); }
.reel-media-bg { position: absolute; inset: -14%; width: 128%; height: 128%; object-fit: cover; filter: blur(22px) brightness(0.65); pointer-events: none; }
.reel-media-el { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transition: filter 0.14s ease; }
.reel-media-el.is-fit-blur { object-fit: contain; z-index: 2; }
.reel-flt-cinematic { filter: contrast(1.12) saturate(0.88) brightness(0.96); }
.reel-flt-warm { filter: saturate(1.18) sepia(0.14) brightness(1.03); }
.reel-flt-vivid { filter: contrast(1.15) saturate(1.36); }
.reel-flt-bw { filter: grayscale(1) contrast(1.18); }
.reel-card-layer { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: center; gap: 0.5rem; padding: 1.2rem 1rem; text-align: left; }
.reel-card-brand { font-family: ui-monospace, monospace; font-size: 0.62rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); }
.reel-card-h { margin: 0; font-size: 1.1rem; font-weight: 700; line-height: 1.22; }
.reel-card-sub { margin: 0; font-size: 0.76rem; line-height: 1.45; opacity: 0.82; }
.reel-cap-wrap { position: absolute; inset-inline: 0.65rem; z-index: 6; display: flex; justify-content: center; pointer-events: none; }
.reel-cap-wrap.is-pos-top { top: 13%; }
.reel-cap-wrap.is-pos-center { top: 50%; transform: translateY(-50%); }
.reel-cap-wrap.is-pos-bottom { bottom: 13%; }
.reel-cap-box { max-width: 100%; text-align: center; font-weight: 700; font-size: 0.84rem; line-height: 1.28; word-break: break-word; }
.reel-cap-box.is-cap-glass_pill { padding: 0.38rem 0.7rem; border-radius: 0.7rem; background: rgba(7, 11, 24, 0.82); border: 1px solid color-mix(in oklab, var(--accent) 70%, transparent); color: #F4F7FC; backdrop-filter: blur(8px); }
.reel-cap-box.is-cap-bold_pop { color: #FFFFFF; font-size: 0.94rem; text-shadow: 0 2px 6px rgba(0,0,0,0.95), 0 0 2px rgba(0,0,0,0.95); }
.reel-cap-box.is-cap-subtitle_bar { width: 100%; padding: 0.38rem 0.55rem; background: rgba(4, 6, 15, 0.86); border-top: 2px solid var(--accent); color: #F4F7FC; }
.reel-safezone { position: absolute; inset: 10% 14% 18% 6%; z-index: 8; pointer-events: none; border: 1px dashed rgba(255, 255, 255, 0.35); border-radius: 0.4rem; }
.nle-transport { width: 100%; min-width: 0; display: flex; align-items: center; gap: 0.35rem; flex-wrap: nowrap; padding: 0.32rem 0.48rem; border-radius: 0.7rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 92%, transparent); }
.nle-transport .wb-btn-sm { padding-inline: 0.45rem; white-space: nowrap; }
.reel-timecode { font-family: ui-monospace, monospace; font-size: 0.7rem; color: var(--accent); white-space: nowrap; }
.reel-scrub { flex: 1 1 3rem; min-width: 2.2rem; accent-color: var(--accent); cursor: pointer; }

/* Inspector & Multi-Track NLE Timeline */
.nle-insp-body { display: flex; flex-direction: column; gap: 0.55rem; overflow-y: auto; flex: 1 1 0; min-height: 0; padding-right: 0.1rem; }
.nle-pill-row { display: flex; flex-wrap: wrap; gap: 0.28rem; }
.nle-pill { padding: 0.24rem 0.52rem; border-radius: 0.48rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 82%, transparent); color: var(--text-muted); font-size: 0.72rem; font-weight: 500; cursor: pointer; }
.nle-pill[aria-pressed="true"] { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 16%, transparent); color: var(--accent); font-weight: 600; }
.reel-timeline { display: flex; flex-direction: column; gap: 0.32rem; padding: 0.52rem 0.78rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 94%, var(--surface-raised)); min-height: 0; }
.nle-tl-bar { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: nowrap; }
.nle-tl-tracks { position: relative; display: flex; flex-direction: column; gap: 0.26rem; }
.nle-ruler-row { display: grid; grid-template-columns: 4.5rem minmax(0, 1fr); gap: 0.5rem; align-items: center; }
.nle-ruler { position: relative; height: 1.15rem; border-radius: 0.36rem; background: color-mix(in oklab, var(--surface-raised) 72%, transparent); border: 1px solid var(--border-subtle); cursor: ew-resize; overflow: hidden; display: flex; align-items: center; justify-content: space-between; padding-inline: 0.42rem; font-family: ui-monospace, monospace; font-size: 0.62rem; color: var(--text-subtle); user-select: none; }
.nle-playhead-dot { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--accent); box-shadow: 0 0 8px var(--accent); pointer-events: none; left: 0%; }
.reel-track-row { display: grid; grid-template-columns: 4.5rem minmax(0, 1fr); gap: 0.5rem; align-items: stretch; }
.reel-track-lbl { font-family: ui-monospace, monospace; font-size: 0.64rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-subtle); display: flex; align-items: center; }
.reel-track-lane { position: relative; display: flex; gap: 0.28rem; overflow-x: auto; padding: 0.2rem; border-radius: 0.52rem; background: color-mix(in oklab, var(--surface-raised) 50%, transparent); border: 1px solid var(--border-subtle); min-height: 2.55rem; align-items: stretch; }
.reel-clip { min-width: 7rem; padding: 0.26rem 0.5rem; border-radius: 0.46rem; border: 1px solid var(--border-subtle); border-inline-start: 3px solid var(--accent); background: color-mix(in oklab, var(--background) 88%, transparent); color: var(--text); text-align: left; cursor: pointer; display: flex; flex-direction: column; justify-content: space-between; gap: 0.1rem; }
.reel-clip.is-kind-video { border-inline-start-color: #A78BFA; }
.reel-clip.is-kind-image { border-inline-start-color: #38D399; }
.reel-clip.is-active { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 16%, var(--surface-raised)); box-shadow: 0 0 0 1px color-mix(in oklab, var(--accent) 40%, transparent); }
.reel-clip-top { display: flex; align-items: center; justify-content: space-between; gap: 0.28rem; font-family: ui-monospace, monospace; font-size: 0.61rem; color: var(--text-subtle); }
.reel-clip-cap { font-size: 0.7rem; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.reel-cap-seg { min-width: 7rem; padding: 0.2rem 0.46rem; border-radius: 0.4rem; background: color-mix(in oklab, var(--accent) 10%, transparent); border: 1px solid color-mix(in oklab, var(--accent) 26%, transparent); font-size: 0.69rem; color: var(--text-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; display: flex; align-items: center; }
.reel-audio-pill { flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding: 0.24rem 0.58rem; border-radius: 0.42rem; background: color-mix(in oklab, #38D399 12%, transparent); border: 1px solid color-mix(in oklab, #38D399 35%, transparent); font-size: 0.72rem; color: var(--text); }
.nle-float-approval { position: absolute; top: 3.35rem; left: 50%; transform: translateX(-50%); z-index: 32; width: min(36rem, calc(100% - 2rem)); box-shadow: 0 20px 54px rgba(0, 0, 0, 0.75); }
.reel-rendered-box { position: absolute; right: 0.85rem; bottom: 0.85rem; z-index: 30; width: min(27rem, calc(100% - 1.7rem)); display: flex; align-items: center; gap: 0.85rem; padding: 0.72rem 0.88rem; border-radius: 0.9rem; border: 1px solid color-mix(in oklab, #38D399 55%, var(--border-subtle)); background: color-mix(in oklab, var(--background) 95%, #061A16); box-shadow: 0 24px 64px rgba(0, 0, 0, 0.78); backdrop-filter: blur(18px); }
.reel-rendered-video { width: 7rem; aspect-ratio: 9 / 16; border-radius: 0.55rem; background: #000; border: 1px solid var(--border-subtle); flex-shrink: 0; }
</style>"""
