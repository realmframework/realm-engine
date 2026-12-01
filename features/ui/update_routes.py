"""Look up stable desktop releases on the official public feed after an explicit request."""

import asyncio
import json
import platform
import re
from collections.abc import Callable

import httpx
from fastapi import APIRouter

from core.contracts import WorkspaceConfig
from core.http_body import aiter_raw, identity_headers
from core.policy import load_admin_policy
from core.version import APP_VERSION

RELEASES_URL = "https://github.com/realmframework/realm-engine/releases"
LATEST_URL = "https://api.github.com/repos/realmframework/realm-engine/releases/latest"
_STABLE_TAG = re.compile(r"v((?:0|[1-9][0-9]{0,3})\.(?:0|[1-9][0-9]{0,3})\.(?:0|[1-9][0-9]{0,3}))")
_MAX_METADATA = 256 * 1024


def _version(value: str) -> tuple[int, ...]:
    return tuple(map(int, value.split(".")))


def _installer_platform() -> tuple[str, str, str] | None:
    system, arch = platform.system(), platform.machine().lower()
    if system == "Darwin" and arch in {"arm64", "x86_64"}:
        target = "apple-silicon" if arch == "arm64" else "intel"
        return f"macos-{target}.dmg", "macOS", platform.mac_ver()[0]
    if system == "Windows" and arch in {"amd64", "x86_64"}:
        return "windows-x64-setup.exe", "Windows", platform.version()
    return None


def _candidate(release: dict[str, object], tag: str) -> dict[str, str | int]:
    target, assets = _installer_platform(), release.get("assets")
    if release.get("immutable") is not True or target is None or not isinstance(assets, list):
        return {}
    suffix, system, current_os = target
    name = f"REALM-Engine-{tag[1:]}-{suffix}"
    url = f"{RELEASES_URL}/download/{tag}/{name}"
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}", current_os):
        return {}
    for asset in assets:
        if not isinstance(asset, dict) or asset.get("name") != name or asset.get("state") != "uploaded":
            continue
        label, digest, size = asset.get("label"), asset.get("digest"), asset.get("size")
        match = re.fullmatch(rf"{system} ([0-9]{{1,5}}\.[0-9]{{1,5}}\.[0-9]{{1,5}})\+", label or "") if isinstance(label, str) else None
        if (
            match is not None and _version(current_os + ".0" * (2 - current_os.count("."))) >= _version(match[1])
            and isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)
            and type(size) is int and size > 0 and asset.get("browser_download_url") == url
        ):
            return {"download_url": url, "size": size}
    return {}


def _release_status(release: object) -> dict[str, str | int]:
    if not isinstance(release, dict) or release.get("draft") is not False or release.get("prerelease") is not False or not release.get("published_at"):
        raise ValueError("Expected a published stable release")
    tag = release.get("tag_name")
    match = _STABLE_TAG.fullmatch(tag) if isinstance(tag, str) else None
    installed = _STABLE_TAG.fullmatch(f"v{APP_VERSION}")
    if match is None or installed is None:
        raise ValueError("Invalid stable version")
    if _version(match[1]) <= _version(installed[1]):
        return {"status": "current"}
    candidate = _candidate(release, match[0])
    return {
        "status": "available" if candidate else "release_only",
        "latest": match[1], "notes_url": f"{RELEASES_URL}/tag/{match[0]}", **candidate,
    }


async def _fetch_public_release() -> object:
    headers = identity_headers({"Accept": "application/vnd.github+json", "User-Agent": "REALM-Engine-Updates"})
    async with asyncio.timeout(8), httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
        async with client.stream("GET", LATEST_URL, headers=headers) as response:
            if response.status_code == 404:
                return None
            response.raise_for_status()
            body = bytearray()
            async for chunk in aiter_raw(response):
                if len(chunk) > _MAX_METADATA - len(body):
                    raise ValueError("Release metadata exceeded its size limit")
                body.extend(chunk)
            return json.loads(body)


def build_router(get_config: Callable[[], WorkspaceConfig]) -> APIRouter:
    router, admission = APIRouter(), asyncio.Lock()

    def locked() -> bool:
        return get_config().strict_local_only or load_admin_policy().enforce_local_only

    @router.post("/api/updates/check")
    async def check_updates() -> dict[str, str | int]:
        if locked():
            return {"status": "locked", "installed": APP_VERSION}
        if admission.locked():
            return {"status": "busy", "installed": APP_VERSION}
        async with admission:
            try:
                release = await _fetch_public_release()
                result = _release_status(release) if release is not None else {"status": "no_release"}
            except (OSError, ValueError, RecursionError, httpx.HTTPError, TimeoutError):
                result = {"status": "unavailable"}
        if locked():
            result = {"status": "locked"}
        return {"installed": APP_VERSION, **result}

    return router
