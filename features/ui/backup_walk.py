"""Contained, exclusion-aware workspace document collection for ZIP backup export."""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException

from core.contained_io import approved_directory, read_contained_file
from core.contained_walk import walk_folders
from core.credential_documents import is_credential_document
from core.file_types import EDITABLE_TEXT_EXTENSIONS, is_ignored_relpath
from features.ui import folders, selection
from features.ui.backup_archive import MAX_ARCHIVE_BYTES, MAX_FILE_BYTES, MAX_MEMBERS


def collect_workspace_files(target: Path, entries: dict[str, bytes], excluded: list[str]) -> None:
    """Walk target with OS-level containment, honoring excluded subfolders and secret filters."""
    safe_root = approved_directory(target)
    total = sum(map(len, entries.values()))
    for cur_str, dirs, files in walk_folders(safe_root):
        cur_path = Path(cur_str)
        rel_dir = cur_path.relative_to(safe_root)
        rel_pos = "" if rel_dir == Path(".") else rel_dir.as_posix()
        if rel_pos and (is_ignored_relpath(rel_dir) or selection.is_excluded(rel_pos, excluded)):
            dirs.clear()
            continue
        kept_dirs: list[str] = []
        for dname in sorted(dirs):
            child_rel = rel_dir / dname
            child_pos = f"{rel_pos}/{dname}" if rel_pos else dname
            if (cur_path / dname).is_symlink() or is_ignored_relpath(child_rel) or selection.is_excluded(child_pos, excluded):
                continue
            kept_dirs.append(dname)
        dirs[:] = kept_dirs
        if rel_pos:
            try:
                folders.contained_path(safe_root, rel_pos)
            except ValueError:
                dirs.clear()
                continue
            entries[rel_pos + "/"] = b""
            if len(entries) > MAX_MEMBERS:
                raise HTTPException(status_code=413, detail="Workspace exceeds the 64 MiB or 2,048-item backup limit.")
        for fname in sorted(files):
            rel_file = rel_dir / fname
            if (cur_path / fname).is_symlink() or is_ignored_relpath(rel_file) or rel_file.suffix.lower() not in EDITABLE_TEXT_EXTENSIONS:
                continue
            name = rel_file.as_posix()
            try:
                folders.contained_path(safe_root, name)
                raw = read_contained_file(safe_root, rel_file, MAX_FILE_BYTES)
            except ValueError as exc:
                if "read limit" in str(exc).lower():
                    raise HTTPException(status_code=413, detail="Backup is too large. Use a smaller workspace (15 MiB per file, 64 MiB total).") from exc
                continue
            except OSError:
                continue
            if is_credential_document(fname, raw.decode("utf-8", errors="replace")):
                continue
            entries[name] = raw
            total += len(raw)
            if total > MAX_ARCHIVE_BYTES or len(entries) > MAX_MEMBERS:
                raise HTTPException(status_code=413, detail="Workspace exceeds the 64 MiB or 2,048-item backup limit.")
