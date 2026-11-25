"""Strict canonical origin verification and origin-gated autofill JS builder for Browser Login Vault."""

from __future__ import annotations

import json
from urllib.parse import urlparse

from core.net_security import is_loopback_ip


def _is_loopback_host(host: str) -> bool:
    clean = host.strip("[]").lower().rstrip(".")
    return clean == "localhost" or is_loopback_ip(clean)


def canonical_origin(raw: str, *, allow_bare: bool = False) -> str:
    """Return canonical scheme://host[:port] or '' on invalid, non-http(s), userinfo, or bad-port input."""
    s = (raw or "").strip()
    if not s or any(ord(c) < 32 or ord(c) == 127 or c.isspace() for c in s):
        return ""
    if "://" not in s:
        if not allow_bare or "@" in s:
            return ""
        low = s.lower()
        is_lb = low.startswith(("127.0.0.1", "localhost", "[::1]"))
        s = ("http://" if is_lb else "https://") + s
    p = urlparse(s)
    if p.scheme not in {"http", "https"} or not p.hostname or p.username is not None or p.password is not None or "@" in p.netloc:
        return ""
    try:
        port = p.port
    except ValueError:
        return ""
    if port is not None and not (1 <= port <= 65535):
        return ""
    host = p.hostname.lower().strip("[]").rstrip(".")
    if not host or host in {"0.0.0.0", "::"}:
        return ""
    default_port = 443 if p.scheme == "https" else 80
    net_host = f"[{host}]" if ":" in host else host
    return f"{p.scheme}://{net_host}" if (port is None or port == default_port) else f"{p.scheme}://{net_host}:{port}"


def is_autofill_origin_allowed(entry_origin: str, live_url: str) -> bool:
    """Require exact canonical (scheme, host, port) match and HTTPS outside explicit loopback."""
    eo, lu = canonical_origin(entry_origin, allow_bare=True), canonical_origin(live_url, allow_bare=False)
    if not eo or not lu or eo != lu:
        return False
    return not (lu.startswith("http://") and not _is_loopback_host(urlparse(lu).hostname or ""))


def require_autofill_origin(entry_origin: str, live_url: str) -> str:
    """Validate that live_url strictly matches entry_origin for autofill; raise PermissionError otherwise."""
    eo, lu = canonical_origin(entry_origin, allow_bare=True), canonical_origin(live_url, allow_bare=False)
    if not lu:
        raise PermissionError("Autofill blocked: active browser tab is not on a valid http(s) origin.")
    if not eo or eo != lu:
        raise PermissionError(f"Autofill blocked: saved origin ({eo or 'invalid'}) does not match active page ({lu}).")
    if lu.startswith("http://") and not _is_loopback_host(urlparse(lu).hostname or ""):
        raise PermissionError("Autofill blocked: HTTPS is required for non-loopback sites.")
    return lu


def build_autofill_js(username: str, password: str, expected_origin: str) -> str:
    """Generate origin-verified React/Vue/Angular-safe JS that aborts on navigation or origin mismatch."""
    canon = require_autofill_origin(expected_origin, expected_origin)
    u_js, p_js, eo_js = json.dumps(username), json.dumps(password), json.dumps(canon)
    return (
        "(function(u,p,eo){let cur='';try{const x=new URL(window.location.href);"
        "if((x.protocol==='http:'||x.protocol==='https:')&&!x.username&&!x.password){"
        "const pr=(x.protocol==='https:'&&x.port==='443')||(x.protocol==='http:'&&x.port==='80')?'':x.port;"
        "const h=x.hostname.toLowerCase().replace(/\\.$/,'');cur=x.protocol+'//'+h+(pr?':'+pr:'');}}catch(_e){}"
        "if(!cur||cur!==eo)return 'origin_mismatch';"
        "const setV=(el,v)=>{if(!el)return;const d=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value');"
        "if(d&&d.set)d.set.call(el,v);else el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}));"
        "el.dispatchEvent(new Event('change',{bubbles:true}));el.style.outline='2px solid #4BB8E8';setTimeout(()=>{el.style.outline='';},900);};"
        "const vis=el=>{if(!el||el.disabled||el.readOnly)return false;const r=el.getBoundingClientRect();return r.width>10&&r.height>8;};"
        "const ins=Array.from(document.querySelectorAll('input')).filter(vis);const pwEl=ins.find(i=>i.type==='password');"
        "let uEl=ins.find(i=>i!==pwEl&&(/user|email|login|account|ausweis/i.test((i.autocomplete||'')+' '+(i.name||'')+' '+(i.id||'')+' '+(i.placeholder||''))||i.type==='email'));"
        "if(!uEl&&pwEl){for(let k=ins.indexOf(pwEl)-1;k>=0;k--){if(['text','email','tel',''].includes(ins[k].type)){uEl=ins[k];break;}}}"
        "if(!uEl)uEl=ins.find(i=>i.type==='text'||i.type==='email');"
        f"if(u&&uEl)setV(uEl,u);if(p&&pwEl)setV(pwEl,p);return ((u&&uEl)||(p&&pwEl))?'filled':'no_inputs';}})({u_js},{p_js},{eo_js});"
    )
