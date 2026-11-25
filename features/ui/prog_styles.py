"""Modern Engineering Command Center styles for Programming Studio & REALM v2.0 Autonomy."""

from features.ui.api_lab_styles import API_LAB_STYLES_CSS
from features.ui.dev_services_styles import DEV_SERVICES_STYLES_CSS

PROG_STYLES_CSS: str = API_LAB_STYLES_CSS + DEV_SERVICES_STYLES_CSS + r"""<style id="realm-prog-styles">
#prog-modal[open] { display: flex; flex-direction: column; width: min(74rem, calc(100vw - 2rem)); max-height: min(56rem, 90dvh); padding: 0; overflow: hidden; }
#prog-modal.is-canvas-page[open] > .mem-body > * { max-inline-size: min(88rem, 100%); }
#prog-modal .mod-agent-sel { width: 100%; max-width: none; }
.pr-tier { display: inline-flex; align-items: center; padding: 0.14rem 0.55rem; border-radius: 999px; font-family: ui-monospace, monospace; font-size: calc(0.68rem * var(--ui-scale, 1)); font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; border: 1px solid var(--border-subtle); }
.pr-tier.is-tier_1 { border-color: color-mix(in oklab, var(--status-ok, #38D399) 55%, transparent); background: color-mix(in oklab, var(--status-ok, #38D399) 12%, transparent); color: var(--status-ok, #38D399); }
.pr-tier.is-tier_2 { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 12%, transparent); color: var(--accent); }
.pr-tier.is-tier_3 { border-color: color-mix(in oklab, light-dark(#B45309, #F59E0B) 55%, transparent); background: color-mix(in oklab, light-dark(#B45309, #F59E0B) 12%, transparent); color: light-dark(#B45309, #F59E0B); }

/* Live Engineering Health Hero Strip */
.pr-hero-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: 0.75rem; }
.pr-kpi-card {
  display: flex; flex-direction: column; justify-content: space-between; gap: 0.55rem; padding: 0.95rem 1.05rem; min-width: 0; overflow: hidden;
  border-radius: 1rem; border: 1px solid var(--border-subtle); background: var(--surface-glass); background-image: var(--accent-sheen);
  backdrop-filter: blur(16px) saturate(125%); -webkit-backdrop-filter: blur(16px) saturate(125%); box-shadow: var(--card-shadow);
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.pr-kpi-card:hover { border-color: color-mix(in oklab, var(--accent) 42%, var(--border-subtle)); }
.pr-kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; min-width: 0; }
.pr-kpi-lbl { font-size: calc(0.7rem * var(--ui-scale, 1)); font-family: ui-monospace, monospace; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); }
.pr-kpi-val { font-size: calc(1.12rem * var(--ui-scale, 1)); font-weight: 650; color: var(--text); letter-spacing: -0.015em; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pr-kpi-sub { font-size: calc(0.74rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.4; overflow-wrap: anywhere; word-break: break-word; }
.pr-kpi-act { align-self: flex-start; margin-top: 0.1rem; }

/* Detected Toolchain Verification Cards */
.pr-preset-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(17.5rem, 1fr)); gap: 0.75rem; }
.pr-preset-card {
  display: flex; flex-direction: column; gap: 0.55rem; padding: 0.9rem 1rem; border-radius: 0.9rem;
  border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 82%, var(--surface-raised));
  transition: border-color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease;
}
.pr-preset-card:hover { border-color: color-mix(in oklab, var(--accent) 55%, transparent); background: color-mix(in oklab, var(--accent) 6%, var(--surface-raised)); }
.pr-preset-card.is-pass { border-color: color-mix(in oklab, #38D399 42%, var(--border-subtle)); }
.pr-preset-card.is-fail { border-color: color-mix(in oklab, #EF4444 48%, var(--border-subtle)); }
.pr-preset-card.is-running { border-color: var(--accent); box-shadow: 0 0 0 1px color-mix(in oklab, var(--accent) 32%, transparent); }
.pr-preset-head { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
.pr-preset-name { display: inline-flex; align-items: center; gap: 0.48rem; font-size: calc(0.86rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); min-width: 0; }
.pr-preset-cmd { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.73rem * var(--ui-scale, 1)); color: var(--text-muted); background: color-mix(in oklab, var(--background) 90%, transparent); border: 1px solid var(--border-subtle); border-radius: 0.5rem; padding: 0.34rem 0.55rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pr-preset-foot { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; margin-top: auto; }
.pr-run-btn {
  display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.32rem 0.78rem; border-radius: 0.55rem; border: 1px solid color-mix(in oklab, var(--accent) 45%, transparent);
  background: color-mix(in oklab, var(--accent) 14%, transparent); color: var(--accent); font-size: calc(0.76rem * var(--ui-scale, 1)); font-weight: 600; cursor: pointer; transition: filter 0.14s ease, background-color 0.14s ease;
}
.pr-run-btn:hover:not(:disabled) { background: var(--accent); color: var(--text-on-accent, #04060F); }
.pr-run-btn:disabled { opacity: 0.55; cursor: wait; }

/* Runner Console & History Split */
.pr-runner-split { display: grid; grid-template-columns: minmax(0, 1.65fr) minmax(17.5rem, 0.85fr); gap: 1rem; align-items: start; }
@media (max-width: 960px) { .pr-runner-split { grid-template-columns: minmax(0, 1fr); } }
.pr-console {
  border-radius: 1rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 92%, #02040a);
  box-shadow: var(--card-shadow); overflow: hidden; display: flex; flex-direction: column;
}
.pr-console-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 0.65rem; flex-wrap: wrap;
  padding: 0.68rem 0.95rem; border-bottom: 1px solid var(--border-subtle); background: var(--surface-glass-strong);
}
.pr-console-title { display: flex; align-items: center; gap: 0.55rem; min-width: 0; flex-wrap: wrap; }
.pr-console-cmd { font-family: ui-monospace, monospace; font-size: calc(0.76rem * var(--ui-scale, 1)); color: var(--text-muted); max-width: 24rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pr-console-acts { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; }
.pr-diff-pre {
  margin: 0; padding: 0.95rem 1.1rem; border: 0; background: transparent; color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: calc(0.78rem * var(--ui-scale, 1));
  line-height: 1.58; min-height: 15rem; max-height: 28rem; overflow: auto; white-space: pre-wrap; word-break: break-word;
}
.pr-line-add { color: #38D399; background: rgba(56, 211, 153, 0.08); display: block; padding-inline: 0.35rem; margin-inline: -0.35rem; border-radius: 0.25rem; }
.pr-line-del { color: #FCA5A5; background: rgba(239, 68, 68, 0.09); display: block; padding-inline: 0.35rem; margin-inline: -0.35rem; border-radius: 0.25rem; }
.pr-line-hunk { color: #4BB8E8; font-weight: 600; display: block; }

.pr-run-item {
  width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 0.55rem; padding: 0.58rem 0.72rem;
  border-radius: 0.68rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 78%, transparent);
  color: var(--text); font-size: calc(0.76rem * var(--ui-scale, 1)); text-align: left; cursor: pointer; transition: border-color 0.13s ease, background-color 0.13s ease;
}
.pr-run-item:hover { border-color: color-mix(in oklab, var(--accent) 45%, transparent); }
.pr-run-item.is-selected { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 12%, var(--surface-raised)); }

/* ADR Studio & Source Control Bridge */
.pr-studio-split { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(21rem, 1fr); gap: 1rem; align-items: start; }
@media (max-width: 960px) { .pr-studio-split { grid-template-columns: minmax(0, 1fr); } }
.pr-adr-meta { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 0.5rem; padding-top: 0.35rem; border-top: 1px solid var(--border-subtle); }
.pr-adr-field { display: flex; flex-direction: column; gap: 0.15rem; font-size: calc(0.74rem * var(--ui-scale, 1)); }
.pr-adr-field strong { font-size: calc(0.67rem * var(--ui-scale, 1)); text-transform: uppercase; letter-spacing: 0.04em; color: var(--text-subtle); font-family: ui-monospace, monospace; }
.pr-adr-field span { color: var(--text-muted); line-height: 1.45; }
.pr-git-hero {
  display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; padding: 1.05rem 1.25rem;
  border-radius: 1rem; border: 1px solid color-mix(in oklab, var(--accent) 34%, var(--border-subtle));
  background: color-mix(in oklab, var(--accent) 8%, var(--surface-glass)); box-shadow: var(--card-shadow);
}
.pr-file-btn {
  width: 100%; display: flex; align-items: center; gap: 0.55rem; padding: 0.42rem 0.6rem; border-radius: 0.55rem;
  border: 1px solid transparent; background: transparent; color: var(--text); font-family: ui-monospace, monospace; font-size: calc(0.76rem * var(--ui-scale, 1));
  text-align: left; cursor: pointer; transition: background-color 0.12s ease, border-color 0.12s ease;
}
.pr-file-btn:hover { background: var(--hover-tint); border-color: var(--border-subtle); }

/* Autonomy Ceiling Matrix & Approval Banner */
.pr-ceil-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14.5rem, 1fr)); gap: 0.65rem; }
.pr-ceil-card { display: flex; flex-direction: column; gap: 0.3rem; padding: 0.78rem 0.9rem; border-radius: 0.85rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--surface-raised) 75%, transparent); text-align: left; cursor: pointer; transition: border-color 0.15s ease, background-color 0.15s ease; }
.pr-ceil-card:hover { border-color: var(--accent); }
.pr-ceil-card[aria-pressed="true"] { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 12%, var(--surface-raised)); }
.pr-ceil-name { font-size: calc(0.84rem * var(--ui-scale, 1)); font-weight: 600; color: var(--text); }
.pr-ceil-sub { font-size: calc(0.74rem * var(--ui-scale, 1)); color: var(--text-muted); line-height: 1.4; }
.pr-approval-bar { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; padding: 0.75rem 1rem; border-radius: 0.85rem; border: 1px solid color-mix(in oklab, light-dark(#B45309, #F59E0B) 55%, transparent); background: color-mix(in oklab, light-dark(#B45309, #F59E0B) 12%, var(--surface-raised)); }
#prog-modal [hidden] { display: none !important; }
</style>"""
