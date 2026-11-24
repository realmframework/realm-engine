"""Bold live Antigravity-style in-page AI pointer with comet trail, pulsing halo, spotlight & ripple."""

from __future__ import annotations

import json


def build_agent_overlay_js(action: str, x: int = 0, y: int = 0, label: str = "") -> str:
    """Build self-contained JS rendering a prominent gliding AI pointer, comet trail, spotlight box & scanline."""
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
        "st.textContent='@keyframes __ra_rip{0%{transform:translate(-50%,-50%) scale(.2);opacity:1}100%{transform:translate(-50%,-50%) scale(3.4);opacity:0}}"
        "@keyframes __ra_pulse{0%,100%{transform:translate(-50%,-50%) scale(.85);opacity:.85}50%{transform:translate(-50%,-50%) scale(1.45);opacity:.25}}"
        "@keyframes __ra_trail{0%{transform:translate(-50%,-50%) scale(1);opacity:.78}100%{transform:translate(-50%,-50%) scale(.15);opacity:0}}"
        "@keyframes __ra_scan{0%{transform:translateY(-8px);opacity:0}15%{opacity:.95}85%{opacity:.95}100%{transform:translateY(100vh);opacity:0}}';"
        "host.appendChild(st);"
        "var halo=document.createElement('div');halo.className='__ra_halo';"
        "halo.style.cssText='position:fixed;inset:0;box-shadow:inset 0 0 0 3px rgba(75,184,232,.7),inset 0 0 42px rgba(75,184,232,.26);transition:opacity .45s ease;opacity:0;';"
        "var box=document.createElement('div');box.className='__ra_box';"
        "box.style.cssText='position:fixed;border-radius:10px;border:2.5px solid #4BB8E8;background:rgba(75,184,232,.16);box-shadow:0 0 0 4px rgba(75,184,232,.2),0 0 28px rgba(75,184,232,.55);transition:all .32s cubic-bezier(.22,1,.36,1),opacity .35s ease;opacity:0;';"
        "var ptr=document.createElement('div');ptr.className='__ra_ptr';"
        "ptr.style.cssText='position:fixed;left:0;top:0;display:inline-flex;align-items:flex-start;gap:8px;transition:transform .44s cubic-bezier(.22,1,.36,1),opacity .35s ease;opacity:0;will-change:transform;';"
        "ptr.innerHTML='<span style=\"position:absolute;left:5px;top:5px;width:30px;height:30px;border-radius:999px;border:2.5px solid #4BB8E8;background:rgba(75,184,232,.22);animation:__ra_pulse 1.1s ease-in-out infinite\"></span>"
        "<svg width=\"36\" height=\"36\" viewBox=\"0 0 28 28\" style=\"position:relative;z-index:2;filter:drop-shadow(0 4px 14px rgba(75,184,232,.95)) drop-shadow(0 2px 4px rgba(0,0,0,.75))\"><path d=\"M4 3l8.8 21.4 3.2-7.5 7.6-2.9L4 3z\" fill=\"#4BB8E8\" stroke=\"#FFFFFF\" stroke-width=\"2.2\" stroke-linejoin=\"round\"/></svg>"
        "<span class=\"__ra_lbl\" style=\"position:relative;z-index:2;margin-top:16px;padding:5px 12px;border-radius:999px;background:rgba(6,11,24,.95);color:#F8FAFC;border:1.5px solid rgba(75,184,232,.85);font-size:12.5px;font-weight:700;letter-spacing:.015em;white-space:nowrap;box-shadow:0 8px 24px rgba(0,0,0,.55),0 0 18px rgba(75,184,232,.35)\"></span>';"
        "var scan=document.createElement('div');scan.className='__ra_scan';"
        "scan.style.cssText='position:fixed;left:0;right:0;top:0;height:3px;background:linear-gradient(90deg,transparent,#4BB8E8,#8CE99A,#4BB8E8,transparent);box-shadow:0 0 22px #4BB8E8;opacity:0;';"
        "host.appendChild(halo);host.appendChild(box);host.appendChild(scan);host.appendChild(ptr);"
        "(document.documentElement||document.body).appendChild(host);}"
        "var halo=host.querySelector('.__ra_halo'),box=host.querySelector('.__ra_box'),ptr=host.querySelector('.__ra_ptr'),scan=host.querySelector('.__ra_scan'),lblEl=host.querySelector('.__ra_lbl');"
        "halo.style.opacity='1';lblEl.textContent=lbl;"
        "var tx=x,ty=y;"
        "if(tx<=0&&ty<=0){if(act==='type'&&document.activeElement&&document.activeElement!==document.body){var ar=document.activeElement.getBoundingClientRect();tx=Math.round(ar.left+ar.width/2);ty=Math.round(ar.top+ar.height/2);}else{tx=Math.max(96,Math.round(window.innerWidth*0.64));ty=Math.max(72,Math.round(window.innerHeight*0.22));}}"
        "var prev=window.__raPos||{x:Math.round(window.innerWidth*0.82),y:Math.round(window.innerHeight*0.14)};"
        "if(!window.__raPos){ptr.style.transition='none';ptr.style.transform='translate('+prev.x+'px,'+prev.y+'px)';void ptr.offsetWidth;ptr.style.transition='transform .44s cubic-bezier(.22,1,.36,1),opacity .35s ease';}"
        "for(var i=1;i<=4;i++){var t=i/5,dx=Math.round(prev.x+(tx-prev.x)*t),dy=Math.round(prev.y+(ty-prev.y)*t),dot=document.createElement('div');dot.style.cssText='position:fixed;left:'+dx+'px;top:'+dy+'px;width:'+(12-i*2)+'px;height:'+(12-i*2)+'px;border-radius:999px;background:#4BB8E8;box-shadow:0 0 12px #4BB8E8;animation:__ra_trail .52s ease-out '+(i*45)+'ms forwards;opacity:0;';host.appendChild(dot);setTimeout((function(n){return function(){n.remove();};})(dot),700);}"
        "window.__raPos={x:tx,y:ty};"
        "ptr.style.opacity='1';ptr.style.transform='translate('+tx+'px,'+ty+'px)';"
        "if(x>0||y>0||act==='type'){"
        "var el=(x>0||y>0)?document.elementFromPoint(x,y):document.activeElement;"
        "if(el&&el!==document.body&&el!==document.documentElement){var r=el.getBoundingClientRect();if(r.width>4&&r.height>4){box.style.left=Math.max(0,r.left-5)+'px';box.style.top=Math.max(0,r.top-5)+'px';box.style.width=(r.width+10)+'px';box.style.height=(r.height+10)+'px';box.style.opacity='1';}}"
        "}else{box.style.opacity='0';}"
        "if(act==='click'||act==='fill_and_submit'){"
        "for(var k=0;k<2;k++){var rip=document.createElement('div');rip.style.cssText='position:fixed;left:'+tx+'px;top:'+ty+'px;width:30px;height:30px;border-radius:999px;border:3px solid '+(k?'#FFFFFF':'#4BB8E8')+';background:rgba(75,184,232,.28);animation:__ra_rip .68s ease-out '+(k*120)+'ms forwards;';host.appendChild(rip);setTimeout((function(n){return function(){n.remove();};})(rip),880);}}"
        "if(act==='read'||act==='navigate'){"
        "scan.style.animation='none';void scan.offsetWidth;scan.style.animation='__ra_scan 1.05s ease-in-out forwards';}"
        "clearTimeout(window.__realmAgentFxT);"
        "window.__realmAgentFxT=setTimeout(function(){if(halo)halo.style.opacity='0';if(box)box.style.opacity='0';if(ptr)ptr.style.opacity='0';},3400);"
        "return true;}catch(e){return false;}})()"
    )
