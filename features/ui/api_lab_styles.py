"""Modern Postman/Bruno-style API Lab styles inside Programming Studio."""

API_LAB_STYLES_CSS: str = r"""<style id="realm-apilab-styles">
.al-shell { display: flex; flex-direction: column; gap: 0.75rem; }
.al-topbar {
  display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; flex-wrap: wrap;
  padding: 0.62rem 0.85rem; border-radius: 0.9rem; border: 1px solid var(--border-subtle); background: var(--surface-glass-strong);
}
.al-ctx-grp { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; min-width: 0; }
.al-ctx-sel {
  height: 2rem; padding: 0.2rem 1.8rem 0.2rem 0.6rem !important; border-radius: 0.55rem; font-size: 0.76rem;
  border: 1px solid var(--border-subtle); background-color: color-mix(in oklab, var(--background) 88%, transparent); color: var(--text); max-width: 14rem;
}
.al-drawer {
  border-radius: 0.9rem; border: 1px solid color-mix(in oklab, var(--accent) 32%, var(--border-subtle));
  background: color-mix(in oklab, var(--background) 92%, var(--surface-raised)); padding: 0.85rem 1rem; display: flex; flex-direction: column; gap: 0.65rem;
}
.al-drawer-grid { display: grid; grid-template-columns: minmax(14rem, 0.9fr) minmax(0, 1.35fr); gap: 0.85rem; align-items: start; }
@media (max-width: 860px) { .al-drawer-grid { grid-template-columns: minmax(0, 1fr); } }
.al-work { display: grid; grid-template-columns: minmax(14.5rem, 17rem) minmax(0, 1fr); gap: 0.8rem; align-items: start; }
@media (max-width: 900px) { .al-work { grid-template-columns: minmax(0, 1fr); } }
.al-sidebar {
  display: flex; flex-direction: column; gap: 0.5rem; padding: 0.72rem; border-radius: 0.9rem;
  border: 1px solid var(--border-subtle); background: var(--surface-glass); max-height: 40rem; overflow-y: auto;
}
.al-col-hdr { font-family: ui-monospace, monospace; font-size: 0.65rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--text-subtle); padding: 0.3rem 0.3rem 0.1rem; }
.al-case-row {
  width: 100%; display: flex; align-items: center; gap: 0.45rem; padding: 0.44rem 0.52rem; border-radius: 0.6rem;
  border: 1px solid transparent; background: transparent; color: var(--text); text-align: left; cursor: pointer; font-size: 0.76rem;
}
.al-case-row:hover { background: color-mix(in oklab, var(--surface-raised) 82%, transparent); border-color: var(--border-subtle); }
.al-case-row.is-active { border-color: var(--accent); background: color-mix(in oklab, var(--accent) 13%, var(--surface-raised)); }
.al-meth { font-family: ui-monospace, monospace; font-size: 0.63rem; font-weight: 700; padding: 0.1rem 0.34rem; border-radius: 0.32rem; flex-shrink: 0; }
.al-m-GET { background: rgba(56, 211, 153, 0.16); color: #38D399; }
.al-m-POST { background: rgba(75, 184, 232, 0.18); color: #4BB8E8; }
.al-m-PUT { background: rgba(245, 158, 11, 0.18); color: #F59E0B; }
.al-m-PATCH { background: rgba(167, 139, 250, 0.18); color: #C084FC; }
.al-m-DELETE { background: rgba(239, 68, 68, 0.18); color: #FCA5A5; }
.al-m-HEAD { background: rgba(148, 163, 184, 0.18); color: #CBD5E1; }
.al-main { display: flex; flex-direction: column; gap: 0.75rem; min-width: 0; }
.al-req-card, .al-resp-card {
  display: flex; flex-direction: column; gap: 0.65rem; padding: 0.85rem 0.95rem; border-radius: 0.9rem;
  border: 1px solid var(--border-subtle); background: var(--surface-glass); min-width: 0;
}
.al-url-row { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
.al-meth-sel { width: 6.2rem; font-family: ui-monospace, monospace; font-weight: 700; font-size: 0.78rem; }
.al-subtabs { display: inline-flex; gap: 0.2rem; padding: 0.18rem; border-radius: 0.6rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 85%, transparent); width: fit-content; }
.al-subtabs button { padding: 0.24rem 0.62rem; border: 0; border-radius: 0.44rem; background: transparent; color: var(--text-muted); font-size: 0.73rem; font-weight: 600; cursor: pointer; }
.al-subtabs button[aria-pressed="true"] { background: var(--accent); color: var(--text-on-accent, #04060F); }
.al-code-ta {
  width: 100%; min-height: 7.5rem; padding: 0.65rem 0.78rem; border-radius: 0.65rem; border: 1px solid var(--border-subtle);
  background: color-mix(in oklab, var(--background) 92%, #02040a); color: var(--text); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.77rem; line-height: 1.5; outline: none;
}
.al-code-ta:focus { border-color: var(--accent); }
.al-resp-pre {
  margin: 0; padding: 0.75rem 0.9rem; border-radius: 0.68rem; border: 1px solid var(--border-subtle);
  background: color-mix(in oklab, var(--background) 94%, #02040a); color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.76rem; line-height: 1.55; max-height: 20rem; overflow: auto; white-space: pre-wrap; word-break: break-word;
}
.al-assert-pill { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.2rem 0.55rem; border-radius: 999px; font-family: ui-monospace, monospace; font-size: 0.7rem; border: 1px solid var(--border-subtle); }
.al-assert-pill.is-pass { border-color: rgba(56, 211, 153, 0.45); background: rgba(56, 211, 153, 0.12); color: #38D399; }
.al-assert-pill.is-fail { border-color: rgba(239, 68, 68, 0.5); background: rgba(239, 68, 68, 0.14); color: #FCA5A5; }
.al-suite-row { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; padding: 0.38rem 0.55rem; border-radius: 0.52rem; border: 1px solid var(--border-subtle); background: color-mix(in oklab, var(--background) 84%, transparent); font-size: 0.74rem; }
</style>"""
