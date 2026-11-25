"""Live HTTP execution engine, {{var}} interpolation, Test User auth injection & assertions for API Lab."""

import base64
import json
import re
import shlex
import time
from urllib.parse import urlencode, urlparse

import httpx

from core import api_lab_contracts as ac
from features.programming import api_lab_store

_VAR_RE = re.compile(r"\{\{\s*([A-Za-z0-9_.-]+)\s*\}\}")
_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1", "0.0.0.0"}


def _is_loopback(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in _LOOPBACK_HOSTS or host.endswith(".localhost")


def _build_var_map(env: ac.ApiEnvironment | None, user: ac.ApiTestUser | None) -> dict[str, str]:
    vals: dict[str, str] = {}
    if env is not None:
        if env.base_url:
            vals["baseUrl"] = vals["base_url"] = env.base_url.rstrip("/")
        vals.update(env.variables)
    if user is not None:
        vals.update({"username": user.username, "password": user.password, "token": user.token, "headerName": user.header_name, "headerValue": user.header_value, "role": user.role, **user.extra_vars})
    return vals


def interpolate(text: str, vars_map: dict[str, str]) -> str:
    return _VAR_RE.sub(lambda m: vars_map.get(m.group(1), m.group(0)), text)


def _resolve_request_parts(
    method: str, raw_url: str, raw_headers: dict[str, str], raw_params: dict[str, str], raw_body: str,
    env: ac.ApiEnvironment | None, user: ac.ApiTestUser | None,
) -> tuple[str, dict[str, str], dict[str, str], str]:
    vmap = _build_var_map(env, user)
    url = interpolate(raw_url.strip(), vmap)
    if url.startswith("/") and env and env.base_url:
        url = f"{env.base_url.rstrip('/')}{url}"
    headers = {interpolate(k, vmap): interpolate(v, vmap) for k, v in raw_headers.items() if k.strip()}
    params = {interpolate(k, vmap): interpolate(v, vmap) for k, v in raw_params.items() if k.strip()}
    body, lower_keys = interpolate(raw_body, vmap), {k.lower() for k in headers}
    if user is not None:
        if user.auth_kind == "basic" and "authorization" not in lower_keys and (user.username or user.password):
            headers["Authorization"] = f"Basic {base64.b64encode(f'{user.username}:{user.password}'.encode()).decode('ascii')}"
        elif user.auth_kind == "bearer" and "authorization" not in lower_keys and user.token:
            headers["Authorization"] = f"Bearer {user.token}"
        elif user.auth_kind == "header" and user.header_name and user.header_name.lower() not in lower_keys:
            headers[user.header_name] = user.header_value
    if body and method not in {"GET", "HEAD"} and "content-type" not in {k.lower() for k in headers} and body.lstrip().startswith(("{", "[")):
        headers["Content-Type"] = "application/json"
    return url, headers, params, body


def build_curl_snippet(
    method: str, raw_url: str, raw_headers: dict[str, str], raw_params: dict[str, str], raw_body: str,
    env: ac.ApiEnvironment | None, user: ac.ApiTestUser | None,
) -> str:
    url, headers, params, body = _resolve_request_parts(method, raw_url, raw_headers, raw_params, raw_body, env, user)
    if params:
        url = f"{url}{'&' if '?' in url else '?'}{urlencode(params)}"
    parts = ["curl", "-sS"] + (["-X", method] if method != "GET" and not (method == "POST" and body) else [])
    for k, v in headers.items():
        parts += ["-H", shlex.quote(f"{k}: {v}")]
    if body and method not in {"GET", "HEAD"}:
        parts += ["-d", shlex.quote(body)]
    return " ".join([*parts, shlex.quote(url)])


def _json_path(obj: object, dotted: str) -> tuple[bool, object]:
    cur: object = obj
    for seg in [p for p in dotted.split(".") if p]:
        if isinstance(cur, dict) and seg in cur:
            cur = cur[seg]
        elif isinstance(cur, list) and seg.isdigit() and int(seg) < len(cur):
            cur = cur[int(seg)]
        else:
            return False, None
    return True, cur


def _eval_assertions(assertions: list[ac.ApiAssertion], status: int, body: str, parsed_json: object | None) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for a in assertions:
        if a.kind == "status":
            results.append({"kind": "status", "target": "HTTP Status", "expected": a.expected, "actual": str(status), "passed": str(status) == a.expected.strip()})
        elif a.kind == "contains":
            ok = a.expected in body
            results.append({"kind": "contains", "target": "Body", "expected": a.expected, "actual": "matched" if ok else "not found", "passed": ok})
        else:
            found, val = _json_path(parsed_json, a.target) if parsed_json is not None else (False, None)
            actual = json.dumps(val, ensure_ascii=False) if isinstance(val, (dict, list, bool)) else ("" if val is None else str(val))
            results.append({"kind": "json_eq", "target": a.target, "expected": a.expected, "actual": actual if found else "<missing>", "passed": found and actual.lower() == a.expected.strip().lower()})
    return results


def execute_request(req: ac.ApiSendRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    st = api_lab_store.load_state()
    env = next((e for e in st.environments if e.id == (req.env_id or st.active_env_id)), None)
    user = next((u for u in st.users if u.id == (req.user_id or st.active_user_id)), None)
    url, headers, params, body = _resolve_request_parts(req.method, req.url, req.headers, req.params, req.body, env, user)
    parsed_u = urlparse(url)
    if parsed_u.scheme not in {"http", "https"} or not parsed_u.netloc:
        raise ValueError("Request URL must start with http:// or https:// (or set an active Environment Base URL).")
    if strict_local_only and not _is_loopback(url):
        raise PermissionError("Local-Only Lock is ON — only localhost / 127.0.0.1 API targets are allowed until Cloud APIs are unlocked.")
    curl_str, t0 = build_curl_snippet(req.method, req.url, req.headers, req.params, req.body, env, user), time.perf_counter()
    try:
        with httpx.Client(timeout=req.timeout_sec, follow_redirects=True) as client:
            resp = client.request(req.method, url, headers=headers, params=params or None, content=body.encode("utf-8") if body and req.method not in {"GET", "HEAD"} else None)
    except httpx.HTTPError as exc:
        return {"ok": False, "error": str(exc), "url": url, "method": req.method, "elapsed_ms": int((time.perf_counter() - t0) * 1000), "curl": curl_str, "assertions": []}
    elapsed, raw_text = int((time.perf_counter() - t0) * 1000), resp.text[:250_000]
    parsed_json, pretty, is_json = None, raw_text, False
    try:
        parsed_json = resp.json()
        pretty, is_json = json.dumps(parsed_json, indent=2, ensure_ascii=False)[:250_000], True
    except ValueError:
        pass
    asserts = _eval_assertions(req.assertions, resp.status_code, raw_text, parsed_json)
    return {
        "ok": True, "passed": all(bool(x["passed"]) for x in asserts) if asserts else (200 <= resp.status_code < 400),
        "method": req.method, "url": str(resp.url), "status": resp.status_code, "reason": resp.reason_phrase,
        "elapsed_ms": elapsed, "size_bytes": len(resp.content), "headers": dict(resp.headers),
        "body": pretty, "is_json": is_json, "assertions": asserts, "curl": curl_str,
    }


def run_suite(req: ac.ApiSuiteRunRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    st = api_lab_store.load_state()
    cases = [c for c in st.requests if not req.collection or c.collection == req.collection]
    results = []
    for c in cases:
        out = execute_request(ac.ApiSendRequest(method=c.method, url=c.url, headers=c.headers, params=c.params, body=c.body, env_id=req.env_id or st.active_env_id, user_id=req.user_id or c.user_id or st.active_user_id, assertions=c.assertions), strict_local_only=strict_local_only)
        results.append({"id": c.id, "name": c.name, "collection": c.collection, "method": c.method, "status": out.get("status", 0), "elapsed_ms": out.get("elapsed_ms", 0), "passed": bool(out.get("passed")), "error": out.get("error", ""), "assertions": out.get("assertions", [])})
    passed = sum(1 for r in results if r["passed"])
    return {"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}
