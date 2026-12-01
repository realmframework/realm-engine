"""Programming Studio orchestration: Git, Autonomy-gated presets, DECISIONS/ & Spec-to-Code."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from core import autonomy
from core import json_store as js
from core import programming_contracts as pc
from core import req_contracts as rc
from features.programming import decisions, git_diff, git_ops, runner


def prog_store_path(root: Path, area: str) -> Path:
    return js.area_store_path(area or "knowledge_base", "programming.json", root)


def load_state(root: Path, area: str) -> pc.ProgrammingState:
    path = prog_store_path(root, area)
    with js.store_lock(path):
        return js.load_model_json(path, pc.ProgrammingState, pc.ProgrammingState)


def _mutate_state(root: Path, area: str, fn: Callable[[pc.ProgrammingState], None]) -> pc.ProgrammingState:
    path = prog_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, pc.ProgrammingState, pc.ProgrammingState)
        fn(state)
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(state, path, pc.ProgrammingState)


def _load_area_specs(root: Path, area: str) -> list[dict[str, object]]:
    req_path = js.area_store_path(area or "knowledge_base", "requirements.json", root)
    if not req_path.is_file() or req_path.is_symlink():
        return []
    st = js.load_model_json(req_path, rc.RequirementsState, rc.RequirementsState)
    return [
        {
            "id": it.id, "title": it.title, "kind": it.kind, "priority": it.priority,
            "status": it.status, "statement": it.statement, "test_ref": it.test_ref,
            "acceptance_count": len(it.acceptance),
        }
        for it in st.items
        if it.status != "deprecated"
    ]


def get_overview(root: Path, area: str, cwd: Path) -> dict[str, object]:
    safe_area = area or "knowledge_base"
    state = load_state(root, safe_area)
    presets = runner.detect_presets(cwd)
    return {
        "area": safe_area, "cwd": str(cwd),
        "git": git_ops.git_overview(cwd),
        "presets": [p.model_dump() for p in presets],
        "runs": [r.model_dump() for r in state.runs],
        "decisions": [d.model_dump() for d in state.decisions],
        "specs": _load_area_specs(root, safe_area),
        "autonomy": autonomy.get_autonomy_overview(root),
    }


def run_preset(root: Path, area: str, cwd: Path, req: pc.RunPresetRequest) -> dict[str, object]:
    presets = runner.detect_presets(cwd)
    preset = next((p for p in presets if p.id == req.preset_id), None)
    if preset is None:
        raise KeyError(f"Runner preset not found: {req.preset_id}")
    gate = autonomy.evaluate_action(autonomy.load_autonomy_state(root), preset.tier, agent_id=req.agent_id, explicit_approval=req.approved)
    if gate["needs_approval"]:
        return {"needs_approval": True, "gate": gate, "preset": preset.model_dump()}
    record = runner.execute_preset(cwd, preset, approved_by_player=req.approved)
    _mutate_state(root, area, lambda st: setattr(st, "runs", [record, *st.runs][:40]))
    return {"needs_approval": False, "run": record.model_dump(), "overview": get_overview(root, area, cwd)}


def commit_changes(root: Path, area: str, cwd: Path, req: pc.GitCommitRequest) -> dict[str, object]:
    gate = autonomy.evaluate_action(autonomy.load_autonomy_state(root), "tier_3", agent_id=req.agent_id, explicit_approval=req.approved)
    if gate["needs_approval"]:
        return {"needs_approval": True, "gate": gate, "action": "git_commit"}
    res = git_ops.stage_and_commit(cwd, req.message, stage_all=req.stage_all)
    return {"needs_approval": False, "commit": res, "git": git_ops.git_overview(cwd), "overview": get_overview(root, area, cwd)}


def git_status(cwd: Path) -> dict[str, object]:
    return {"cwd": str(cwd), "git": git_ops.git_overview(cwd)}
def git_diff_view(cwd: Path, path: str = "", *, staged: bool = False, commit: str = "") -> dict[str, object]:
    return git_diff.git_file_compare(cwd, path, staged=staged, commit_hash=commit)
def git_commit_files(cwd: Path, commit: str) -> dict[str, object]:
    return {"commit": commit, "files": git_diff.git_commit_files(cwd, commit)}
def git_stage(cwd: Path, req: pc.GitPathRequest) -> dict[str, object]:
    git_ops.stage_paths(cwd, req.path, stage_all=req.all)
    return git_status(cwd)
def git_unstage(cwd: Path, req: pc.GitPathRequest) -> dict[str, object]:
    git_ops.unstage_paths(cwd, req.path, unstage_all=req.all)
    return git_status(cwd)
def git_discard(cwd: Path, req: pc.GitPathRequest) -> dict[str, object]:
    git_ops.discard_path(cwd, req.path)
    return git_status(cwd)
def git_sync(cwd: Path, req: pc.GitSyncRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    if strict_local_only:
        raise PermissionError("Git remote fetch/pull/push is blocked while Local-Only Lock is ON.")
    return {**git_ops.sync_remote(cwd, req.action), **git_status(cwd)}


def record_decision(root: Path, area: str, cwd: Path, req: pc.DecisionCreateRequest) -> dict[str, object]:
    created: list[pc.RealmDecision] = []
    _mutate_state(root, area, lambda st: created.append(decisions.create_or_supersede_decision(root, area, st, req)))
    return {"decision": created[0].model_dump(), "overview": get_overview(root, area, cwd)}


def build_spec_handoff(root: Path, area: str, req_id: str) -> dict[str, str]:
    safe_area = area or "knowledge_base"
    req_path = js.area_store_path(safe_area, "requirements.json", root)
    st = js.load_model_json(req_path, rc.RequirementsState, rc.RequirementsState)
    item = next((it for it in st.items if it.id == req_id.strip().upper()), None)
    if item is None:
        raise KeyError(f"Requirement not found: {req_id}")
    slug = item.id.lower().replace("-", "_")
    ac_lines = [f"- **{ac.scenario}:** Given {ac.given} · When {ac.when} · Then {ac.then}" for ac in item.acceptance] or ["- Add verifiable unit & integration assertions."]
    checklist = "\n".join([
        f"# Warrior Execution Brief — {item.id}: {item.title}",
        f"- **Priority:** {item.priority.upper()} · **Type:** {item.kind} · **Status:** {item.status}",
        f"- **Requirement:** {item.statement}",
        *(["- **Rationale:** " + item.rationale] if item.rationale else []),
        "", "## Acceptance Criteria", *ac_lines, "",
        "## Warrior Owes Back",
        "1. Implement minimal clean slice matching strict contracts.",
        f"2. Verify with test ref `{item.test_ref or f'test_{slug}'}` and run lint + typecheck + pytest.",
        "3. Record any architectural call in `DECISIONS/` (REALM v2.0 4-part format).",
    ])
    test_stub = "\n".join([
        f'"""Verification stub generated from {item.id}: {item.title}."""',
        "",
        f"def test_{slug}() -> None:",
        f'    """{item.statement[:100]}"""',
        *(f"    # Given {ac.given} | When {ac.when} | Then {ac.then}" for ac in item.acceptance),
        "    assert True  # Replace with real assertion",
    ])
    return {"req_id": item.id, "checklist_md": checklist, "test_stub_py": test_stub}
