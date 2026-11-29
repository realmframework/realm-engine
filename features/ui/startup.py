"""Repair legacy placeholder topics, run vault file watcher, and tick scheduled local workflows."""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI

from core import secrets
from core.contracts import WorkspaceConfig
from core.file_watcher import join_vault_watcher, start_vault_watcher
from core.local_ai_os import reap_stale_sidecar
from core.local_ai_sidecar import shutdown_sidecar
from core.logging_config import configure_logging
from features.ui import areas, workspace


def load_local_config() -> WorkspaceConfig:
    secrets.load_dotenv_files()
    config = workspace.load_workspace_config()
    # Profiles saved before agent themes used one global accent and glow.
    colors = (config.theme_accent.upper(), config.theme_glow.upper())
    if "sync_agent_palette" not in config.model_fields_set and colors != ("#4BB8E8", "#6366F1"):
        config.sync_agent_palette = False
    return config


def area_lifespan(
    repair: Callable[[Path], None],
    on_disk_change: Callable[[dict[str, list[str]]], None] | None = None,
    get_config: Callable[[], object] | None = None,
    workflow_tick: Callable[[], Awaitable[object]] | None = None,
    shutdown_callbacks: tuple[Callable[[], None], ...] = (),
    maintenance_tick: Callable[[], Awaitable[object]] | None = None,
) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        reap_stale_sidecar(workspace.REPO_ROOT)
        with workspace.STATE_LOCK:
            workspace.REPO_ROOT.mkdir(parents=True, exist_ok=True)
            active = workspace.load_workspace_config().knowledge_dir
            for area in areas.list_areas(workspace.REPO_ROOT, active):
                if area.linked:
                    continue
                directory = areas.area_path(area.name, workspace.REPO_ROOT)
                repair(directory)

        def _active_dirs() -> dict[str, Path]:
            with workspace.STATE_LOCK:
                cfg = get_config() if get_config is not None else workspace.load_workspace_config()
                active_list = getattr(cfg, "active_dirs", [])
                resolved: dict[str, Path] = {}
                for name in active_list:
                    try:
                        resolved[str(name)] = areas.area_path(str(name), workspace.REPO_ROOT)
                    except ValueError:
                        continue
                return resolved

        stop_event = start_vault_watcher(_active_dirs, on_disk_change or (lambda _c: None))
        async def _sched_loop(tick: Callable[[], Awaitable[object]], delay: int) -> None:
            await asyncio.sleep(delay)
            while True:
                with suppress(Exception):
                    await tick()
                await asyncio.sleep(60)

        tasks = [
            asyncio.create_task(_sched_loop(tick, delay))
            for tick, delay in ((workflow_tick, 60), (maintenance_tick, 2)) if tick is not None
        ]
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            join_vault_watcher(stop_event, timeout=2.0)
            with suppress(Exception):
                shutdown_sidecar()
            for callback in shutdown_callbacks:
                with suppress(Exception):
                    callback()

    return lifespan
