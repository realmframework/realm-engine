"""Security-hardened in-memory .realm-pack.zip serializer & allowlisted validator."""

from __future__ import annotations

import io
import json
import re
import stat
import unicodedata
import zipfile

from core import persona_codec, skills_store
from core.agent_presets import AgentPersona
from core.agentic_contracts import SkillSpec
from core.archive_limits import check_zip_member_count
from core.credential_documents import is_credential_document
from core.module_registry import READY_MODULE_IDS
from core.pack_contracts import BlueprintPackManifest
from core.workflow_contracts import WorkflowDefinition

MAX_ZIP_BYTES = 2 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 4 * 1024 * 1024
MAX_ENTRY_BYTES = 256 * 1024
MAX_ENTRIES = 80

_AGENT_PATH_RE = re.compile(r"^agents/([a-z0-9][a-z0-9_-]{0,47})/persona\.md$")
_SKILL_PATH_RE = re.compile(r"^skills/([a-z0-9][a-z0-9_-]{1,47})/SKILL\.md$")


def build_pack_zip(
    manifest: BlueprintPackManifest,
    agents: list[AgentPersona],
    skills: list[SkillSpec],
    workflows: list[WorkflowDefinition],
) -> bytes:
    """Serialize strictly declarative pack assets into an in-memory ZIP archive."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("pack.json", manifest.model_dump_json(indent=2) + "\n")
        for ag in agents:
            zf.writestr(f"agents/{ag.id}/persona.md", persona_codec.render_persona_md(ag))
        for sk in skills:
            zf.writestr(f"skills/{sk.slug}/SKILL.md", skills_store.serialize_skill_md(sk))
        if workflows:
            wf_payload = [w.model_dump() for w in workflows]
            zf.writestr("workflows.json", json.dumps({"workflows": wf_payload}, indent=2) + "\n")
    return buf.getvalue()


def _safe_entry_name(name: str) -> str:
    clean = str(name or "")
    if not clean or clean.startswith("/") or "\\" in clean or "\x00" in clean:
        raise ValueError(f"Unsafe path in blueprint pack: {clean!r}")
    parts = clean.split("/")
    if any(p in {"", ".", ".."} or p.startswith(".") for p in parts):
        raise ValueError(f"Path traversal or hidden file rejected: {clean!r}")
    return clean


def _read_bounded(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> bytes:
    if info.flag_bits & 0x1:
        raise ValueError("Encrypted blueprint packs are not supported")
    if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
        raise ValueError(f"Unsupported compression method in blueprint pack: {info.filename}")
    mode = info.external_attr >> 16
    if mode and stat.S_ISLNK(mode):
        raise ValueError(f"Symbolic links are forbidden in blueprint packs: {info.filename}")
    if info.file_size > MAX_ENTRY_BYTES:
        raise ValueError(f"Pack entry exceeds {MAX_ENTRY_BYTES // 1024} KB limit: {info.filename}")
    with zf.open(info, "r") as handle:
        data = handle.read(MAX_ENTRY_BYTES + 1)
    if len(data) > MAX_ENTRY_BYTES:
        raise ValueError(f"Pack entry exceeded decompressed size limit: {info.filename}")
    return data


def parse_pack_zip(raw_bytes: bytes) -> dict[str, object]:
    """Validate and parse a declarative .realm-pack.zip strictly in memory (zero disk writes)."""
    if not raw_bytes:
        raise ValueError("Upload a non-empty .realm-pack.zip file")
    if len(raw_bytes) > MAX_ZIP_BYTES:
        raise ValueError("Blueprint pack exceeds 2 MB upload limit")
    try:
        check_zip_member_count(raw_bytes, MAX_ENTRIES)
    except OverflowError as exc:
        raise ValueError(f"Blueprint pack contains too many entries (max {MAX_ENTRIES})") from exc
    try:
        zf_ctx = zipfile.ZipFile(io.BytesIO(raw_bytes), mode="r")
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid ZIP archive — select a valid .realm-pack.zip") from exc

    manifest: BlueprintPackManifest | None = None
    agents: list[AgentPersona] = []
    skills: list[SkillSpec] = []
    workflows: list[WorkflowDefinition] = []
    total_bytes, seen_names = 0, set()

    with zf_ctx as zf:
        all_infos = zf.infolist()
        if len(all_infos) > MAX_ENTRIES:
            raise ValueError(f"Blueprint pack contains too many entries (max {MAX_ENTRIES})")
        file_entries: list[tuple[str, zipfile.ZipInfo]] = []
        for info in (i for i in all_infos if not i.is_dir()):
            name = _safe_entry_name(info.filename)
            norm_key = unicodedata.normalize("NFC", name).casefold()
            if norm_key in seen_names:
                raise ValueError(f"Duplicate entry rejected in blueprint pack: {name}")
            seen_names.add(norm_key)
            file_entries.append((name, info))
        for name, info in file_entries:
            data = _read_bounded(zf, info)
            total_bytes += len(data)
            if total_bytes > MAX_UNCOMPRESSED_BYTES:
                raise ValueError("Blueprint pack exceeds 4 MB uncompressed safety limit")
            text = data.decode("utf-8", errors="strict")
            if is_credential_document(name, text):
                raise ValueError(f"Credential material is forbidden in blueprint packs: {name}")
            if name == "pack.json":
                manifest = BlueprintPackManifest.model_validate_json(text)
            elif name == "workflows.json":
                raw_wf = json.loads(text)
                items = raw_wf.get("workflows") if isinstance(raw_wf, dict) else None
                if not isinstance(items, list):
                    raise ValueError("Invalid workflows.json inside blueprint pack")
                workflows = [WorkflowDefinition.model_validate(item) for item in items[:24]]
            elif m_ag := _AGENT_PATH_RE.fullmatch(name):
                parsed_ag = persona_codec.parse_persona_md(text, m_ag.group(1))
                if parsed_ag is None:
                    raise ValueError(f"Invalid agent persona.md: {name}")
                agents.append(parsed_ag)
            elif m_sk := _SKILL_PATH_RE.fullmatch(name):
                parsed_sk = skills_store.parse_skill_md(text, m_sk.group(1))
                if parsed_sk is None:
                    raise ValueError(f"Invalid skill SKILL.md: {name}")
                skills.append(parsed_sk)
            else:
                raise ValueError(f"Unsupported or executable file rejected in blueprint pack: {name}")

    if manifest is None:
        raise ValueError("Blueprint pack is missing pack.json manifest")
    safe_modules = [m for m in manifest.modules if m in READY_MODULE_IDS]
    manifest = manifest.model_copy(update={"modules": safe_modules})
    return {"manifest": manifest, "agents": agents, "skills": skills, "workflows": workflows}
