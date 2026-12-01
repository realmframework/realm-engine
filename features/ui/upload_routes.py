"""Convert untrusted uploads outside the workspace write lock."""

import re
from collections.abc import Callable
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pypdf.errors import PdfReadError

from core import contracts
from core.credential_documents import is_credential_document
from core.db import atomic_write_text
from core.file_types import CODE_EXTENSIONS, is_ignored_relpath
from core.linked_vaults import is_linked_vault
from features.ui import folders, guide_edit_routes, upload_guard, workspace

_BAD_SEG_RE = re.compile(r"[^\w .-]+", re.UNICODE)


def _safe_rel_folder(rel_path: str) -> str:
    parts = [p for p in rel_path.replace("\\", "/").split("/")[:-1] if p and p not in {".", ".."}]
    return "/".join(seg for seg in (re.sub(r"\s+", " ", _BAD_SEG_RE.sub("_", p)).strip(" ._-")[:64] for p in parts) if seg and not seg.startswith("."))


def build_router(
    config: Callable[[], contracts.WorkspaceConfig],
    reindex: Callable[[Path], list[contracts.KnowledgeChunk]],
    convert: Callable[[str, bytes, list[str] | None], str],
    inspect: Callable[[str, str], dict[str, object]],
    slug: Callable[[str, str], str],
) -> APIRouter:
    router = APIRouter()

    @router.post("/api/upload")
    async def upload(request: Request) -> dict[str, object]:
        files, tags, anonymize, subfolder, save_area, rel_paths, skip_unsupported = await upload_guard.read_upload(request, workspace.decode_json_upload)
        if not files:
            raise HTTPException(status_code=400, detail="No files provided")

        def _apply() -> dict[str, object]:
            with workspace.STATE_LOCK:
                active = config()
                workspace.require_area(request, active)
                area = active.knowledge_dir if save_area is None else save_area
                if not isinstance(area, str) or area not in active.active_dirs:
                    raise HTTPException(status_code=400, detail="Save to one of the selected areas")
                if is_linked_vault(area, workspace.REPO_ROOT):
                    raise HTTPException(status_code=403, detail="Linked folders are read-safe — upload files into a managed workspace instead.")
                target = workspace.resolve_safe_knowledge_dir(area, create=True)
            total, skipped, titles, uploaded = 0, 0, [], []
            prepared: list[tuple[str, str, str, str, str, str]] = []
            prepared_chars = 0
            do_anon = active.anonymize_uploads if anonymize is None else bool(anonymize)
            for idx, (filename, raw) in enumerate(files):
                rel = rel_paths[idx] if idx < len(rel_paths) else ""
                base_name = Path(filename.replace("\\", "/")).name if skip_unsupported else filename
                if skip_unsupported and (not base_name or base_name.startswith(".") or "__MACOSX" in rel.split("/") or (rel and is_ignored_relpath(Path(rel.replace("\\", "/"))))):
                    skipped += 1
                    continue
                try:
                    stem, ext = workspace.validate_upload_filename(base_name)
                    is_code = ext in CODE_EXTENSIONS
                    anon_stem = slug(base_name, stem) if do_anon else stem
                    text = raw.decode("utf-8", errors="replace") if is_code else convert(base_name, raw, workspace.auto_tags_for_filename(base_name, tags))
                    if is_code and is_credential_document(base_name, text):
                        raise ValueError("Credential files cannot be imported.")
                    report = contracts.AnonymizationReport.model_validate(inspect(text, base_name)) if do_anon else None
                    final_text = report.scrubbed_text if report else text
                    prepared_chars += len(final_text)
                    if prepared_chars > upload_guard.MAX_BATCH_BYTES:
                        raise HTTPException(status_code=413, detail="Converted documents exceed the import limit.")
                    prepared.append((rel or base_name, _safe_rel_folder(rel) if rel else "", stem, anon_stem, ext, final_text))
                    total += report.total_redacted if report else 0
                except (ValueError, BadZipFile, ParseError, PdfReadError, EOFError, KeyError) as exc:
                    if not skip_unsupported:
                        raise HTTPException(status_code=400, detail="Unable to index this document") from exc
                    skipped += 1
            if not prepared:
                raise HTTPException(status_code=400, detail="No supported documents found in this folder")
            with workspace.STATE_LOCK:
                latest = config()
                if latest != active:
                    raise HTTPException(status_code=409, detail="Workspace settings changed during import. Retry the upload.")
                if workspace.resolve_safe_knowledge_dir(area, create=False) != target:
                    raise HTTPException(status_code=409, detail="Workspace path changed during import. Retry the upload.")
                try:
                    destination = folders.resolve_subfolder(target, subfolder, create=True)
                except (ValueError, TypeError, OSError) as exc:
                    raise HTTPException(status_code=400, detail="Invalid subfolder path") from exc
                for name, rel_sub, stem, anon_stem, ext, final_text in prepared:
                    is_code = ext in CODE_EXTENSIONS
                    try:
                        item_dest = folders.resolve_subfolder(destination, rel_sub, create=True) if rel_sub else destination
                        out_path = (item_dest / f"{anon_stem}{ext}") if is_code else (guide_edit_routes._unique_md_path(item_dest, anon_stem) if (do_anon and anon_stem != stem) else (item_dest / f"{anon_stem}.md"))
                        atomic_write_text(out_path, final_text)
                    except (ValueError, OSError) as exc:
                        if not skip_unsupported:
                            raise HTTPException(status_code=400, detail="Unable to save this document") from exc
                        skipped += 1
                        continue
                    uploaded.append(name)
                    titles.append(out_path.name if is_code else final_text.partition("\n")[0].lstrip("# ") or stem)
                if not uploaded:
                    raise HTTPException(status_code=400, detail="No supported documents found in this folder")
                return {**workspace.build_workspace_payload(latest, reindex(target)), "uploaded_files": uploaded, "uploaded_titles": titles, "redacted_count": total, "skipped_files": skipped}

        return await run_in_threadpool(_apply)

    return router
