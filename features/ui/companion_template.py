"""Mobile-first installable PWA Companion shell (/companion) — Briefings, Quick Capture, Vault & Social."""

COMPANION_HTML: str = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>
<meta name="theme-color" content="#04060F"/><meta name="color-scheme" content="dark light"/>
<link rel="manifest" href="/companion/manifest.webmanifest"/><link rel="icon" href="/favicon.ico"/>
<title>REALM Companion</title>
<style>
:root { color-scheme: dark; --bg:#04060F; --card:#0B1020; --txt:#EEF2F8; --mut:#A0B0C8; --acc:#4BB8E8; --bdr:rgba(238,242,248,.14); }
@media (prefers-color-scheme: light) { :root { color-scheme: light; --bg:#F4F7FB; --card:#FFFFFF; --txt:#0F172A; --mut:#475569; --acc:#0284C7; --bdr:rgba(15,23,42,.12); } }
* { box-sizing: border-box; } body { margin:0; font-family: -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif; background:var(--bg); color:var(--txt); min-height:100dvh; display:flex; flex-direction:column; }
header { position:sticky; top:0; z-index:10; display:flex; align-items:center; justify-content:space-between; padding:.85rem 1rem; background:var(--card); border-bottom:1px solid var(--bdr); }
main { flex:1; padding:.9rem 1rem 5.5rem; max-width:38rem; width:100%; margin:0 auto; display:flex; flex-direction:column; gap:.85rem; }
.card { background:var(--card); border:1px solid var(--bdr); border-radius:1rem; padding:.9rem; display:flex; flex-direction:column; gap:.55rem; }
.btn { border:1px solid var(--bdr); background:transparent; color:var(--txt); border-radius:.7rem; padding:.5rem .85rem; font-size:.85rem; font-weight:600; cursor:pointer; }
.btn-p { background:var(--acc); color:#04060F; border-color:transparent; }
.inp, textarea { width:100%; background:var(--bg); color:var(--txt); border:1px solid var(--bdr); border-radius:.75rem; padding:.6rem .75rem; font-size:.9rem; font-family:inherit; }
nav { position:fixed; bottom:0; inset-inline:0; background:var(--card); border-top:1px solid var(--bdr); display:grid; grid-template-columns:repeat(4,1fr); padding:.45rem .4rem max(.5rem,env(safe-area-inset-bottom)); gap:.25rem; }
nav button { border:0; background:transparent; color:var(--mut); padding:.45rem .25rem; border-radius:.65rem; font-size:.76rem; font-weight:600; cursor:pointer; }
nav button[aria-selected="true"] { color:var(--acc); background:color-mix(in oklab,var(--acc) 14%,transparent); }
.mut { color:var(--mut); font-size:.82rem; margin:0; line-height:1.45; }
.pill { display:inline-block; padding:.15rem .5rem; border-radius:999px; font-size:.72rem; font-weight:600; border:1px solid var(--bdr); color:var(--acc); }
[hidden] { display:none !important; }
</style>
</head>
<body>
<header>
  <div style="display:flex;align-items:center;gap:.55rem"><img src="/static/logo-192.png" width="24" height="24" style="border-radius:6px" alt=""/><strong>REALM Companion</strong></div>
  <span id="cmp-badge" class="pill">Private LAN</span>
</header>
<main>
  <section id="cmp-pair-card" hidden class="card">
    <strong>Pair This Phone</strong>
    <p class="mut">Scan the QR code in REALM Desktop (Settings → Workspace → Mobile Companion) or paste your pairing token below.</p>
    <input id="cmp-tok-in" type="password" placeholder="Paste pairing token…" autocomplete="off" class="inp"/>
    <button id="cmp-pair-btn" type="button" class="btn btn-p">Pair Device</button>
    <p id="cmp-pair-msg" class="mut"></p>
  </section>
  <section id="cmp-p-brief" class="card">
    <div style="display:flex;justify-content:space-between;align-items:center"><strong>Briefings &amp; Approvals</strong><button id="cmp-ref-brief" type="button" class="btn">Refresh</button></div>
    <div id="cmp-brief-list" style="display:flex;flex-direction:column;gap:.55rem"></div>
  </section>
  <section id="cmp-p-cap" hidden class="card">
    <strong>Quick Mobile Capture</strong>
    <p class="mut">Text a note, task (<code>task: ...</code>), or Health metric (<code>78.2kg, 500ml water</code>) straight into your local desktop REALM.</p>
    <textarea id="cmp-cap-txt" rows="3" placeholder="e.g. task: Review Q4 slides tomorrow #high"></textarea>
    <button id="cmp-cap-btn" type="button" class="btn btn-p">Send Capture</button>
    <p id="cmp-cap-msg" class="mut"></p>
  </section>
  <section id="cmp-p-ask" hidden class="card">
    <strong>Ask Your Local Vault</strong>
    <textarea id="cmp-ask-q" rows="2" placeholder="Ask anything across your active workspace…"></textarea>
    <button id="cmp-ask-btn" type="button" class="btn btn-p">Search Vault</button>
    <div id="cmp-ask-out" style="display:flex;flex-direction:column;gap:.5rem"></div>
  </section>
  <section id="cmp-p-soc" hidden class="card">
    <div style="display:flex;justify-content:space-between;align-items:center"><strong>Social Drafts (Copy &amp; Post)</strong><button id="cmp-ref-soc" type="button" class="btn">Refresh</button></div>
    <div id="cmp-soc-list" style="display:flex;flex-direction:column;gap:.55rem"></div>
  </section>
</main>
<nav role="tablist" aria-label="Companion navigation">
  <button type="button" role="tab" data-tab="brief" aria-selected="true">Briefings</button>
  <button type="button" role="tab" data-tab="cap" aria-selected="false">Capture</button>
  <button type="button" role="tab" data-tab="ask" aria-selected="false">Vault</button>
  <button type="button" role="tab" data-tab="soc" aria-selected="false">Social</button>
</nav>
<script>
const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
function setTab(k) {
  document.querySelectorAll("nav [data-tab]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === k)));
  ["brief","cap","ask","soc"].forEach((id) => { const el = document.getElementById("cmp-p-" + id); if (el) el.hidden = id !== k; });
  if (k === "brief") loadBriefings(); else if (k === "soc") loadSocial();
}
async function pairWith(tok) {
  const r = await fetch("/api/companion/pair", { method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({ token: tok }) });
  if (r.ok) { document.getElementById("cmp-pair-card").hidden = true; history.replaceState(null, "", "/companion"); loadBriefings(); }
  else { document.getElementById("cmp-pair-msg").textContent = "Invalid pairing token."; }
}
async function loadBriefings() {
  const r = await fetch("/api/memory");
  if (r.status === 401) { document.getElementById("cmp-pair-card").hidden = false; return; }
  const d = await r.json().catch(() => ({})), items = (d.briefings || []).filter((b) => !b.dismissed).slice(0, 12);
  document.getElementById("cmp-brief-list").innerHTML = items.length ? items.map((b) => "<div class='card'><strong>" + esc(b.title) + "</strong><p class='mut'>" + esc(b.summary) + "</p></div>").join("") : "<p class='mut'>All calm — no unread briefings.</p>";
}
async function loadSocial() {
  const r = await fetch("/api/social");
  if (r.status === 401) { document.getElementById("cmp-pair-card").hidden = false; return; }
  const d = await r.json().catch(() => ({})), posts = (d.posts || []).slice(0, 10);
  const box = document.getElementById("cmp-soc-list");
  box.innerHTML = posts.length ? posts.map((p) => "<div class='card'><div style='display:flex;justify-content:space-between;gap:.4rem'><strong>" + esc(p.title) + "</strong><span class='pill'>Hook " + esc(p.hook_score) + "</span></div><p class='mut' style='white-space:pre-wrap'>" + esc((p.content || "").slice(0, 280)) + "</p><button type='button' class='btn' data-copy-id='" + esc(p.id) + "'>Copy Post</button></div>").join("") : "<p class='mut'>No Social Studio drafts yet.</p>";
  box.querySelectorAll("[data-copy-id]").forEach((b) => b.addEventListener("click", async () => {
    const post = posts.find((x) => x.id === b.dataset.copyId); if (!post) return;
    const txt = post.content || ""; let ok = false;
    try { if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(txt); ok = true; } } catch {}
    if (!ok) { try { const ta = document.createElement("textarea"); ta.value = txt; ta.style.cssText = "position:fixed;opacity:0"; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch {} }
    if (ok) b.textContent = "Copied";
  }));
}
document.querySelectorAll("nav [data-tab]").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));
document.getElementById("cmp-pair-btn").addEventListener("click", () => pairWith(document.getElementById("cmp-tok-in").value.trim()));
document.getElementById("cmp-ref-brief").addEventListener("click", loadBriefings);
document.getElementById("cmp-ref-soc").addEventListener("click", loadSocial);
document.getElementById("cmp-cap-btn").addEventListener("click", async () => {
  const t = document.getElementById("cmp-cap-txt").value.trim(); if (!t) return;
  const r = await fetch("/api/channels/capture", { method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({ text:t, channel:"companion", sender:"Phone Companion" }) });
  if (r.status === 401) { document.getElementById("cmp-pair-card").hidden = false; return; }
  document.getElementById("cmp-cap-msg").textContent = r.ok ? "Captured into your desktop REALM." : "Capture failed (check pairing).";
  if (r.ok) document.getElementById("cmp-cap-txt").value = "";
});
document.getElementById("cmp-ask-btn").addEventListener("click", async () => {
  const q = document.getElementById("cmp-ask-q").value.trim(); if (!q) return;
  const r = await fetch("/api/search?q=" + encodeURIComponent(q) + "&top_k=5&retrieval_mode=lexical");
  if (r.status === 401) { document.getElementById("cmp-pair-card").hidden = false; return; }
  const d = await r.json().catch(() => ({})), hits = d.results || [];
  document.getElementById("cmp-ask-out").innerHTML = hits.length ? hits.map((h) => "<div class='card'><strong>" + esc(h.chunk && h.chunk.title) + "</strong><p class='mut'>" + esc((h.chunk && h.chunk.content || "").slice(0, 260)) + "</p></div>").join("") : "<p class='mut'>No matching passages.</p>";
});
(function init() {
  const m = (location.hash || "").match(/pair=([A-Za-z0-9_-]+)/);
  if (m && m[1]) { pairWith(m[1]); } else { loadBriefings(); }
})();
</script></body></html>
"""
