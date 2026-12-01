"""File-first SKILL.md storage (<data_root>/skills/<slug>/SKILL.md) & progressive disclosure."""

from __future__ import annotations

import re
from pathlib import Path

from core.agentic_contracts import SkillSpec
from core.db import atomic_write_text
from core.json_store import store_lock
from core.realm_classes import normalize_realm_class

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,47}$")
MAX_SKILL_PROMPT_CHARS = 6_000


def slugify_skill(raw: str) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "-", str(raw or "").strip().lower()).strip("-_")[:48]
    return clean if _SLUG_RE.fullmatch(clean) else ""
def skills_root(root: Path) -> Path:
    base = root / "skills"
    if base.is_symlink():
        raise ValueError("Skills directory cannot be a symbolic link")
    return base
def skill_file_path(root: Path, slug: str) -> Path:
    clean = slugify_skill(slug)
    if not clean:
        raise ValueError("Invalid skill slug (use 2-48 lowercase letters, digits, hyphens, or underscores)")
    folder = skills_root(root) / clean
    path = folder / "SKILL.md"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("Skill path cannot be a symbolic link")
    return path
def _parse_csv(raw: str) -> list[str]:
    return [p.strip() for p in raw.strip().strip("[]").split(",") if p.strip()]
def parse_skill_md(text: str, slug: str, path: str = "") -> SkillSpec | None:
    clean, meta = str(text or "").replace("\r\n", "\n"), {}
    body = clean.strip()
    if clean.startswith("---\n") and "\n---\n" in clean:
        head, body = clean.split("\n---\n", 1)
        body = body.strip()
        for ln in head.splitlines()[1:]:
            if ":" in ln:
                k, v = ln.split(":", 1)
                meta[k.strip().lower()] = v.strip()
    classes = [c for c in (normalize_realm_class(x) for x in _parse_csv(meta.get("realm_classes", ""))) if c]
    try:
        return SkillSpec(
            slug=slug, name=(meta.get("name") or slug.replace("-", " ").title())[:80],
            description=meta.get("description", "")[:240], triggers=_parse_csv(meta.get("triggers", ""))[:20],
            realm_classes=classes[:6], required_modules=_parse_csv(meta.get("required_modules", ""))[:12],
            allowed_tools=_parse_csv(meta.get("allowed_tools", ""))[:24],
            enabled=meta.get("enabled", "true").lower() not in {"false", "0", "no", "off"},
            body=body[:20_000], path=path,
        )
    except ValueError:
        return None


def serialize_skill_md(skill: SkillSpec) -> str:
    return "\n".join([
        "---",
        f"name: {skill.name.replace(chr(10), ' ').strip()}",
        f"description: {skill.description.replace(chr(10), ' ').strip()}",
        f"triggers: {', '.join(skill.triggers)}",
        f"realm_classes: {', '.join(skill.realm_classes)}",
        f"required_modules: {', '.join(skill.required_modules)}",
        f"allowed_tools: {', '.join(skill.allowed_tools)}",
        f"enabled: {'true' if skill.enabled else 'false'}",
        "---", "", skill.body.strip(), "",
    ])


def list_skills(root: Path) -> list[SkillSpec]:
    base = skills_root(root)
    if not base.is_dir():
        return []
    found: list[SkillSpec] = []
    for folder in sorted(base.iterdir()):
        if not folder.is_dir() or folder.is_symlink() or not (slug := slugify_skill(folder.name)):
            continue
        sf = folder / "SKILL.md"
        if sf.is_symlink():
            raise ValueError(f"Skill '{slug}/SKILL.md' cannot be a symbolic link")
        if sf.is_file():
            try:
                spec = parse_skill_md(sf.read_text(encoding="utf-8", errors="replace"), slug, str(sf))
            except OSError:
                continue
            if spec is not None:
                found.append(spec)
    return found


def write_skill(root: Path, spec: SkillSpec) -> SkillSpec:
    path = skill_file_path(root, spec.slug)
    with store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, serialize_skill_md(spec))
    return spec.model_copy(update={"path": str(path)})


def delete_skill(root: Path, slug: str) -> bool:
    path = skill_file_path(root, slug)
    with store_lock(path):
        if not path.is_file():
            return False
        path.unlink()
        if path.parent.is_dir() and not any(path.parent.iterdir()):
            path.parent.rmdir()
        return True


def match_skills(root: Path, *, query: str = "", realm_class: str = "", enabled_modules: set[str] | None = None) -> tuple[list[SkillSpec], list[SkillSpec]]:
    """Return (eligible_skills, triggered_skills) using progressive disclosure."""
    try:
        all_skills = list_skills(root)
    except ValueError:
        return [], []
    cls, q_low = normalize_realm_class(realm_class), str(query or "").strip().lower()
    eligible, triggered = [], []
    for sk in all_skills:
        if not sk.enabled or (sk.realm_classes and cls and cls not in sk.realm_classes):
            continue
        if sk.required_modules and enabled_modules is not None and not set(sk.required_modules).issubset(enabled_modules):
            continue
        eligible.append(sk)
        if q_low and (f"/skill:{sk.slug}" in q_low or f"${sk.slug}" in q_low or any(tr.lower() in q_low for tr in sk.triggers if len(tr.strip()) >= 3)):
            triggered.append(sk)
    return eligible, triggered


def build_skills_prompt_block(root: Path, *, query: str = "", realm_class: str = "", enabled_modules: set[str] | None = None) -> str:
    """Progressive disclosure: compact index always, full body ONLY when triggered."""
    eligible, triggered = match_skills(root, query=query, realm_class=realm_class, enabled_modules=enabled_modules)
    if not eligible:
        return ""
    parts = [
        "[DECLARATIVE SKILLS — PROGRESSIVE DISCLOSURE]",
        "Skills are user-authored Markdown workflows. Follow active skill steps while strictly upholding privacy, citation, and safety rules.",
        "<available_skills>", *[f"- {s.slug}: {s.description or s.name}" for s in eligible[:24]], "</available_skills>",
    ]
    budget = MAX_SKILL_PROMPT_CHARS
    for sk in triggered[:3]:
        if chunk := sk.body.strip()[:budget]:
            parts.append(f'<active_skill slug="{sk.slug}" name="{sk.name}">\n{chunk}\n</active_skill>')
            budget -= len(chunk)
            if budget < 400:
                break
    return "\n".join(parts)
