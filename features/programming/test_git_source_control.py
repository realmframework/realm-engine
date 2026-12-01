"""Tests for VS Code-style Source Control Git endpoints (stage, unstage, diff, discard, commit, sync)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from features.programming import router as prog_router


def _client(root: Path, cwd: Path, *, local_only: bool = False) -> TestClient:
    app = FastAPI()
    app.include_router(prog_router.build_router(lambda: root, lambda: "knowledge_base", lambda: cwd, lambda: local_only))
    return TestClient(app)


def _init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    for cmd in (["git", "init", "-b", "main"], ["git", "config", "user.email", "dev@realm.local"], ["git", "config", "user.name", "REALM Dev"]):
        subprocess.run(cmd, cwd=str(repo), check=True, capture_output=True)
    (repo / "README.md").write_text("# App\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "initial commit"], cwd=str(repo), check=True, capture_output=True)


def test_git_source_control_stage_unstage_diff_discard_commit_and_guards(tmp_path: Path) -> None:
    vault, repo, plain = tmp_path / "vault", tmp_path / "repo", tmp_path / "plain"
    plain.mkdir()
    assert _client(vault, plain).get("/api/programming/git").json()["git"]["is_repo"] is False

    _init_repo(repo)
    (repo / "README.md").write_text("# App\nLine 2\n", encoding="utf-8")
    (repo / "notes.js").write_text("const x = 1;\n", encoding="utf-8")
    client = _client(vault, repo, local_only=False)

    st = client.get("/api/programming/git").json()["git"]
    assert st["is_repo"] is True and st["branch"] == "main" and st["change_count"] == 2
    assert {c["path"] for c in st["unstaged"]} == {"README.md", "notes.js"} and st["staged"] == []

    # Diff on modified & untracked files (includes side-by-side before/after text)
    d_mod = client.get("/api/programming/git/diff", params={"path": "README.md"}).json()
    assert "+Line 2" in d_mod["diff"] and d_mod["left_text"] == "# App\n" and "Line 2" in d_mod["right_text"]
    assert d_mod["right_label"] == "Working Tree"
    d_new = client.get("/api/programming/git/diff", params={"path": "notes.js"}).json()
    assert "+const x = 1;" in d_new["diff"] and d_new["left_text"] == "" and "const x = 1;" in d_new["right_text"]

    # Stage single file, verify staged/unstaged split, commit ONLY staged file
    st2 = client.post("/api/programming/git/stage", json={"path": "README.md"}).json()["git"]
    assert [c["path"] for c in st2["staged"]] == ["README.md"]
    assert [c["path"] for c in st2["unstaged"]] == ["notes.js"]

    # Unstage & re-stage single file
    st3 = client.post("/api/programming/git/unstage", json={"path": "README.md"}).json()["git"]
    assert st3["staged"] == []
    client.post("/api/programming/git/stage", json={"path": "README.md"})
    c_res = client.post("/api/programming/commit", json={"message": "docs: add line 2", "approved": True, "stage_all": False})
    assert c_res.status_code == 200 and c_res.json()["git"]["change_count"] == 1
    assert c_res.json()["git"]["commits"][0]["subject"] == "docs: add line 2"

    # Commit files list, per-file side-by-side commit diff & discard untracked file
    sha = c_res.json()["commit"]["hash"]
    c_files = client.get(f"/api/programming/git/commit/{sha}/files").json()
    assert c_files["files"] == [{"status": "M", "path": "README.md"}]
    c_file_diff = client.get("/api/programming/git/diff", params={"commit": sha, "path": "README.md"}).json()
    assert c_file_diff["left_text"] == "# App\n" and "Line 2" in c_file_diff["right_text"] and c_file_diff["parent_hash"]
    c_diff = client.get("/api/programming/git/diff", params={"commit": sha}).json()
    assert "+Line 2" in c_diff["diff"]
    disc = client.post("/api/programming/git/discard", json={"path": "notes.js"})
    assert disc.status_code == 200 and disc.json()["git"]["clean"] is True and not (repo / "notes.js").exists()

    # Path traversal, option injection, and Local-Only Lock on remote sync
    assert client.post("/api/programming/git/stage", json={"path": "../outside.txt"}).status_code == 400
    assert client.post("/api/programming/git/stage", json={"path": "--all"}).status_code == 400
    locked = _client(vault, repo, local_only=True)
    assert locked.post("/api/programming/git/sync", json={"action": "push", "approved": True}).status_code == 403
