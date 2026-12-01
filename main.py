"""Local web server and optional Chromium desktop app window launcher."""

import argparse
import importlib
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn

from core import secrets
from core.desktop_access import prepare_browser_handoff, protect_desktop
from core.desktop_listener import reserve_listener, wait_for_owned_server
from core.runtime import data_root, instance_lock, seed_starter_vault
from core.version import APP_VERSION


def find_app_browser() -> str | None:
    """Find Chrome, Brave or Edge without requiring a desktop wrapper dependency."""
    candidates: list[Path] = []
    if sys.platform == "darwin":
        candidates.extend(d / f"{a}.app/Contents/MacOS/{b}" for d in (Path("/Applications"), Path.home() / "Applications") for a, b in (("Google Chrome", "Google Chrome"), ("Brave Browser", "Brave Browser"), ("Microsoft Edge", "Microsoft Edge")))
    elif sys.platform == "win32":
        for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if d := os.environ.get(var):
                candidates.extend(Path(d) / p for p in ("Google/Chrome/Application/chrome.exe", "BraveSoftware/Brave-Browser/Application/brave.exe", "Microsoft/Edge/Application/msedge.exe"))
    candidates.extend(Path(exe) for name in ("google-chrome", "chromium", "chromium-browser", "brave-browser", "microsoft-edge", "chrome", "msedge", "brave") if (exe := shutil.which(name)))
    return next((str(path) for path in candidates if path.is_file()), None)


def open_desktop_window(url: str) -> bool:
    if browser := find_app_browser():
        profile = data_root() / ".browser_app_profile"
        if not profile.is_symlink():
            try:
                profile.mkdir(parents=True, exist_ok=True, mode=0o700)
                subprocess.Popen([browser, f"--user-data-dir={profile.resolve()}", f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except OSError:
                pass
    return webbrowser.open(url, new=1)


def run_local_server(host: str, port: int) -> None:
    """Serve local admin mode behind per-launch owner authentication unless explicitly opted out."""
    if os.environ.get("REALM_ALLOW_UNAUTHENTICATED_LOCAL", "").strip() == "1":
        uvicorn.run("features.ui.app:app", host=host, port=port, proxy_headers=False)
        return
    with reserve_listener(port, host) as listener:
        bound_port = int(listener.getsockname()[1])
        protected, owner_url, _ = protect_desktop(importlib.import_module("features.ui.app").app, bound_port)
        print(f"REALM Engine local server listening. Open via owner link: {owner_url}")
        uvicorn.Server(uvicorn.Config(protected, host=host, port=bound_port, timeout_graceful_shutdown=3, proxy_headers=False, access_log=False)).run(sockets=[listener.dup()])


def run_desktop(host: str, port: int) -> None:
    with instance_lock(data_root()) as owned, reserve_listener(port) as listener:
        if not owned:
            raise RuntimeError("REALM Engine is already running for this data folder.")
        bound_port = listener.getsockname()[1]
        app, owner_url, _ = protect_desktop(importlib.import_module("features.ui.app").app, bound_port)
        url, handoff = prepare_browser_handoff(owner_url)
        server = uvicorn.Server(uvicorn.Config(app, host=host, port=bound_port, timeout_graceful_shutdown=3, proxy_headers=False, access_log=False))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [listener.dup()]}, name="realm-web-server", daemon=True)
        worker.start()
        try:
            wait_for_owned_server(server, worker)
            open_desktop_window(url)
            print("REALM Engine started. Press Ctrl+C here to stop the server.")
            while worker.is_alive():
                time.sleep(0.2)
        except KeyboardInterrupt:
            pass
        finally:
            server.should_exit = True
            worker.join(timeout=5)
            if handoff is not None:
                handoff.cleanup()


def build_indexes(root: Path, area_names: list[str], embed_provider: str = "none") -> int:
    from core.db import load_chunks, save_chunks
    from core.linked_vaults import cache_index_for_dir
    from features.ingestion.embedder import hydrate_embeddings
    from features.ingestion.service import ingest_directory
    from features.ui import areas
    targets, total_chunks = area_names or [a.name for a in areas.list_areas(root) if (root / a.name).is_dir()], 0
    for name in targets:
        target = areas.area_path(name, root, create=False)
        cache = cache_index_for_dir(target, root)
        if cache.is_symlink():
            raise ValueError(f"Area index cannot be a symbolic link: {cache}")
        cached = load_chunks(cache) if cache.is_file() else []
        chunks = hydrate_embeddings(ingest_directory(target, read_only=target.resolve().parent != root.resolve()), cached, embed_missing=embed_provider != "none", provider=embed_provider)
        save_chunks(chunks, cache)
        total_chunks += len(chunks)
    return total_chunks
def main(argv: list[str] | None = None) -> None:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    secrets.load_dotenv_files()
    if raw_argv and raw_argv[0] in {"ask", "mcp"}:
        from core.cli_commands import dispatch_cli_subcommand
        dispatch_cli_subcommand(raw_argv, data_root)
        return
    parser = argparse.ArgumentParser(description="REALM Engine")
    parser.add_argument("--version", action="version", version=f"REALM Engine {APP_VERSION}")
    parser.add_argument("--desktop", action="store_true", help="Open a tabless Chrome/Brave/Edge app window, with browser fallback")
    parser.add_argument("--public", action="store_true", help="Serve the stateless read-only public API mode (REALM_MODE=public)")
    parser.add_argument("--build-index", action="store_true", help="Pre-build index.json for vaults and exit")
    parser.add_argument("--embed-provider", default="none", choices=("none", "ollama", "openai", "mistral", "gemini"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    public_mode = args.public or os.environ.get("REALM_MODE", "").strip().lower() == "public"
    if args.desktop and (public_mode or args.host not in {"127.0.0.1", "localhost"}):
        parser.error("Desktop mode uses the local loopback interface and cannot combine with --public")
    if args.public:
        os.environ["REALM_MODE"] = "public"
    if args.data_dir:
        os.environ["REALM_DATA_DIR"] = str(args.data_dir.expanduser().resolve())
        secrets.load_dotenv_files()
    directory = data_root()
    directory.mkdir(parents=True, exist_ok=True)
    if args.build_index:
        raw = [a.strip() for a in os.environ.get("REALM_PUBLIC_AREAS", "").split(",") if a.strip()]
        count = build_indexes(directory, raw, embed_provider=args.embed_provider)
        print(f"Indexed {count} chunks under {directory}")
        return
    if not public_mode:
        seed_starter_vault(directory)
        if args.host not in {"127.0.0.1", "localhost", "::1"} and os.environ.get("REALM_ALLOW_NON_LOOPBACK", "").strip() != "1":
            parser.error("Refusing non-loopback local admin bind without REALM_ALLOW_NON_LOOPBACK=1; use 127.0.0.1 or --public.")
    if args.desktop:
        run_desktop(args.host, args.port)
    elif public_mode:
        uvicorn.run("features.ui.app:app", host=args.host, port=args.port, proxy_headers=False)
    else:
        run_local_server(args.host, args.port)


if __name__ == "__main__":
    main()
