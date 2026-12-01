"""Bounded ZIP encoding and validation; never use extract/extractall on user archives."""

import io
import stat
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath

from fastapi import HTTPException

from core.archive_limits import check_zip_member_count
from core.browser_contracts import BrowserPilotState
from core.file_types import EDITABLE_TEXT_EXTENSIONS, is_ignored_relpath
from core.impact_contracts import FocusState, ImpactLedgerState
from core.programming_contracts import ProgrammingState
from core.req_contracts import RequirementsState
from core.routine_contracts import RoutinesState
from core.seo_contracts import SeoStudioState
from core.social_contracts import SocialStudioState
from core.work_contracts import WorkBoardState
from core.workflow_contracts import WorkflowState
from core.workspace_rules import is_workspace_instruction_path

MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_FILE_BYTES = 15 * 1024 * 1024
MAX_MEMBERS = 2048
AREA_SIDECAR_MODELS = {
    "work_board.json": WorkBoardState,
    "impact_ledger.json": ImpactLedgerState,
    "focus_engine.json": FocusState,
    "workflows.json": WorkflowState,
    "routines.json": RoutinesState,
    "requirements.json": RequirementsState,
    "seo_studio.json": SeoStudioState,
    "programming.json": ProgrammingState,
    "browser_pilot.json": BrowserPilotState,
    "social_studio.json": SocialStudioState,
}
BACKUP_STORE_FILES = frozenset({"workspace.json", "chats.json", *AREA_SIDECAR_MODELS})


def is_backup_meta_member(name: str) -> bool:
    parts = name.split("/")
    if len(parts) < 2 or parts[0] != "realm_meta":
        return False
    if parts in (
        ["realm_meta", "modules.json"], ["realm_meta", "autonomy.json"],
        ["realm_meta", "agent_voice.json"], ["realm_meta", "memory", "person_card.json"],
    ):
        return True
    if len(parts) == 3 and parts[1] in {"memory", "agents"} and parts[2].endswith(".md"):
        return True
    return len(parts) == 4 and parts[1] == "skills" and parts[3] == "SKILL.md"


def is_backup_doc_path(name: str) -> bool:
    return not name.endswith("/") and name not in BACKUP_STORE_FILES and not name.startswith("realm_meta/") and Path(name).suffix.lower() in EDITABLE_TEXT_EXTENSIONS and not is_ignored_relpath(Path(name))


def is_restorable_guide(name: str) -> bool:
    return is_backup_doc_path(name) and not is_workspace_instruction_path(Path(name))


def member_path(name: str) -> PurePosixPath:
    parts = name.rstrip("/").split("/")
    if not name or any(p in {"", ".", ".."} or p.startswith(".") for p in parts) or any(c in name for c in "\\:\x00") or any(ord(c) < 32 for c in name):
        raise ValueError("Backup contains an unsafe path")
    path = PurePosixPath(*parts)
    if path.is_absolute():
        raise ValueError("Backup paths must be relative")
    return path


def bounded_bytes(path: Path, limit: int = MAX_FILE_BYTES) -> bytes:
    if path.is_symlink():
        raise ValueError("Backup files cannot be symbolic links")
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise HTTPException(status_code=413, detail="Backup is too large. Use a smaller workspace (15 MiB per file, 64 MiB total).")
    return raw


def preflight_archive(raw: bytes) -> None:
    """Bound central-directory work before ZipFile allocates a record for every member."""
    try:
        check_zip_member_count(raw, MAX_MEMBERS)
    except OverflowError as exc:
        raise HTTPException(status_code=413, detail="Backup contains too many items (maximum 2,048).") from exc


def read_archive(raw: bytes) -> dict[str, bytes]:
    if len(raw) > MAX_ARCHIVE_BYTES:
        raise HTTPException(status_code=413, detail="Backup ZIP must be 64 MiB or smaller.")
    preflight_archive(raw)
    entries: dict[str, bytes] = {}
    seen: set[str] = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if len(archive.infolist()) > MAX_MEMBERS:
            raise HTTPException(status_code=413, detail="Backup contains too many items (maximum 2,048).")
        total = 0
        for info in archive.infolist():
            path = member_path(info.orig_filename)
            key = unicodedata.normalize("NFC", str(path)).casefold()
            if key in seen or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG, stat.S_IFDIR):
                raise ValueError("Backup contains duplicate paths or special files")
            seen.add(key)
            total += info.file_size
            if info.file_size > MAX_FILE_BYTES or total > MAX_ARCHIVE_BYTES:
                raise HTTPException(status_code=413, detail="Expanded backup exceeds the 15 MiB/file or 64 MiB total limit.")
            if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise ValueError("Use an unencrypted, standard ZIP backup")
            if info.is_dir():
                entries[str(path) + "/"] = b""
                continue
            if str(path) in BACKUP_STORE_FILES or is_backup_meta_member(str(path)) or is_backup_doc_path(str(path)):
                with archive.open(info) as handle:
                    content = handle.read(MAX_FILE_BYTES + 1)
                if len(content) != info.file_size or len(content) > MAX_FILE_BYTES:
                    raise ValueError("Backup member size is invalid")
                content.decode("utf-8")
                entries[str(path)] = content
    if not entries:
        raise ValueError("No Markdown guides, settings or chats found in this backup")
    return entries


def make_archive(entries: dict[str, bytes]) -> bytes:
    if len(entries) > MAX_MEMBERS or any(len(raw) > MAX_FILE_BYTES for raw in entries.values()) or sum(map(len, entries.values())) > MAX_ARCHIVE_BYTES:
        raise HTTPException(status_code=413, detail="Workspace is too large for one backup (15 MiB/file, 64 MiB total, 2,048 items).")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in entries.items():
            member_path(name)
            archive.writestr(name, raw)
    if output.tell() > MAX_ARCHIVE_BYTES:
        raise HTTPException(status_code=413, detail="Compressed backup exceeds 64 MiB.")
    return output.getvalue()
