"""In-process native desktop WebView browser provider registry & DOM agent-action JS builders."""
from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import Any

_LOCK = threading.RLock()
_PROVIDER: dict[str, Callable[..., Any]] | None = None

A11Y_SNAPSHOT_JS: str = (
    "(function(){try{return JSON.stringify({url:location.href,title:document.title,"
    "text:(document.body&&document.body.innerText||'').replace(/\\s+/g,' ').trim().slice(0,3500),"
    "targets:Array.from(document.querySelectorAll('a,button,input,textarea,select,[role=button],[role=combobox],[role=searchbox],[contenteditable=true]'))"
    ".map(function(el){var r=el.getBoundingClientRect();return{el:el,r:r};})"
    ".filter(function(o){return o.r.width>4&&o.r.height>4&&o.r.top>=0&&o.r.top<1200;})"
    ".slice(0,40).map(function(o,i){return{index:i+1,tag:o.el.tagName.toLowerCase(),"
    "label:((o.el.innerText||o.el.getAttribute('aria-label')||o.el.getAttribute('placeholder')||o.el.getAttribute('name')||'')+'').replace(/\\s+/g,' ').trim().slice(0,120),"
    "href:(o.el.getAttribute('href')||'').slice(0,280),"
    "x:Math.round(o.r.left+o.r.width/2),y:Math.round(o.r.top+o.r.height/2)};})});}catch(e){return '';}})()"
)


def build_dom_interact_js(kind: str, x: int = 0, y: int = 0, text: str = "", key: str = "Enter", delta_x: int = 0, delta_y: int = 0) -> str:
    """Return safe self-contained JS to drive click, type, key, or scroll inside a live native WKWebView."""
    if kind == "scroll":
        return f"window.scrollBy({{left:{int(delta_x)},top:{int(delta_y)},behavior:'smooth'}});true;"
    if kind in {"click", "dblclick"}:
        ev2 = "el.dispatchEvent(new MouseEvent('dblclick',{bubbles:true,cancelable:true,clientX:x,clientY:y}));" if kind == "dblclick" else ""
        return (
            f"(function(){{var x={int(x)},y={int(y)},el=document.elementFromPoint(x,y);if(!el)return false;"
            "if(el.focus)el.focus();"
            "['pointerdown','mousedown','mouseup','click'].forEach(function(t){el.dispatchEvent(new MouseEvent(t,{bubbles:true,cancelable:true,clientX:x,clientY:y}));});"
            f"{ev2}return true;}})()"
        )
    if kind == "type":
        js_txt = json.dumps(str(text)[:1000])
        return (
            f"(function(){{var txt={js_txt},el=document.activeElement;"
            "if(!el||el===document.body){el=document.querySelector('textarea,input[type=search],input[type=text],input:not([type])');}"
            "if(!el)return false;if(el.focus)el.focus();"
            "var tag=(el.tagName||'').toLowerCase();"
            "if(tag==='input'||tag==='textarea'){"
            "var proto=tag==='textarea'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;"
            "var desc=Object.getOwnPropertyDescriptor(proto,'value');"
            "var next=(el.value||'')+txt;"
            "if(desc&&desc.set)desc.set.call(el,next);else el.value=next;"
            "el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));return true;}"
            "if(el.isContentEditable){document.execCommand('insertText',false,txt);return true;}return false;}})()"
        )
    js_key = json.dumps(str(key or "Enter")[:32])
    kc = {"Enter": 13, "Escape": 27, "Tab": 9, "Backspace": 8, "ArrowDown": 40, "ArrowUp": 38}.get(str(key or "Enter"), 0)
    return (
        f"(function(){{var k={js_key},kc={kc},el=document.activeElement||document.body;"
        "var ev=new KeyboardEvent('keydown',{key:k,code:k,keyCode:kc,which:kc,bubbles:true,cancelable:true});"
        "var ok=el.dispatchEvent(ev);"
        "el.dispatchEvent(new KeyboardEvent('keypress',{key:k,code:k,keyCode:kc,which:kc,bubbles:true,cancelable:true}));"
        "el.dispatchEvent(new KeyboardEvent('keyup',{key:k,code:k,keyCode:kc,which:kc,bubbles:true,cancelable:true}));"
        "if(k==='Enter'&&ok&&el.form){if(el.form.requestSubmit)el.form.requestSubmit();else el.form.submit();}"
        "return true;}})()"
    )


def register_provider(provider: dict[str, Callable[..., Any]] | None) -> None:
    global _PROVIDER
    with _LOCK:
        _PROVIDER = provider
def _get() -> dict[str, Callable[..., Any]] | None:
    with _LOCK:
        return _PROVIDER
def is_available() -> bool:
    return _get() is not None
def is_running() -> bool:
    p = _get()
    return bool(p and p["is_running"]())
def snapshot() -> dict[str, object]:
    p = _get()
    if p is None:
        return {"running": False, "native": False, "browser_name": "", "viewport_w": 960, "viewport_h": 820, "url": "", "title": "", "screenshot_b64": "", "active_tab_id": "", "tabs": []}
    return dict(p["snapshot"]())
def set_bounds(visible: bool, x: float, y: float, width: float, height: float, color_scheme: str = "dark") -> bool:
    if (p := _get()) is None:
        return False
    p["set_bounds"](bool(visible), float(x), float(y), float(width), float(height), str(color_scheme or "dark"))
    return True
def navigate(url: str) -> tuple[str, str]:
    if (p := _get()) is None:
        raise RuntimeError("Native browser provider is not attached.")
    u, t = p["navigate"](url)
    return str(u), str(t)
def new_tab(url: str = "", *, private: bool = False) -> None:
    if (p := _get()) is not None and "new_tab" in p:
        p["new_tab"](url, bool(private))
def switch_tab(tab_id: str) -> None:
    if (p := _get()) is not None and "switch_tab" in p:
        p["switch_tab"](tab_id)
def close_tab(tab_id: str) -> None:
    if (p := _get()) is not None and "close_tab" in p:
        p["close_tab"](tab_id)
def nav_step(action: str) -> None:
    if (p := _get()) is None:
        raise RuntimeError("Native browser provider is not attached.")
    p["nav_step"](action)
def interact(kind: str, x: int = 0, y: int = 0, text: str = "", key: str = "Enter", delta_x: int = 0, delta_y: int = 0) -> None:
    if (p := _get()) is None:
        raise RuntimeError("Native browser provider is not attached.")
    p["interact"](kind, x, y, text, key, delta_x, delta_y)
def run_js(script: str) -> None:
    if (p := _get()) is not None and "run_js" in p:
        p["run_js"](script)
def eval_js(script: str) -> Any:
    if (p := _get()) is None:
        return None
    fn = p.get("eval_js") or p.get("run_js")
    return fn(script) if fn is not None else None
def refresh_meta() -> tuple[str, str]:
    if (p := _get()) is None:
        return "", ""
    u, t = p["refresh_meta"]()
    return str(u), str(t)
def extract_rendered_dom() -> dict[str, str]:
    if (p := _get()) is None:
        raise ValueError("No active native browser session.")
    return dict(p["extract_rendered_dom"]())
def extract_interactive_elements() -> dict[str, object]:
    if (p := _get()) is None:
        return {"url": "", "title": "", "text": "", "targets": []}
    return dict(p["extract_interactive_elements"]())
def close() -> None:
    if (p := _get()) is not None:
        p["close"]()
