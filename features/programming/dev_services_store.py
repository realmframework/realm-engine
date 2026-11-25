"""Custom workspace Dev Services JSON store (0600) & fast Docker Compose status probe."""

from __future__ import annotations

import json
import os
import shlex
import sys
from pathlib import Path

from core import json_store as js
from core import runtime, subprocess_utils
from core.dev_services_contracts import DevServiceCreateRequest, DevServiceDef
from features.programming import dev_services_detect as detect


def probe_docker_running(cwd: Path, services: list[DevServiceDef]) -> dict[tuple[str, str], set[str]]:
    """Return {(cwd_rel, compose_file): {running_service_names}} via fast docker compose ps."""
    if not detect.docker_available():
        return {}
    targets = list({(s.cwd_rel, s.compose_file) for s in services if s.kind == "docker" and s.compose_file})
    out: dict[tuple[str, str], set[str]] = {}
    dc_cmd = detect.docker_compose_prefix()
    for rel, cf in targets[:4]:
        folder = (cwd / rel) if rel else cwd
        if not folder.is_dir():
            continue
        try:
            res = subprocess_utils.run_utf8([*dc_cmd, "-f", cf, "ps", "--format", "json"], cwd=folder, timeout=2.2)
            if res.returncode != 0 or not (res.stdout or "").strip():
                continue
            raw = res.stdout.strip()
            items = json.loads(raw) if raw.startswith("[") else [json.loads(ln) for ln in raw.splitlines() if ln.strip().startswith("{")]
            running = {
                svc for item in (items if isinstance(items, list) else [])
                if isinstance(item, dict) and str(item.get("State") or "").lower() in {"running", "healthy", "restarting"}
                and (svc := str(item.get("Service") or item.get("Name") or "").strip())
            }
            out[(rel, cf)] = running
        except Exception:
            continue
    return out


def resolve_service_cwd(workspace_cwd: Path, cwd_rel: str) -> Path:
    base, rel = workspace_cwd.resolve(), cwd_rel.strip().strip("/")
    if not rel:
        return base
    if ".." in Path(rel).parts:
        raise ValueError("Service folder must stay inside the active workspace.")
    target = (base / rel).resolve()
    if (target != base and base not in target.parents) or not target.is_dir():
        raise ValueError(f"Service folder unavailable or outside workspace: {rel}")
    return target


def _custom_path(root: Path | None = None) -> Path:
    return (root or runtime.data_root()) / "dev_services.json"


def _ws_key(cwd: Path) -> str:
    try:
        return str(cwd.resolve())
    except OSError:
        return str(cwd)


def load_custom_services(cwd: Path, root: Path | None = None) -> list[DevServiceDef]:
    path = _custom_path(root)
    if path.is_symlink():
        return []
    with js.store_lock(path):
        try:
            raw = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (OSError, ValueError):
            raw = {}
        entries = raw.get(_ws_key(cwd), []) if isinstance(raw, dict) else []
        return [DevServiceDef.model_validate(e) for e in entries if isinstance(e, dict)]


def save_custom_service(cwd: Path, req: DevServiceCreateRequest, root: Path | None = None) -> list[DevServiceDef]:
    argv = shlex.split(req.command_text.strip())
    stop_argv = shlex.split(req.stop_command_text.strip()) if req.stop_command_text.strip() else []
    if not argv:
        raise ValueError("Provide a valid command to run.")
    item = DevServiceDef(
        id=req.id.strip() or js.new_id("svc"), name=req.name.strip(), kind=req.kind,
        cwd_rel=req.cwd_rel.strip().strip("/"), command=argv, stop_command=stop_argv,
        display=req.command_text.strip()[:400], url=req.url.strip(), source="custom", detached=req.detached,
    )
    path = _custom_path(root)
    if path.is_symlink():
        raise ValueError("Dev services store cannot be a symbolic link.")
    with js.store_lock(path):
        raw = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        data: dict[str, list[dict[str, object]]] = raw if isinstance(raw, dict) else {}
        key = _ws_key(cwd)
        cur = [e for e in data.get(key, []) if isinstance(e, dict) and e.get("id") != item.id]
        cur.append(item.model_dump())
        data[key] = cur[:30]
        path.parent.mkdir(parents=True, exist_ok=True)
        js.atomic_write_text(path, json.dumps(data, indent=2))
        if sys.platform != "win32":
            os.chmod(path, 0o600)
        return [DevServiceDef.model_validate(e) for e in data[key]]


def delete_custom_service(cwd: Path, service_id: str, root: Path | None = None) -> list[DevServiceDef]:
    path = _custom_path(root)
    if path.is_symlink():
        raise ValueError("Dev services store cannot be a symbolic link.")
    with js.store_lock(path):
        raw = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        data: dict[str, list[dict[str, object]]] = raw if isinstance(raw, dict) else {}
        key = _ws_key(cwd)
        cur = [e for e in data.get(key, []) if isinstance(e, dict)]
        nxt = [e for e in cur if e.get("id") != service_id]
        if len(nxt) == len(cur):
            raise KeyError(f"Service not found: {service_id}")
        data[key] = nxt
        js.atomic_write_text(path, json.dumps(data, indent=2))
        return [DevServiceDef.model_validate(e) for e in nxt]
