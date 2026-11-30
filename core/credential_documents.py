"""Recognize REALM credential stores and their legacy document conversions."""

import json
import re
from pathlib import Path

from core.file_types import is_secret_filename
from core.secrets import ENV_VARS

_MAX_STORE_CHARS = 256_000
_SOURCE_HEADING = re.compile(r"(?m)^#[ \t]+([^\r\n]+)$")
_LEGACY_CODE = re.compile(r"(?m)^## Lines \d+–\d+\n```json\n([\s\S]*?)^```[ \t]*$")
_PRIVATE_KEY = re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----")
_CREDENTIAL_FIELDS = frozenset({
    "client_secret", "private_key", "access_token", "refresh_token", "api_key",
    "secret_access_key", "aws_secret_access_key", "telegram_bot_token", "webhook_token",
})


def _is_login_vault_entries(items: object) -> bool:
    if not isinstance(items, list) or not items:
        return False
    return any(
        isinstance(row, dict)
        and isinstance(row.get("password"), str)
        and bool(row["password"].strip())
        and any(isinstance(row.get(k), str) and row[k].strip() for k in ("origin", "username"))
        for row in items[:200]
    )


def _credential_map(value: object, depth: int = 0) -> bool:
    if depth > 6:
        return False
    if isinstance(value, list):
        return any(_credential_map(item, depth + 1) for item in value[:200])
    if not isinstance(value, dict) or not value:
        return False
    if value.keys() <= ENV_VARS.keys() and any(isinstance(item, str) and item.strip() for item in value.values()):
        return True
    if _is_login_vault_entries(value.get("entries")):
        return True
    if any(
        isinstance(key, str) and key.casefold() in _CREDENTIAL_FIELDS and isinstance(item, str) and item.strip()
        for key, item in value.items()
    ):
        return True
    return any(_credential_map(item, depth + 1) for item in value.values() if isinstance(item, (dict, list)))


def _parse_candidate(text: str) -> bool:
    if len(text) > _MAX_STORE_CHARS or not text.lstrip().startswith("{"):
        return False
    try:
        return _credential_map(json.loads(text))
    except (ValueError, RecursionError):
        return False


def is_credential_document(filename: str, text: str) -> bool:
    text = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if is_secret_filename(filename) or _PRIVATE_KEY.search(text):
        return True
    if (heading := _SOURCE_HEADING.search(text)) and is_secret_filename(Path(heading[1].strip()).name):
        return True
    if _parse_candidate(text):
        return True
    # Older folder imports emitted consecutive JSON fences with line-range headings.
    if len(text) <= _MAX_STORE_CHARS and (parts := _LEGACY_CODE.findall(text)):
        return _parse_candidate("\n".join(parts))
    return False
