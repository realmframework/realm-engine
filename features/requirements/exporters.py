"""IEEE 29148 SRS Markdown, Gherkin .feature, Traceability CSV & Baseline Drift exporters."""

from __future__ import annotations

import csv
import io

from core.req_contracts import RequirementBaseline, RequirementsState
from core.spreadsheet import safe_cell


def _score_for(lint_report: dict[str, object], req_id: str) -> object:
    per = lint_report.get("per_item")
    if not isinstance(per, dict):
        return 100
    entry = per.get(req_id)
    return entry.get("score", 100) if isinstance(entry, dict) else 100


def build_srs_markdown(state: RequirementsState, area: str, lint_report: dict[str, object]) -> str:
    lines = [f"# Software Requirements Specification (SRS) — {area}", ""]
    if state.project_vision.strip():
        lines += ["## 1. Product Vision & Scope", state.project_vision.strip(), ""]
    lines += [
        "## 2. Requirements Summary",
        f"- **Total Requirements:** {len(state.items)} · **Average Hunter Quality Score:** {lint_report.get('avg_score', 100)}/100",
        "",
        "| ID | Title | Type | MoSCoW | Status | Quality | Test Ref |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for it in state.items:
        sc = _score_for(lint_report, it.id)
        lines.append(f"| {it.id} | {it.title} | {it.kind} | {it.priority.upper()} | {it.status} | {sc}/100 | {it.test_ref or '—'} |")
    for kind, heading in (("epic", "3. Epics"), ("functional", "4. Functional Requirements"), ("nfr", "5. Non-Functional Requirements (Quality)"), ("constraint", "6. Constraints")):
        subset = [it for it in state.items if it.kind == kind]
        if not subset:
            continue
        lines += ["", f"## {heading}"]
        for it in subset:
            lines += [
                "", f"### {it.id}: {it.title} (`{it.priority.upper()}` · `{it.status}`)",
                f"**Statement:** {it.statement}",
            ]
            if it.rationale:
                lines.append(f"**Rationale:** {it.rationale}")
            if it.stakeholder:
                lines.append(f"**Stakeholder:** {it.stakeholder}")
            if it.acceptance:
                lines.append("**Acceptance Criteria (Gherkin):**")
                for ac in it.acceptance:
                    lines.append(f"- *{ac.scenario}:* **Given** {ac.given} · **When** {ac.when} · **Then** {ac.then}")
            trace = [
                f"Parent: {it.parent_id}" if it.parent_id else "",
                f"Docs: {', '.join(it.linked_docs)}" if it.linked_docs else "",
                f"Tasks: {', '.join(it.linked_tasks)}" if it.linked_tasks else "",
                f"Verify: {it.test_ref}" if it.test_ref else "",
            ]
            if trace_str := " | ".join(p for p in trace if p):
                lines.append(f"**Traceability:** {trace_str}")
    return "\n".join(lines) + "\n"


def build_gherkin_feature(state: RequirementsState, area: str) -> str:
    lines = [f"Feature: {area} Requirements Acceptance Criteria", "  Generated from REALM Requirements Engineering Studio.", ""]
    count = 0
    for it in state.items:
        if it.status == "deprecated" or not it.acceptance:
            continue
        for ac in it.acceptance:
            count += 1
            lines += [
                f"  @{it.id} @{it.priority} @{it.kind}",
                f"  Scenario: {it.id} - {ac.scenario}",
                f"    Given {ac.given}",
                f"    When {ac.when}",
                f"    Then {ac.then}",
                "",
            ]
    if count == 0:
        lines.append("  # No Gherkin acceptance criteria defined yet.")
    return "\n".join(lines) + "\n"


def build_traceability_csv(state: RequirementsState, lint_report: dict[str, object]) -> str:
    buf = io.StringIO()
    cols = ["id", "title", "kind", "priority", "status", "quality_score", "parent_id", "stakeholder", "acceptance_count", "linked_docs", "linked_tasks", "test_ref"]
    writer = csv.DictWriter(buf, fieldnames=cols)
    writer.writeheader()
    for it in state.items:
        sc = _score_for(lint_report, it.id)
        values = {
            "id": it.id, "title": it.title, "kind": it.kind, "priority": it.priority,
            "status": it.status, "quality_score": sc, "parent_id": it.parent_id,
            "stakeholder": it.stakeholder, "acceptance_count": len(it.acceptance),
            "linked_docs": "; ".join(it.linked_docs), "linked_tasks": "; ".join(it.linked_tasks),
            "test_ref": it.test_ref,
        }
        writer.writerow({key: safe_cell(value) for key, value in values.items()})
    return buf.getvalue()


def compute_baseline_diff(state: RequirementsState, baseline: RequirementBaseline) -> dict[str, object]:
    base_map = {b.id: b for b in baseline.snapshot}
    cur_map = {it.id: it for it in state.items}
    added = [{"id": it.id, "title": it.title, "priority": it.priority} for it in state.items if it.id not in base_map]
    removed = [{"id": b.id, "title": b.title, "priority": b.priority} for b in baseline.snapshot if b.id not in cur_map]
    modified = [
        {"id": it.id, "title": it.title, "prev_status": base_map[it.id].status, "status": it.status, "prev_priority": base_map[it.id].priority, "priority": it.priority}
        for it in state.items
        if it.id in base_map and (it.title != base_map[it.id].title or it.statement != base_map[it.id].statement or it.priority != base_map[it.id].priority or it.status != base_map[it.id].status)
    ]
    return {
        "baseline_id": baseline.id, "label": baseline.label, "created_at": baseline.created_at,
        "added": added, "removed": removed, "modified": modified,
        "drift_count": len(added) + len(removed) + len(modified),
    }
