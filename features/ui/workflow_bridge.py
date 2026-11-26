"""Workspace-scoped callbacks bridging Workflow Engine nodes to Library, Slides, Board & Impact."""

import asyncio
import re
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from core import model_routing
from core.agent_presets import AgentPersona
from core.ai_stream import StreamMessagesFn, require_local_policy
from core.contracts import KnowledgeChunk, SearchQuery, WorkspaceConfig
from core.db import atomic_write_bytes, atomic_write_text
from core.linked_vaults import is_linked_vault
from features.ui import folders, workspace


def _slug(raw: str, fallback: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-")[:52]
    return clean or fallback


def _stamp() -> str:
    return f"{datetime.now(UTC):%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"


def build_workflow_callbacks(
    cfg: WorkspaceConfig,
    get_index: Callable[[], list[KnowledgeChunk]],
    reindex: Callable[[Path], list[KnowledgeChunk]],
    hybrid_search: Callable[..., Sequence[object]],
    stream_messages: object,
    cloud_guard: Callable[..., object],
    export_deck_bytes: Callable[..., tuple[bytes, str, str, object]],
    add_tasks_from_text: Callable[[str, str, str, Path | None], int],
    log_workflow_impact: Callable[[str, Path | None, str, str, str], str],
    social_atomize: Callable[[str, str, str], str] | None = None,
    mcp_reviewed_tool: Callable[[str, str, dict[str, object], dict[str, object]], str] | None = None,
    mcp_target: Callable[[str], dict[str, object]] | None = None,
) -> dict[str, object]:
    area = cfg.knowledge_dir

    def _vault_search(query: str, top_k: int) -> str:
        chunks = get_index()
        if not chunks:
            return f"No indexed documents yet for query: {query}"
        hits = hybrid_search(SearchQuery(query=query, top_k=top_k, retrieval_mode="lexical"), chunks)
        parts: list[str] = []
        for h in hits:
            chunk = getattr(h, "chunk", h)
            title = str(getattr(chunk, "title", "") or getattr(chunk, "doc_id", "Document"))
            snippet = str(getattr(chunk, "content", "") or getattr(h, "snippet", ""))[:500]
            if snippet:
                parts.append(f"### {title}\n{snippet}")
        return "\n\n".join(parts) or f"No matching passages for: {query}"

    def _save_guide(title: str, markdown: str, subfolder: str) -> str:
        if not area or is_linked_vault(area, workspace.REPO_ROOT):
            return f"{_slug(title, 'workflow-note')}.md (skipped: read-safe vault)"
        target_root = workspace.resolve_safe_knowledge_dir(area)
        sub = _slug(subfolder, "workflows") if subfolder else "workflows"
        rel = f"{sub}/{_slug(title, 'note')}-{_stamp()}.md"
        dest = folders.contained_path(target_root, rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        body = markdown if markdown.lstrip().startswith("#") else f"# {title}\n\n{markdown}\n"
        atomic_write_text(dest, body)
        with workspace.STATE_LOCK:
            reindex(target_root)
        return rel

    def _generate_slides(title: str, markdown: str, fmt: str) -> str:
        out_fmt: Literal["pptx", "pdf"] = "pdf" if fmt == "pdf" else "pptx"
        raw, _mime, ext, _deck = export_deck_bytes(title, markdown, accent_hex=cfg.theme_accent, glow_hex=cfg.theme_glow, fmt=out_fmt)
        out_dir = (workspace.resolve_safe_knowledge_dir(area) / "exports") if area and not is_linked_vault(area, workspace.REPO_ROOT) else (workspace.REPO_ROOT / "exports")
        if out_dir.is_symlink():
            raise ValueError("Exports directory cannot be a symbolic link")
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = f"{_slug(title, 'slides')}-{_stamp()}{ext}"
        dest = out_dir / fname
        if dest.is_symlink():
            raise ValueError("Slide output path cannot be a symbolic link")
        atomic_write_bytes(dest, raw)
        return f"exports/{fname}"

    def _guard(provider: str, model: str, _text: str) -> None:
        require_local_policy(cfg, provider, model)

    return {
        "vault_search": _vault_search,
        "stream_messages": stream_messages,
        "cloud_guard": _guard,
        "decision_guard": cloud_guard,
        "extract_tasks": lambda txt, pid: add_tasks_from_text(area, txt, pid, workspace.REPO_ROOT),
        "generate_slides": _generate_slides,
        "save_guide": _save_guide,
        "log_impact": lambda what, eff, tag: log_workflow_impact(area, workspace.REPO_ROOT, what, eff, tag),
        **({"social_atomize": social_atomize} if social_atomize is not None else {}),
        **({"mcp_reviewed_tool": mcp_reviewed_tool, "mcp_target": mcp_target} if mcp_reviewed_tool is not None else {}),
    }


def build_a2a_llm_runner(
    get_config: Callable[[], WorkspaceConfig],
    stream_messages: StreamMessagesFn,
    cloud_guard: Callable[[str, str, str], None],
) -> Callable[[AgentPersona, str, str], str]:
    """Run a single grounded A2A specialist handoff through the configured local/cloud model."""
    def _run(agent: AgentPersona, system_prompt: str, user_brief: str) -> str:
        cfg = get_config()
        prov, model, key, _, _ = model_routing.resolve_agent_model(agent, cfg, None, None, None)
        require_local_policy(cfg, prov, model)
        cloud_guard(prov, model, system_prompt + user_brief)
        tcfg = workspace.build_tutor_config(prov, model, key, agent.temperature)
        async def _collect() -> str:
            chunks: list[str] = []
            async for ev in stream_messages(tcfg, [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_brief}]):
                txt = ev.get("text")
                if ev.get("type") == "delta" and isinstance(txt, str):
                    chunks.append(txt)
                elif ev.get("type") == "error":
                    raise RuntimeError(str(ev.get("detail") or "Model execution error"))
            return "".join(chunks).strip()
        return asyncio.run(_collect())
    return _run
