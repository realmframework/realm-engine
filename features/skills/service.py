"""Business logic for file-first SKILL.md authoring, templates & progressive-disclosure testing."""

from __future__ import annotations

from pathlib import Path

from core import skills_store as store
from core.agentic_contracts import SkillSpec, SkillUpsertRequest
from core.realm_classes import normalize_realm_class

SKILL_TEMPLATES: tuple[dict[str, object], ...] = (
    {
        "slug": "architecture-review",
        "name": "Architecture Review",
        "description": "Audit system specs for modularity, failure modes, security boundaries & trade-offs.",
        "triggers": ["architecture review", "design review", "trade-offs", "adr"],
        "realm_classes": ["mage", "warrior"],
        "body": (
            "# Architecture Review Protocol\n"
            "1. Summarize the proposed architecture in 3 crisp bullets.\n"
            "2. List top failure modes, security boundaries, and coupling risks.\n"
            "3. Propose concrete, minimal simplifications with explicit trade-offs."
        ),
    },
    {
        "slug": "meeting-distiller",
        "name": "Meeting & Note Distiller",
        "description": "Extract decisions, open risks, and owners from messy notes into clean bullets.",
        "triggers": ["distill meeting", "meeting notes", "action items", "recap"],
        "realm_classes": ["cleric", "bard"],
        "body": (
            "# Meeting Distiller\n"
            "1. Group outcomes under **Decisions**, **Next Actions (Owner + Due)**, and **Open Risks**.\n"
            "2. Flag any item suitable for long-term MEMORY.md with `Decision:` or `Remember:`.\n"
            "3. Keep total output scannable in under 30 seconds."
        ),
    },
    {
        "slug": "evidence-audit",
        "name": "Evidence & Claim Audit",
        "description": "Verify claims strictly against vault citations and flag unsupported assumptions.",
        "triggers": ["audit claims", "fact check", "verify evidence", "contradictions"],
        "realm_classes": ["hunter"],
        "body": (
            "# Evidence Audit\n"
            "1. Separate verified facts (with exact file citations) from unverified assumptions.\n"
            "2. Highlight contradictions across documents explicitly.\n"
            "3. Recommend the smallest concrete follow-up check needed to close each gap."
        ),
    },
)


def _clean_list(items: list[str], cap: int) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in items:
        item = str(raw or "").replace("\r", " ").replace("\n", " ").strip()
        low = item.lower()
        if item and low not in seen:
            seen.add(low)
            out.append(item[:80])
            if len(out) >= cap:
                break
    return out


def get_skills_overview(root: Path) -> dict[str, object]:
    skills = store.list_skills(root)
    return {
        "skills": [s.model_dump() for s in skills],
        "templates": list(SKILL_TEMPLATES),
        "count": len(skills),
        "enabled_count": sum(1 for s in skills if s.enabled),
    }


def save_skill(root: Path, payload: SkillUpsertRequest) -> dict[str, object]:
    slug = store.slugify_skill(payload.slug or payload.name)
    if not slug:
        raise ValueError("Provide a valid skill name or slug (2-48 lowercase letters, digits, hyphens, or underscores)")
    classes = [c for c in (normalize_realm_class(x) for x in payload.realm_classes) if c]
    spec = SkillSpec(
        slug=slug,
        name=payload.name.strip()[:80],
        description=payload.description.strip()[:240],
        triggers=_clean_list(payload.triggers, 20),
        realm_classes=list(dict.fromkeys(classes))[:6],
        required_modules=_clean_list(payload.required_modules, 12),
        allowed_tools=_clean_list(payload.allowed_tools, 24),
        enabled=payload.enabled,
        body=payload.body.strip()[:20_000],
    )
    saved = store.write_skill(root, spec)
    return {"skill": saved.model_dump(), "overview": get_skills_overview(root)}


def toggle_skill(root: Path, slug: str, enabled: bool) -> dict[str, object]:
    clean = store.slugify_skill(slug)
    existing = next((s for s in store.list_skills(root) if s.slug == clean), None)
    if existing is None:
        raise KeyError(f"Skill not found: {slug}")
    saved = store.write_skill(root, existing.model_copy(update={"enabled": enabled}))
    return {"skill": saved.model_dump(), "overview": get_skills_overview(root)}


def remove_skill(root: Path, slug: str) -> dict[str, object]:
    if not store.delete_skill(root, slug):
        raise KeyError(f"Skill not found: {slug}")
    return get_skills_overview(root)


def test_skill_match(root: Path, query: str, realm_class: str = "") -> dict[str, object]:
    eligible, triggered = store.match_skills(root, query=query, realm_class=realm_class)
    prompt = store.build_skills_prompt_block(root, query=query, realm_class=realm_class)
    return {
        "eligible_slugs": [s.slug for s in eligible],
        "triggered_slugs": [s.slug for s in triggered],
        "prompt_preview": prompt,
        "estimated_tokens": (len(prompt) + 3) // 4 if prompt else 0,
    }
