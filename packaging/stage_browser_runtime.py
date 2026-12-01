"""Stage the exact reviewed Electron distribution for a native build."""

from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import platform
import stat
import struct
import subprocess
import sys
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
FUSE_SENTINEL = b"dL7pKGdnNz796PbbjQWNKmHXBZaB9tsX"
# Named indices from Electron's version-one fuse wire.
FUSE_SETTINGS = {0: b"0", 2: b"0", 3: b"0", 5: b"1", 7: b"0"}


def download(url: str, archive: Path, sha256: str, size: int) -> None:
    digest = hashlib.sha256()
    total = 0
    with urlopen(url, timeout=30) as response, archive.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            total += len(chunk)
            if total > size:
                raise ValueError("Browser runtime download exceeds its pinned size.")
            digest.update(chunk)
            output.write(chunk)
    if total != size or digest.hexdigest() != sha256:
        raise ValueError("Browser runtime does not match the pinned size and SHA-256.")


def unpack(archive: Path, directory: Path) -> None:
    if sys.platform == "darwin":
        subprocess.run(["/usr/bin/ditto", "-x", "-k", str(archive), str(directory)], check=True)
        return
    directory.mkdir()
    with ZipFile(archive) as source:
        for entry in source.infolist():
            path = PurePosixPath(entry.filename)
            if path.is_absolute() or ".." in path.parts or "\\" in entry.filename or ":" in entry.filename:
                raise ValueError("Unexpected path in runtime archive.")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError("Unexpected symlink in runtime archive.")
            target = Path(source.extract(entry, directory))
            if sys.platform != "win32" and (mode := (entry.external_attr >> 16) & 0o777):
                target.chmod(mode)


def write_application(archive: Path) -> None:
    """Write Electron's pickle-framed ASAR with three trusted local files."""
    base = ROOT / "features/browser_pilot"
    modules = {name: (base / name).read_bytes() for name in ("electron_main.cjs", "electron_policy.cjs")}
    modules["package.json"] = b'{"name":"realm-browser-pilot","main":"electron_main.cjs"}'
    index, offset = {}, 0
    for name, payload in modules.items():
        index[name] = {"size": len(payload), "offset": str(offset)}
        offset += len(payload)
    encoded = json.dumps({"files": index}, separators=(",", ":")).encode("utf-8")
    header_payload = struct.pack("<I", len(encoded)) + encoded + bytes(-len(encoded) % 4)
    header = struct.pack("<I", len(header_payload)) + header_payload
    with archive.open("xb") as output:
        output.write(struct.pack("<II", 4, len(header)) + header)
        for payload in modules.values():
            output.write(payload)


def configure_fuses(executable: Path) -> None:
    with executable.open("r+b") as handle, mmap.mmap(handle.fileno(), 0) as contents:
        start = contents.find(FUSE_SENTINEL)
        if start < 0 or contents.find(FUSE_SENTINEL, start + 1) >= 0:
            raise ValueError("Expected exactly one Electron fuse wire in this architecture.")
        start += len(FUSE_SENTINEL)
        version, length = contents[start:start + 2]
        if version != 1 or length < 8 or start + 2 + length > len(contents):
            raise ValueError("Unexpected Electron fuse wire format.")
        for index, value in FUSE_SETTINGS.items():
            position = start + 2 + index
            if contents[position:position + 1] not in {b"0", b"1"}:
                raise ValueError("Required Electron security fuse is unavailable.")
            contents[position:position + 1] = value
        contents.flush()


def reviewed_asset() -> tuple[str, str, str, str, int]:
    manifest = json.loads((ROOT / "features/browser_pilot/runtime_manifest.json").read_text(encoding="utf-8"))
    architecture = {"AMD64": "x64", "x86_64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine(), "")
    target = f"{sys.platform}-{architecture}"
    if target not in manifest["platforms"]:
        raise ValueError(f"No maintained Browser Pilot runtime is configured for {target}.")
    digest, size = manifest["platforms"][target]
    version = manifest["version"]
    url = f"https://github.com/electron/electron/releases/download/v{version}/electron-v{version}-{target}.zip"
    return version, target, url, digest, size


def record_in_sbom(path: Path) -> None:
    version, target, url, digest, _ = reviewed_asset()
    bom = json.loads(path.read_text(encoding="utf-8"))
    bom.setdefault("components", []).append({
        "type": "framework", "name": "Electron", "version": version, "bom-ref": f"electron-{version}-{target}",
        "purl": f"pkg:npm/electron@{version}",
        "properties": [{"name": "realm:runtime:platform", "value": target}],
        "externalReferences": [{"type": "distribution", "url": url, "hashes": [{"alg": "SHA-256", "content": digest}]}],
    })
    path.write_text(json.dumps(bom, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stage(destination: Path) -> None:
    version, target, url, digest, size = reviewed_asset()
    if destination.exists() or destination.is_symlink():
        raise ValueError("Use an empty staging location for the Browser Pilot runtime.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="realm-browser-", dir=destination.parent) as scratch:
        root = Path(scratch)
        archive, expanded = root / "runtime.zip", root / "expanded"
        download(url, archive, digest, size)
        unpack(archive, expanded)
        candidate = expanded / "Electron.app" if sys.platform == "darwin" else expanded
        binary = {"darwin": "Contents/MacOS/Electron", "win32": "electron.exe"}.get(sys.platform, "electron")
        if not (candidate / binary).is_file():
            raise ValueError("Expected Browser Pilot runtime executable is missing.")
        resources = candidate / ("Contents/Resources" if sys.platform == "darwin" else "resources")
        (resources / "default_app.asar").unlink()
        write_application(resources / "app.asar")
        fuse_binary = candidate / binary
        if sys.platform == "darwin":
            fuse_binary = candidate / "Contents/Frameworks/Electron Framework.framework/Versions/Current/Electron Framework"
        configure_fuses(fuse_binary)
        candidate.rename(destination)
    print(f"Staged Electron {version} for {target} at {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--sbom", type=Path, help="Record the pinned runtime in an existing CycloneDX SBOM")
    args = parser.parse_args()
    if (args.destination is None) == (args.sbom is None):
        parser.error("Specify a staging destination or --sbom.")
    if args.sbom is not None:
        record_in_sbom(args.sbom)
    else:
        stage(args.destination)
