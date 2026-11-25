"""Cross-platform managed background Dev Services runner with live logs & localhost URL sniffer."""

from __future__ import annotations

import atexit
import os
import re
import signal
import subprocess
import sys
import threading
from collections import deque
from contextlib import suppress
from pathlib import Path
from typing import Any

from core import json_store as js
from core import subprocess_utils
from core.dev_services_contracts import DevServiceActionRequest, DevServiceDef
from features.programming import dev_services_detect as detect
from features.programming import dev_services_store as store

_LOCK, _RUNS = threading.RLock(), {}  # type: ignore[var-annotated]
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_URL_RE = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\]):\d{2,5}(?:/[^\s\"'<>)\]]*)?")


def _key(cwd: Path, sid: str) -> str:
    try:
        return f"{cwd.resolve()}::{sid}"
    except OSError:
        return f"{cwd}::{sid}"
resolve_service_cwd = store.resolve_service_cwd
def _terminate_tree(proc: subprocess.Popen[str] | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=4, check=False, **subprocess_utils.hidden_popen_kwargs())
        else:
            with suppress(OSError):
                os.killpg(proc.pid, signal.SIGTERM)
            proc.terminate()
        proc.wait(timeout=3.0)
    except Exception:
        with suppress(Exception):
            if sys.platform != "win32":
                os.killpg(proc.pid, signal.SIGKILL)
            proc.kill()
def _reader_loop(entry: dict[str, Any], proc: subprocess.Popen[str]) -> None:
    if proc.stdout is not None:
        for raw in proc.stdout:
            if clean := _ANSI_RE.sub("", raw).rstrip("\r\n"):
                with _LOCK:
                    entry["logs"].append(clean)
                    if m := _URL_RE.search(clean):
                        entry["detected_url"] = m.group(0).replace("0.0.0.0", "127.0.0.1").rstrip(".,;:")
    code = proc.wait()
    with _LOCK:
        entry["exit_code"] = code
        entry["status"] = ("running" if code == 0 else "error") if entry.get("detached") else ("stopped" if (entry.get("stopping") or code == 0) else "error")
def _find_service(cwd: Path, req: DevServiceActionRequest) -> DevServiceDef:
    for item in (*detect.detect_workspace_services(cwd), *store.load_custom_services(cwd)):
        if item.id == req.service_id:
            return item
    if req.command:
        return DevServiceDef(id=req.service_id, name=req.name or req.service_id, kind=req.kind, cwd_rel=req.cwd_rel, command=req.command, stop_command=req.stop_command, display=" ".join(req.command), url=req.url, source="custom", detached=req.detached, compose_file=req.compose_file, compose_service=req.compose_service)
    raise KeyError(f"Service not found: {req.service_id}")
def start_service(cwd: Path, req: DevServiceActionRequest) -> dict[str, object]:
    svc = _find_service(cwd, req)
    target, k = resolve_service_cwd(cwd, svc.cwd_rel), _key(cwd, svc.id)
    with _LOCK:
        if (prev := _RUNS.get(k)) and isinstance((p := prev.get("proc")), subprocess.Popen) and p.poll() is None:
            return get_logs(cwd, svc.id)
        entry: dict[str, Any] = {"id": svc.id, "name": svc.name, "cwd_key": str(cwd.resolve()), "proc": None, "pid": 0, "status": "starting" if svc.detached else "running", "exit_code": None, "stopping": False, "detached": svc.detached, "detected_url": svc.url, "started_at": js.utc_now(), "logs": deque([f"$ {svc.display}  (in {target})"], maxlen=350)}
        _RUNS[k] = entry
    try:
        proc = subprocess.Popen(subprocess_utils.resolve_command_argv(svc.command), cwd=str(target), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1, shell=False, start_new_session=(sys.platform != "win32"), creationflags=subprocess_utils.win_creationflags())
    except OSError as exc:
        with _LOCK:
            entry.update({"status": "error", "exit_code": 127})
            entry["logs"].append(f"Could not launch: {exc}")
        return get_logs(cwd, svc.id)
    with _LOCK:
        entry.update({"proc": proc, "pid": proc.pid})
    t = threading.Thread(target=_reader_loop, args=(entry, proc), daemon=True)
    t.start()
    if svc.detached:
        t.join(timeout=8.0)
    return get_logs(cwd, svc.id)
def stop_service(cwd: Path, req: DevServiceActionRequest) -> dict[str, object]:
    svc = _find_service(cwd, req)
    target, k = resolve_service_cwd(cwd, svc.cwd_rel), _key(cwd, svc.id)
    with _LOCK:
        entry = _RUNS.setdefault(k, {"id": svc.id, "name": svc.name, "cwd_key": str(cwd.resolve()), "proc": None, "pid": 0, "status": "stopped", "exit_code": 0, "stopping": True, "detached": svc.detached, "detected_url": svc.url, "logs": deque(maxlen=350)})
        entry["stopping"], proc = True, entry.get("proc")
    if svc.stop_command:
        entry["logs"].append(f"$ {' '.join(svc.stop_command)}")
        try:
            res = subprocess_utils.run_utf8(svc.stop_command, cwd=target, timeout=25.0)
            entry["logs"].extend(t for ln in ((res.stdout or "") + "\n" + (res.stderr or "")).splitlines() if (t := _ANSI_RE.sub("", ln).strip()))
            with _LOCK:
                entry.update({"status": "stopped" if res.returncode == 0 else "error", "exit_code": res.returncode})
        except Exception as exc:
            with _LOCK:
                entry.update({"status": "error"})
                entry["logs"].append(f"Stop failed: {exc}")
    else:
        _terminate_tree(proc)
        with _LOCK:
            entry.update({"status": "stopped", "pid": 0})
            entry["logs"].append("[Stopped by user]")
    return get_logs(cwd, svc.id)
def restart_service(cwd: Path, req: DevServiceActionRequest) -> dict[str, object]:
    stop_service(cwd, req)
    return start_service(cwd, req)
def get_logs(cwd: Path, service_id: str) -> dict[str, object]:
    with _LOCK:
        if not (entry := _RUNS.get(_key(cwd, service_id))):
            return {"service_id": service_id, "status": "stopped", "pid": 0, "exit_code": None, "detected_url": "", "lines": []}
        return {"service_id": service_id, "status": str(entry["status"]), "pid": int(entry.get("pid") or 0), "exit_code": entry.get("exit_code"), "detected_url": str(entry.get("detected_url") or ""), "lines": list(entry["logs"])}
def stop_all_services(cwd: Path | None = None) -> int:
    cwd_key, stopped = (str(cwd.resolve()) if cwd is not None else ""), 0
    with _LOCK:
        targets = [e for e in _RUNS.values() if not cwd_key or e.get("cwd_key") == cwd_key]
    for entry in targets:
        if isinstance((proc := entry.get("proc")), subprocess.Popen) and proc.poll() is None:
            entry["stopping"] = True
            _terminate_tree(proc)
            entry.update({"status": "stopped", "pid": 0})
            stopped += 1
    return stopped
atexit.register(stop_all_services)
def list_services_overview(cwd: Path) -> dict[str, object]:
    all_defs = [*detect.detect_workspace_services(cwd), *store.load_custom_services(cwd)]
    docker_map, items, running_cnt = store.probe_docker_running(cwd, all_defs), [], 0
    for svc in all_defs:
        with _LOCK:
            entry = _RUNS.get(_key(cwd, svc.id))
        status, pid = (str(entry["status"]) if entry else "stopped"), (int(entry.get("pid") or 0) if entry else 0)
        det_url, exit_code, log_cnt = str((entry.get("detected_url") if entry else "") or svc.url), (entry.get("exit_code") if entry else None), (len(entry["logs"]) if entry else 0)
        if svc.kind == "docker" and svc.compose_file:
            dc_run = docker_map.get((svc.cwd_rel, svc.compose_file), set())
            if (svc.compose_service and svc.compose_service in dc_run) or (not svc.compose_service and dc_run):
                status = "running"
            elif status == "running" and (svc.cwd_rel, svc.compose_file) in docker_map:
                status = "stopped"
        running_cnt += 1 if status == "running" else 0
        items.append({**svc.model_dump(), "status": status, "pid": pid, "detected_url": det_url, "exit_code": exit_code, "log_count": log_cnt})
    return {"cwd": str(cwd), "docker_available": detect.docker_available(), "running_count": running_cnt, "services": items}
