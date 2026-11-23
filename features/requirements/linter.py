"""Hunter deterministic IEEE 29148 / IREB ambiguity, testability & traceability linter."""

from __future__ import annotations

import re

from core.req_contracts import RequirementItem, RequirementsState

_VAGUE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (term, re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE))
    for term in (
        "fast", "quickly", "easy", "easily", "user-friendly", "intuitive", "seamless",
        "robust", "scalable", "flexible", "efficient", "approximately", "around",
        "etc", "and/or", "tbd", "tba", "maybe", "usually", "normally", "minimal",
        "sufficient", "appropriate", "adequate", "as soon as possible", "reasonable",
    )
)
_IMPERATIVE_RE = re.compile(r"\b(shall|must|will|when|if|while|where|given)\b", re.IGNORECASE)
_TOKEN_RE = re.compile(r"[a-z0-9]{4,}")


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower()))


def lint_requirement(item: RequirementItem) -> dict[str, object]:
    findings: list[dict[str, str]] = []
    score = 100
    if item.status == "deprecated":
        return {"id": item.id, "score": 100, "findings": []}

    vague_hits = [term for term, pat in _VAGUE_PATTERNS if pat.search(item.statement)]
    if vague_hits:
        score -= min(30, 14 + 4 * len(vague_hits))
        findings.append({
            "code": "ambiguous_terms", "severity": "high",
            "message": f"Replace vague non-testable terms ({', '.join(vague_hits[:5])}) with measurable thresholds.",
        })

    if item.kind != "epic" and not _IMPERATIVE_RE.search(item.statement):
        score -= 12
        findings.append({
            "code": "weak_imperative", "severity": "medium",
            "message": "Use explicit EARS/IEEE phrasing ('When ..., the system shall ...' or 'must').",
        })

    if len(item.statement) > 220 and (item.statement.lower().count(" and ") >= 2 or item.statement.count(";") >= 2):
        score -= 10
        findings.append({
            "code": "compound_req", "severity": "medium",
            "message": "Statement combines multiple obligations — split into smaller atomic REQ items.",
        })

    if item.kind != "epic" and not item.acceptance:
        sev = "high" if (item.priority == "must" or item.status in {"approved", "implemented", "verified"}) else "medium"
        score -= 22 if sev == "high" else 12
        findings.append({
            "code": "missing_acceptance", "severity": sev,
            "message": "Add at least one testable Gherkin Given / When / Then acceptance criterion.",
        })

    if not item.rationale.strip():
        score -= 8
        findings.append({
            "code": "missing_rationale", "severity": "low",
            "message": "Document rationale ('why') so future reviewers understand business value.",
        })

    if item.status in {"approved", "implemented", "verified"} and item.kind != "epic":
        if not item.test_ref.strip():
            score -= 12
            findings.append({
                "code": "missing_test_ref", "severity": "medium",
                "message": "Link a verification test case or checklist reference before sign-off.",
            })
        if not item.linked_tasks:
            score -= 8
            findings.append({
                "code": "unlinked_task", "severity": "low",
                "message": "Push or link a Work Board task for full bidirectional traceability.",
            })

    return {"id": item.id, "score": max(0, score), "findings": findings}


def lint_catalog(state: RequirementsState) -> dict[str, object]:
    active = [it for it in state.items if it.status != "deprecated"]
    per_item: dict[str, dict[str, object]] = {it.id: lint_requirement(it) for it in state.items}

    # Detect potential duplicate / overlapping requirements
    tok_map = {it.id: _tokens(f"{it.title} {it.statement}") for it in active}
    for i, a in enumerate(active):
        ta = tok_map[a.id]
        if len(ta) < 4:
            continue
        for b in active[i + 1:]:
            tb = tok_map[b.id]
            union = ta | tb
            if union and (len(ta & tb) / len(union)) >= 0.65:
                for src, other in ((a.id, b.id), (b.id, a.id)):
                    entry = per_item[src]
                    fnds = entry["findings"]
                    if isinstance(fnds, list):
                        fnds.append({
                            "code": "possible_duplicate", "severity": "medium",
                            "message": f"High overlap with {other} — verify whether these should be merged.",
                        })
                    entry["score"] = max(0, int(str(entry["score"])) - 10)

    scores = [int(str(per_item[it.id]["score"])) for it in active]
    all_findings: list[dict[str, str]] = []
    for it in active:
        raw_f = per_item[it.id]["findings"]
        if isinstance(raw_f, list):
            for f in raw_f:
                if isinstance(f, dict):
                    all_findings.append({"req_id": it.id, "title": it.title, **{str(k): str(v) for k, v in f.items()}})
    return {
        "avg_score": round(sum(scores) / len(scores)) if scores else 100,
        "total_issues": len(all_findings),
        "high_issues": sum(1 for f in all_findings if f.get("severity") == "high"),
        "findings": all_findings[:120],
        "per_item": per_item,
    }
