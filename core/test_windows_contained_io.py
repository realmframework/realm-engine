"""The pathname is opened component-wise and checked before it can be used."""

import os
import subprocess
from pathlib import Path, PureWindowsPath
from typing import Any

import pytest

from core import windows_contained_io as win


def test_windows_components_require_local_drive_and_plain_names() -> None:
    assert win.windows_components(PureWindowsPath(r"C:\Vault"), PureWindowsPath(r"notes\guide.md")) == (
        "C:\\", ("Vault", "notes", "guide.md")
    )
    for invalid in (r"other.md:stream", r"..\guide.md", r"COM1.txt"):
        with pytest.raises(ValueError):
            win.windows_components(PureWindowsPath(r"C:\Vault"), PureWindowsPath(invalid))


def test_windows_reparse_dir_is_rejected_before_child_open(monkeypatch: pytest.MonkeyPatch) -> None:
    visited: list[tuple[str, int | None]] = []
    closed: list[int] = []

    def open_component(_api: tuple[Any, ...], name: str, parent: int | None, _access: int) -> int:
        visited.append((name, parent))
        return len(visited)

    def attributes(handle: int, _mode: int, ptr: Any, _size: int) -> int:
        ptr._obj[0] = 0x410 if handle == 2 else 0x10
        return 1

    monkeypatch.setattr(win, "_open_component", open_component)
    monkeypatch.setattr(win, "_native", lambda: (None, None, attributes, lambda _: 1, closed.append, lambda _: 3))
    with pytest.raises(ValueError, match="Reparse points"):
        with win.open_windows_path(PureWindowsPath(r"C:\Vault"), PureWindowsPath("guide.md"), directory=False):
            pytest.fail("A reparse directory was returned as contained.")
    assert visited == [("\\??\\C:\\", None), ("Vault", 1)]
    assert closed == [2, 1]


def test_local_windows_walk_and_read_from_the_same_selected_root(tmp_path: Path) -> None:
    from core.contained_io import approved_directory, read_contained_file
    from core.contained_walk import walk_folders

    root = approved_directory(tmp_path)
    (root / "docs").mkdir()
    (root / "docs" / "guide.md").write_bytes(b"# Guide")
    assert list(walk_folders(root))[-1][2] == ["guide.md"]
    assert read_contained_file(root, Path("docs/guide.md"), 64) == b"# Guide"


@pytest.mark.skipif(os.name != "nt", reason="Requires native Windows junctions and file handles")
def test_native_junction_is_excluded_from_selection_walk_and_read(tmp_path: Path) -> None:
    from core.contained_io import approved_directory, read_contained_file
    from core.contained_walk import walk_folders

    tmp_path = tmp_path.resolve()
    root, outside = tmp_path / "vault", tmp_path / "unselected"
    root.mkdir()
    outside.mkdir()
    (root / "guide.md").write_bytes(b"# Selected")
    (outside / "guide.md").write_bytes(b"# Unselected")
    junction = root / "junction"
    subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(outside)], check=True, capture_output=True)
    try:
        assert approved_directory(root) == root
        assert list(walk_folders(root)) == [(str(root), [], ["guide.md"])]
        assert read_contained_file(root, Path("guide.md"), 64) == b"# Selected"
        with pytest.raises(ValueError, match="Reparse points"):
            approved_directory(junction)
        with pytest.raises(ValueError, match="Reparse points"):
            read_contained_file(root, Path("junction/guide.md"), 64)
    finally:
        junction.rmdir()
