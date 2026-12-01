"""Top-down inventory for contained imports and indexing."""

import os
from collections.abc import Iterator
from pathlib import Path

from core.windows_contained_io import windows_directory_entries


def walk_folders(root: Path) -> Iterator[tuple[str, list[str], list[str]]]:
    if os.name != "nt":
        yield from os.walk(root, topdown=True, followlinks=False)
        return
    pending = [root]
    while pending:
        current = pending.pop()
        try:
            entries = list(windows_directory_entries(current))
        except (OSError, ValueError):
            continue
        folders = [name for name, is_dir in entries if is_dir]
        files = [name for name, is_dir in entries if not is_dir]
        yield str(current), folders, files
        pending.extend(current / name for name in reversed(folders))
