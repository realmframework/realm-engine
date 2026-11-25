"""Local 0600 storage, CRUD & real shlex curl importer for the Postman-style API Lab."""

import base64
import json
import re
import shlex
import uuid
from pathlib import Path
from threading import RLock
from urllib.parse import urlparse

from core import api_lab_contracts as ac
from core.db import atomic_write_text, backup_corrupt_file
from core.runtime import data_root

_LOCK = RLock()
_VALID_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"}
_SKIP_VAL_FLAGS = {"-A", "--user-agent", "-b", "--cookie", "-e", "--referer", "-o", "--output", "-m", "--max-time", "--connect-timeout"}
_DATA_FLAGS = {"-d", "--data", "--data-raw", "--data-binary", "--data-ascii", "--data-urlencode"}


def _store_path() -> Path:
    return data_root() / "api_lab.json"


def load_state() -> ac.ApiLabState:
    path = _store_path()
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("API Lab store cannot be a symbolic link.")
    with _LOCK:
        if not path.is_file():
            return ac.ApiLabState()
        try:
            return ac.ApiLabState.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            backup_corrupt_file(path, mode=0o600)
            return ac.ApiLabState()


def save_state(state: ac.ApiLabState) -> ac.ApiLabState:
    path = _store_path()
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("API Lab store cannot be a symbolic link.")
    with _LOCK:
        atomic_write_text(path, state.model_dump_json(indent=2), mode=0o600)
    return state


def set_active(active_env_id: str | None = None, active_user_id: str | None = None) -> ac.ApiLabState:
    with _LOCK:
        st = load_state()
        if active_env_id is not None:
            st.active_env_id = active_env_id if any(e.id == active_env_id for e in st.environments) else ""
        if active_user_id is not None:
            st.active_user_id = active_user_id if any(u.id == active_user_id for u in st.users) else ""
        return save_state(st)


def _upsert_by_id(items: list, item: object, item_id: str) -> list:
    return [item if x.id == item_id else x for x in items] if any(x.id == item_id for x in items) else [*items, item]


def upsert_env(req: ac.ApiEnvUpsert) -> tuple[ac.ApiEnvironment, ac.ApiLabState]:
    with _LOCK:
        st, eid = load_state(), req.id.strip() or f"env_{uuid.uuid4().hex[:8]}"
        item = ac.ApiEnvironment(id=eid, name=req.name.strip(), base_url=req.base_url.strip().rstrip("/"), variables={k.strip(): str(v) for k, v in req.variables.items() if k.strip()})
        st.environments = _upsert_by_id(st.environments, item, eid)
        st.active_env_id = st.active_env_id or eid
        return item, save_state(st)


def delete_env(env_id: str) -> ac.ApiLabState:
    with _LOCK:
        st = load_state()
        st.environments = [e for e in st.environments if e.id != env_id]
        if st.active_env_id == env_id:
            st.active_env_id = st.environments[0].id if st.environments else ""
        return save_state(st)


def upsert_user(req: ac.ApiUserUpsert) -> tuple[ac.ApiTestUser, ac.ApiLabState]:
    with _LOCK:
        st, uid = load_state(), req.id.strip() or f"usr_{uuid.uuid4().hex[:8]}"
        item = ac.ApiTestUser(id=uid, label=req.label.strip(), role=req.role.strip(), auth_kind=req.auth_kind, username=req.username.strip(), password=req.password, token=req.token.strip(), header_name=req.header_name.strip(), header_value=req.header_value.strip(), extra_vars={k.strip(): str(v) for k, v in req.extra_vars.items() if k.strip()})
        st.users = _upsert_by_id(st.users, item, uid)
        return item, save_state(st)


def delete_user(user_id: str) -> ac.ApiLabState:
    with _LOCK:
        st = load_state()
        st.users = [u for u in st.users if u.id != user_id]
        if st.active_user_id == user_id:
            st.active_user_id = ""
        return save_state(st)


def upsert_request(req: ac.ApiRequestUpsert) -> tuple[ac.ApiRequestCase, ac.ApiLabState]:
    with _LOCK:
        st, rid = load_state(), req.id.strip() or f"req_{uuid.uuid4().hex[:8]}"
        item = ac.ApiRequestCase(id=rid, collection=req.collection.strip() or "General", name=req.name.strip(), method=req.method, url=req.url.strip(), headers={k.strip(): str(v) for k, v in req.headers.items() if k.strip()}, params={k.strip(): str(v) for k, v in req.params.items() if k.strip()}, body=req.body, user_id=req.user_id.strip(), assertions=req.assertions)
        st.requests = _upsert_by_id(st.requests, item, rid)
        return item, save_state(st)


def delete_request(req_id: str) -> ac.ApiLabState:
    with _LOCK:
        st = load_state()
        st.requests = [r for r in st.requests if r.id != req_id]
        return save_state(st)


def parse_curl_command(raw: str, collection: str = "Imported") -> dict[str, object]:
    """Parse a real multi-line curl command (headers, method, JSON body, basic auth, URL)."""
    tokens = shlex.split(re.sub(r"\\\r?\n\s*", " ", raw.strip()))
    if not tokens:
        raise ValueError("Paste a valid curl command.")
    tokens = tokens[1:] if tokens[0].lower() in {"curl", "curl.exe"} else tokens
    method, url, headers, data_parts, i = "", "", {}, [], 0
    while i < len(tokens):
        tok, nxt = tokens[i], tokens[i + 1] if i + 1 < len(tokens) else ""
        if tok in {"-X", "--request"} and nxt:
            method, i = nxt.upper(), i + 2
        elif tok in {"-H", "--header"} and nxt:
            if ":" in nxt:
                k, v = nxt.split(":", 1)
                headers[k.strip()] = v.strip()
            i += 2
        elif tok in _DATA_FLAGS and i + 1 < len(tokens):
            data_parts.append(nxt)
            i += 2
        elif tok in {"-u", "--user"} and nxt:
            headers["Authorization"] = f"Basic {base64.b64encode(nxt.encode('utf-8')).decode('ascii')}"
            i += 2
        elif tok == "--url" and nxt:
            url, i = nxt, i + 2
        elif tok.startswith("-"):
            i += 2 if (tok in _SKIP_VAL_FLAGS and i + 1 < len(tokens)) else 1
        else:
            if not url and (tok.startswith(("http://", "https://")) or "/" in tok):
                url = tok
            i += 1
    if not url:
        raise ValueError("Could not find a target URL in that curl command.")
    body = "&".join(data_parts) if len(data_parts) > 1 else (data_parts[0] if data_parts else "")
    eff_method = method if method in _VALID_METHODS else ("POST" if body else "GET")
    parsed = urlparse(url if "://" in url else f"http://{url}")
    return {"collection": collection or "Imported", "name": f"{eff_method} {parsed.path or '/'}"[:100], "method": eff_method, "url": url, "headers": headers, "params": {}, "body": body}
