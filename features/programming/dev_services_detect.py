"""Auto-discovery for workspace Dev Services (Docker Compose, package.json & Python)."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

from core.dev_services_contracts import DevServiceDef

_SKIP_DIRS = frozenset({".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".next", ".nuxt", "target", ".turbo", "coverage"})
_COMPOSE_NAMES = ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")
_NPM_PRIORITY = ("dev", "start", "serve", "preview", "dev:ui", "dev:web", "dev:client", "dev:api", "dev:server", "watch", "storybook", "db:up", "db:start", "db:migrate", "db:seed", "build")
_DB_PORTS = frozenset({3306, 5432, 5433, 6379, 27017, 9200, 5672, 1433, 1521})
_PORT_RE = re.compile(r"""["']?(?:(?:127\.0\.0\.1|0\.0\.0\.0|localhost):)?(\d{2,5}):(\d{2,5})["']?""")
_MAC_DOCKER = "/Applications/Docker.app/Contents/Resources/bin/docker"
_SERVICE_NAME = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.:-]{0,79}")
_TERMINAL_FOLDER = re.compile(r"[\w. -]{1,80}")


def docker_compose_prefix() -> list[str]:
    docker = shutil.which("docker") or (_MAC_DOCKER if sys.platform == "darwin" and Path(_MAC_DOCKER).is_file() else None)
    if docker:
        return [docker, "compose"]
    if dc := shutil.which("docker-compose"):
        return [dc]
    return ["docker", "compose"]


def docker_available() -> bool:
    return bool(shutil.which("docker") or shutil.which("docker-compose") or (sys.platform == "darwin" and Path(_MAC_DOCKER).is_file()))


def _slug_id(prefix: str, cwd_rel: str, name: str) -> str:
    raw = f"{cwd_rel}:{name}".lower()
    clean = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")[:48]
    return f"{prefix}_{clean}_{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:6]}"


def parse_compose_services(path: Path) -> list[tuple[str, str]]:
    """Lightweight stdlib parser extracting (service_name, preview_url) under top-level services:."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[:600]
    except OSError:
        return []
    in_services, svc_indent, current, out, ports = False, -1, "", [], {}
    for raw in lines:
        stripped = raw.split("#", 1)[0].rstrip()
        if not stripped.strip():
            continue
        indent = len(stripped) - len(stripped.lstrip(" "))
        key_txt = stripped.strip()
        if indent == 0:
            in_services, svc_indent, current = (key_txt == "services:"), -1, ""
            continue
        if not in_services:
            continue
        if svc_indent < 0 and key_txt.endswith(":") and not key_txt.startswith("-"):
            svc_indent = indent
        if indent == svc_indent and key_txt.endswith(":") and not key_txt.startswith("-"):
            if (name := key_txt[:-1].strip().strip("\"'")) and _SERVICE_NAME.fullmatch(name) and name not in out:
                out.append(name)
                current = name
        elif current and indent > svc_indent and (m := _PORT_RE.search(key_txt)):
            hp = int(m.group(1))
            if current not in ports and 80 <= hp <= 65535 and hp not in _DB_PORTS:
                ports[current] = f"http://localhost:{hp}"
    return [(n, ports.get(n, "")) for n in out[:8]]


def _scan_dirs(cwd: Path) -> list[tuple[Path, str]]:
    found: list[tuple[Path, str]] = [(cwd, "")]
    try:
        for ch in sorted(cwd.iterdir(), key=lambda p: p.name.lower()):
            if ch.is_dir() and not ch.is_symlink() and _TERMINAL_FOLDER.fullmatch(ch.name) and ch.name not in _SKIP_DIRS and not ch.name.startswith((".", "-")):
                found.append((ch, ch.name))
    except OSError:
        pass
    return found[:18]


def _detect_pkg_mgr(folder: Path) -> str:
    for fname, pm in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"), ("bun.lockb", "bun"), ("bun.lock", "bun")):
        if (folder / fname).is_file():
            return pm
    return "npm"


def _infer_npm_url(body: str, name: str) -> str:
    low = body.lower()
    if "vite" in low:
        return "http://localhost:5173"
    if any(k in low for k in ("next ", "react-scripts", "nuxt", "remix", "astro")) or (name in {"dev", "start", "serve"} and "3000" in low):
        return "http://localhost:3000"
    return "http://localhost:4200" if "ng serve" in low else ""


def detect_workspace_services(cwd: Path) -> list[DevServiceDef]:
    if not cwd.is_dir():
        return []
    services, dc_cmd = [], docker_compose_prefix()
    for folder, rel in _scan_dirs(cwd):
        loc = f" ({rel}/)" if rel else ""
        for cname in _COMPOSE_NAMES:
            cf = folder / cname
            if not (cf.is_file() and not cf.is_symlink()):
                continue
            services.append(DevServiceDef(id=_slug_id("dc_all", rel, cname), name=f"Docker Compose · Stack{loc}", kind="docker", cwd_rel=rel, command=[*dc_cmd, "-f", cname, "up", "-d"], stop_command=[*dc_cmd, "-f", cname, "down"], display=f"docker compose -f {cname} up -d", source="detected", detached=True, compose_file=cname))
            for svc_name, svc_url in parse_compose_services(cf):
                services.append(DevServiceDef(id=_slug_id("dc_svc", rel, svc_name), name=f"Docker · {svc_name}{loc}", kind="docker", cwd_rel=rel, command=[*dc_cmd, "-f", cname, "up", "-d", svc_name], stop_command=[*dc_cmd, "-f", cname, "stop", svc_name], display=f"docker compose -f {cname} up -d {svc_name}", url=svc_url, source="detected", detached=True, compose_file=cname, compose_service=svc_name))
            break
        pkg = folder / "package.json"
        if pkg.is_file() and not pkg.is_symlink():
            try:
                package = json.loads(pkg.read_text(encoding="utf-8"))
                scripts = package.get("scripts", {}) if isinstance(package, dict) else {}
            except (OSError, ValueError):
                scripts = {}
            if isinstance(scripts, dict):
                scripts = {name: body for name, body in scripts.items() if _SERVICE_NAME.fullmatch(name)}
                pm = _detect_pkg_mgr(folder)
                ordered = [k for k in _NPM_PRIORITY if k in scripts] + [k for k in scripts if k not in _NPM_PRIORITY and any(w in k.lower() for w in ("dev", "start", "serve", "ui", "web", "api", "db", "docker"))]
                for sname in list(dict.fromkeys(ordered))[:8]:
                    cmd = [pm, "run", sname] if pm in {"npm", "bun"} else [pm, sname]
                    services.append(DevServiceDef(id=_slug_id("npm", rel, sname), name=f"{pm} {sname}{loc}", kind="npm", cwd_rel=rel, command=cmd, display=" ".join(cmd), url=_infer_npm_url(str(scripts.get(sname) or ""), sname), source="detected"))
        if (folder / "manage.py").is_file() and not (folder / "manage.py").is_symlink():
            py = shutil.which("python3") or sys.executable
            services.append(DevServiceDef(id=_slug_id("py", rel, "django"), name=f"Django Server{loc}", kind="python", cwd_rel=rel, command=[py, "manage.py", "runserver"], display="python manage.py runserver", url="http://127.0.0.1:8000", source="detected"))
    return services[:28]
