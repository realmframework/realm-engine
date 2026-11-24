"""Live Antigravity-style in-page agent pointer, element spotlight, click ripple, and scan halo."""

from __future__ import annotations

import json


def build_agent_overlay_js(action: str, x: int = 0, y: int = 0, label: str = "") -> str:
    """Build safe self-contained JS rendering a glowing pointer, target highlight box, and ripple in-page."""
    act = json.dumps(str(action or "read")[:32])
    lbl = json.dumps(str(label or "Analyzing page")[:56])
    px, py = int(x), int(y)
    return (
        f"(function(){{try{{var act={act},lbl={lbl},x={px},y={py};"
        "var host=document.getElementById('__realm_agent_fx');"
        "if(!host){"
        "host=document.createElement('div');host.id='__realm_agent_fx';"
        "host.style.cssText='position:fixed;inset:0;pointer-events:none;z-index:2147483647;overflow:hidden;font-family:system-ui,-apple-system,sans-serif;';"
        "var st=document.createElement('style');"
        "st.textContent='@keyframes __ra_rip{0%{transform:translate(-50%,-50%) scale(.25);opacity:.95}100%{transform:translate(-50%,-50%) scale(2.6);opacity:0}}"
        "@keyframes __ra_scan{0%{transform:translateY(-8px);opacity:0}18%{opacity:.85}82%{opacity:.85}100%{transform:translateY(100vh);opacity:0}}';"
        "host.appendChild(st);"
        "var halo=document.createElement('div');halo.className='__ra_halo';"
        "halo.style.cssText='position:fixed;inset:0;box-shadow:inset 0 0 0 2px rgba(75,184,232,.55),inset 0 0 32px rgba(75,184,232,.22);transition:opacity .45s ease;opacity:0;';"
        "var box=document.createElement('div');box.className='__ra_box';"
        "box.style.cssText='position:fixed;border-radius:8px;border:2px solid #4BB8E8;background:rgba(75,184,232,.12);box-shadow:0 0 18px rgba(75,184,232,.42);transition:all .28s cubic-bezier(.22,1,.36,1),opacity .35s ease;opacity:0;';"
        "var ptr=document.createElement('div');ptr.className='__ra_ptr';"
        "ptr.style.cssText='position:fixed;left:0;top:0;display:inline-flex;align-items:flex-start;gap:6px;transition:transform .34s cubic-bezier(.22,1,.36,1),opacity .35s ease;opacity:0;will-change:transform;';"
        "ptr.innerHTML='<svg width=\"22\" height=\"22\" viewBox=\"0 0 24 24\" style=\"filter:drop-shadow(0 2px 8px rgba(75,184,232,.75))\"><path d=\"M4 3l7.2 17.5 2.5-6.2 6.3-2.4L4 3z\" fill=\"#4BB8E8\" stroke=\"#04060F\" stroke-width=\"1.6\" stroke-linejoin=\"round\"/></svg>"
        "<span class=\"__ra_lbl\" style=\"margin-top:10px;padding:3px 9px;border-radius:999px;background:rgba(7,12,24,.92);color:#EEF2F8;border:1px solid rgba(75,184,232,.55);font-size:11px;font-weight:600;letter-spacing:.01em;white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.38)\"></span>';"
        "var scan=document.createElement('div');scan.className='__ra_scan';"
        "scan.style.cssText='position:fixed;left:0;right:0;top:0;height:2px;background:linear-gradient(90deg,transparent,#4BB8E8,transparent);box-shadow:0 0 16px #4BB8E8;opacity:0;';"
        "host.appendChild(halo);host.appendChild(box);host.appendChild(scan);host.appendChild(ptr);"
        "(document.documentElement||document.body).appendChild(host);}"
        "var halo=host.querySelector('.__ra_halo'),box=host.querySelector('.__ra_box'),ptr=host.querySelector('.__ra_ptr'),scan=host.querySelector('.__ra_scan'),lblEl=host.querySelector('.__ra_lbl');"
        "halo.style.opacity='1';lblEl.textContent=lbl;"
        "var tx=x,ty=y;"
        "if(tx<=0&&ty<=0){if(act==='type'&&document.activeElement&&document.activeElement!==document.body){var ar=document.activeElement.getBoundingClientRect();tx=Math.round(ar.left+ar.width/2);ty=Math.round(ar.top+ar.height/2);}else{tx=Math.max(80,Math.round(window.innerWidth*0.72));ty=Math.max(54,Math.round(window.innerHeight*0.18));}}"
        "ptr.style.opacity='1';ptr.style.transform='translate('+tx+'px,'+ty+'px)';"
        "if(x>0||y>0||act==='type'){"
        "var el=(x>0||y>0)?document.elementFromPoint(x,y):document.activeElement;"
        "if(el&&el!==document.body&&el!==document.documentElement){var r=el.getBoundingClientRect();if(r.width>4&&r.height>4){box.style.left=Math.max(0,r.left-4)+'px';box.style.top=Math.max(0,r.top-4)+'px';box.style.width=(r.width+8)+'px';box.style.height=(r.height+8)+'px';box.style.opacity='1';}}"
        "}else{box.style.opacity='0';}"
        "if(act==='click'||act==='fill_and_submit'){"
        "var rip=document.createElement('div');"
        "rip.style.cssText='position:fixed;left:'+tx+'px;top:'+ty+'px;width:24px;height:24px;border-radius:999px;border:2.5px solid #4BB8E8;background:rgba(75,184,232,.25);animation:__ra_rip .55s ease-out forwards;';"
        "host.appendChild(rip);setTimeout(function(){rip.remove();},600);}"
        "if(act==='read'||act==='navigate'){"
        "scan.style.animation='none';void scan.offsetWidth;scan.style.animation='__ra_scan .95s ease-in-out forwards';}"
        "clearTimeout(window.__realmAgentFxT);"
        "window.__realmAgentFxT=setTimeout(function(){if(halo)halo.style.opacity='0';if(box)box.style.opacity='0';if(ptr)ptr.style.opacity='0';},1800);"
        "return true;}catch(e){return false;}})()"
    )
