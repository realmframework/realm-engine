"""Guard against uncompiled Tailwind utility classes silently doing nothing in static ui.css."""

from __future__ import annotations

import pathlib
import re

UI_DIR = pathlib.Path(__file__).resolve().parent
_TW_UTILITY_RE = re.compile(
    r"^(?:(?:sm|md|lg|hover|focus|focus-within|focus-visible|active|disabled|group-hover|group-focus-within|placeholder|last):)*"
    r"(?:m|mx|my|mt|mb|ml|mr|p|px|py|pt|pb|pl|pr|gap|gap-x|gap-y|w|h|min-w|max-w|min-h|max-h|top|bottom|left|right|inset|"
    r"flex|flex-row|flex-col|flex-wrap|flex-nowrap|self-|items-|justify-|grid|col-span-|text-|bg-|border-|rounded|opacity-|select-|accent-|z-)"
)
_IGNORE_SEMANTIC = {
    "flex-1", "flex-none", "flex-auto",
    "text-2xs", "text-xs", "text-sm", "text-base", "text-lg", "text-xl",
    "mb-head", "mb-body", "mt-card", "pc-chip-ag", "ft-file", "rag-mode-btn",
}


def _collect_css_corpus() -> str:
    parts = [(UI_DIR / "static" / "ui.css").read_text(encoding="utf-8")]
    for p in sorted(UI_DIR.glob("*styles*.py")):
        parts.append(p.read_text(encoding="utf-8"))
    for p in sorted(UI_DIR.glob("*template*.py")):
        txt = p.read_text(encoding="utf-8")
        if "<style" in txt:
            parts.append(txt)
    return "\n".join(parts)


def _selector_exists(tok: str, css_corpus: str) -> bool:
    escaped = tok
    for ch, rep in (
        ("\\", "\\\\"), (":", "\\:"), ("/", "\\/"), ("[", "\\["), ("]", "\\]"),
        (".", "\\."), ("#", "\\#"), ("(", "\\("), (")", "\\)"), ("%", "\\%"), (",", "\\2c "),
    ):
        escaped = escaped.replace(ch, rep)
    return f".{escaped}" in css_corpus or f".{tok}" in css_corpus


def test_no_uncompiled_tailwind_utilities_in_ui_templates() -> None:
    css_corpus = _collect_css_corpus()
    missing: list[str] = []
    for py_file in sorted(UI_DIR.glob("*.py")):
        if py_file.name.startswith("test_") or "styles" in py_file.name:
            continue
        text = py_file.read_text(encoding="utf-8")
        for m in re.finditer(r'class=["\']([^"\']+)["\']', text):
            for tok in m.group(1).split():
                if not tok or any(c in tok for c in "+{}$'\"") or tok in _IGNORE_SEMANTIC:
                    continue
                if not _TW_UTILITY_RE.match(tok):
                    continue
                if not _selector_exists(tok, css_corpus):
                    missing.append(f"{py_file.name}:{tok}")
    assert missing == [], f"Uncompiled utility classes missing from ui.css: {sorted(set(missing))}"
