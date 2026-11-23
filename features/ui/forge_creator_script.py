"""Phase 5 Creator Studio client controller: Skill Converter, MCP Schema, Visual A2A Map & Blueprint Packs."""

FORGE_CREATOR_SCRIPT: str = r"""
let forgeMcpSchemaCtx = null;
let forgeMapPickFrom = true;
let forgePackFileRef = null;

function renderForgeCreatorMcpPresets(ov) {
  const box = document.getElementById("fg-mcp-creator-presets");
  if (!box) { return; }
  const presets = (ov && Array.isArray(ov.creator_presets)) ? ov.creator_presets : [];
  box.innerHTML = presets.map(function (p) {
    return "<button type='button' data-mcp-cp='" + escapeHtml(p.id) + "' title='" + escapeHtml(p.install_hint || p.tagline || "") + "' class='rt-tpl-pill'><span>+ " + escapeHtml(p.name) + "</span><span class='text-2xs text-[#738196]'>" + escapeHtml(p.category || "") + "</span></button>";
  }).join("");
  box.querySelectorAll("[data-mcp-cp]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const pid = btn.getAttribute("data-mcp-cp") || "";
      if (typeof forgeMutate === "function") { forgeMutate("/api/mcp-hub/presets/" + encodeURIComponent(pid), "POST", null, renderForgeMcp, t("fg_mcp_preset_ok")); }
    });
  });
}

function renderForgeA2AMap(ov) {
  const svg = document.getElementById("fg-a2a-map");
  if (!svg || !ov || !Array.isArray(ov.cards) || !ov.cards.length) { return; }
  const cards = ov.cards.slice(0, 10);
  const rules = Array.isArray(ov.rules) ? ov.rules : [];
  const handoffs = Array.isArray(ov.handoffs) ? ov.handoffs : [];
  const fromId = (document.getElementById("fg-a2a-from") || {}).value || "";
  const toId = (document.getElementById("fg-a2a-to") || {}).value || "";
  const cx = 380, cy = 113, rx = 285, ry = 76;
  const pos = {};
  cards.forEach(function (c, i) {
    const a = (-Math.PI / 2) + (2 * Math.PI * i / cards.length);
    pos[c.id] = { x: Math.round(cx + rx * Math.cos(a)), y: Math.round(cy + ry * Math.sin(a)), card: c };
  });
  const edgePath = function (p1, p2) {
    const mx = (p1.x + p2.x) / 2, my = (p1.y + p2.y) / 2;
    const qx = mx + (cx - mx) * 0.25, qy = my + (cy - my) * 0.25;
    return "M " + p1.x + " " + p1.y + " Q " + Math.round(qx) + " " + Math.round(qy) + " " + p2.x + " " + p2.y;
  };
  const counts = {};
  handoffs.forEach(function (h) {
    const k = h.from_agent + "->" + h.to_agent;
    counts[k] = (counts[k] || 0) + 1;
  });
  let edgesSvg = '<defs>'
    + '<marker id="fg-arr-ok" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="var(--accent)"/></marker>'
    + '<marker id="fg-arr-blk" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="var(--status-danger)"/></marker>'
    + '</defs>';
  if (fromId && toId && fromId !== toId && pos[fromId] && pos[toId]) {
    edgesSvg += '<path d="' + edgePath(pos[fromId], pos[toId]) + '" class="fg-edge-sel" marker-end="url(#fg-arr-ok)"/>';
  }
  Object.keys(counts).forEach(function (k) {
    const p = k.split("->");
    if (pos[p[0]] && pos[p[1]]) {
      edgesSvg += '<path d="' + edgePath(pos[p[0]], pos[p[1]]) + '" class="fg-edge-hot" marker-end="url(#fg-arr-ok)"/>';
    }
  });
  rules.forEach(function (r) {
    if (!r.allowed && pos[r.from_agent] && pos[r.to_agent]) {
      edgesSvg += '<path d="' + edgePath(pos[r.from_agent], pos[r.to_agent]) + '" class="fg-edge-blk" marker-end="url(#fg-arr-blk)"/>';
    }
  });
  const nodesSvg = cards.map(function (c) {
    const p = pos[c.id];
    const active = c.id === fromId || c.id === toId;
    const cls = c.realm_class ? c.realm_class.toUpperCase() : "AGENT";
    return '<g class="fg-node' + (active ? ' is-selected' : '') + '" data-map-agent="' + escapeHtml(c.id) + '" tabindex="0" role="button" aria-label="' + escapeHtml(c.name) + '">'
      + '<rect x="' + (p.x - 54) + '" y="' + (p.y - 19) + '" width="108" height="38" rx="10"/>'
      + '<text x="' + p.x + '" y="' + (p.y - 3) + '" text-anchor="middle" class="fg-node-name">' + escapeHtml(c.name.slice(0, 13)) + '</text>'
      + '<text x="' + p.x + '" y="' + (p.y + 11) + '" text-anchor="middle" class="fg-node-cls">' + escapeHtml(cls) + '</text>'
      + '</g>';
  }).join("");
  svg.innerHTML = edgesSvg + nodesSvg;
  svg.querySelectorAll("[data-map-agent]").forEach(function (node) {
    const pick = function () {
      const aid = node.getAttribute("data-map-agent") || "";
      const fEl = document.getElementById("fg-a2a-from"), tEl = document.getElementById("fg-a2a-to");
      if (!fEl || !tEl || !aid) { return; }
      if (forgeMapPickFrom) { fEl.value = aid; forgeMapPickFrom = false; }
      else { if (aid !== fEl.value) { tEl.value = aid; } forgeMapPickFrom = true; }
      if (typeof syncA2ARuleCheckbox === "function") { syncA2ARuleCheckbox(); }
      renderForgeA2AMap(ov);
    };
    node.addEventListener("click", pick);
    node.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } });
  });
}

function inspectForgeMcpToolSchema(serverId, toolName) {
  if (!forgeMcpData || !Array.isArray(forgeMcpData.servers)) { return; }
  const srv = forgeMcpData.servers.find(function (s) { return s.id === serverId; });
  const tl = srv && Array.isArray(srv.discovered_tools) ? srv.discovered_tools.find(function (x) { return x.name === toolName; }) : null;
  if (!srv || !tl) { return; }
  forgeMcpSchemaCtx = { serverId: serverId, toolName: toolName };
  const box = document.getElementById("fg-mcp-schema-box"), title = document.getElementById("fg-mcp-schema-title");
  const pre = document.getElementById("fg-mcp-schema-pre"), ta = document.getElementById("fg-mcp-args-json");
  if (title) { title.textContent = srv.name + " → " + tl.name; }
  const schema = tl.input_schema || { type: "object", properties: {} };
  if (pre) { pre.textContent = JSON.stringify(schema, null, 2); }
  const skeleton = {};
  const props = schema && typeof schema.properties === "object" && schema.properties ? schema.properties : {};
  Object.keys(props).forEach(function (k) {
    const tp = props[k] && props[k].type;
    skeleton[k] = tp === "integer" || tp === "number" ? 5 : (tp === "boolean" ? false : "");
  });
  if (ta) { ta.value = JSON.stringify(skeleton, null, 2); }
  if (box) { box.hidden = false; }
}

function parseForgeMcpArgsJson() {
  const ta = document.getElementById("fg-mcp-args-json");
  if (!ta || !ta.value.trim()) { return {}; }
  try {
    const obj = JSON.parse(ta.value.trim());
    if (!obj || typeof obj !== "object" || Array.isArray(obj)) { throw new Error("Arguments must be a JSON object."); }
    return obj;
  } catch (err) {
    setForgeStatus(err.message || "Invalid JSON arguments.");
    return null;
  }
}

async function loadForgeCreatorExtras() {
  try {
    const r = await fetch("/api/skills/sources");
    const d = await safeJson(r);
    const sel = document.getElementById("fg-wiz-wf");
    if (r.ok && d && sel) {
      const wfs = Array.isArray(d.workflows) ? d.workflows : [];
      sel.innerHTML = wfs.length ? wfs.map(function (w) { return "<option value='" + escapeHtml(w.id) + "'>" + escapeHtml(w.name) + " (" + w.node_count + ")</option>"; }).join("")
        : "<option value=''>" + escapeHtml(t("fg_wiz_no_wf")) + "</option>";
    }
  } catch (_e) {}
  try {
    const r2 = await fetch("/api/creator-packs/inventory");
    const inv = await safeJson(r2);
    if (r2.ok && inv) { renderPackInventory(inv); }
  } catch (_e) {}
  try {
    const r3 = await fetch("/api/a2a/peers");
    const pv = await safeJson(r3);
    if (r3.ok && pv) { renderForgeA2APeers(pv); }
  } catch (_e) {}
}

let forgePendingPeerSend = null;

function renderForgeA2APeers(ov) {
  const lock = document.getElementById("fg-peer-lock"), list = document.getElementById("fg-peer-list");
  if (lock) { lock.hidden = !ov.local_only; }
  if (!list) { return; }
  const peers = Array.isArray(ov.peers) ? ov.peers : [];
  if (!peers.length) {
    list.innerHTML = "<div class='text-2xs text-[#738196]'>" + escapeHtml(t("fg_peer_empty")) + "</div>";
    return;
  }
  list.innerHTML = peers.map(function (p) {
    return "<div class='rounded-xl bg-[#04060F] border border-white/10 p-2.5 flex flex-col gap-2'>"
      + "<div class='flex items-center justify-between gap-2 flex-wrap'><div class='flex items-center gap-2 flex-wrap'><span class='text-xs font-semibold text-[#EEF2F8]'>" + escapeHtml(p.name) + "</span>"
      + "<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(p.base_url) + "</span>"
      + (p.skills_count ? ("<span class='wb-chip'>" + p.skills_count + " skills</span>") : "") + "</div>"
      + "<button type='button' data-peer-del='" + escapeHtml(p.id) + "' class='text-xs text-[#738196] hover:text-[#EF4444] px-1'>✕</button></div>"
      + (p.last_error ? ("<div class='text-2xs text-amber-300'>" + escapeHtml(p.last_error) + "</div>") : "")
      + "<div class='flex items-center gap-1.5 flex-wrap'><input type='text' data-peer-task='" + escapeHtml(p.id) + "' maxlength='2000' aria-label='Task for external peer' placeholder='" + escapeHtml(t("fg_peer_task_ph")) + "' class='fg-inp flex-1 min-w-[10rem]'/>"
      + "<button type='button' data-peer-send='" + escapeHtml(p.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("fg_peer_send")) + "</button></div></div>";
  }).join("");
  list.querySelectorAll("[data-peer-del]").forEach(function (b) {
    b.addEventListener("click", function () { forgeMutate("/api/a2a/peers/" + encodeURIComponent(b.getAttribute("data-peer-del") || ""), "DELETE", null, renderForgeA2APeers, t("fg_peer_del")); });
  });
  list.querySelectorAll("[data-peer-send]").forEach(function (b) {
    b.addEventListener("click", function () {
      const pid = b.getAttribute("data-peer-send") || "";
      const inp = list.querySelector("[data-peer-task='" + pid + "']");
      const task = (inp && inp.value.trim()) || "";
      if (task) { sendForgeA2APeerTask(pid, task, false); }
    });
  });
}

async function sendForgeA2APeerTask(peerId, task, approved) {
  const box = document.getElementById("fg-peer-approval"), cp = document.getElementById("fg-peer-appr-copy"), out = document.getElementById("fg-peer-out");
  const fromAg = (document.getElementById("fg-a2a-from") || {}).value || "saga";
  try {
    const res = await fetch("/api/a2a/peers/" + encodeURIComponent(peerId) + "/send", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ from_agent: fromAg, task: task, approved: Boolean(approved) }),
    });
    const d = await safeJson(res);
    if (!res.ok) { throw new Error((d && d.detail) || "External A2A send failed."); }
    if (d && d.needs_approval) {
      forgePendingPeerSend = { peerId: peerId, task: task };
      if (cp) { cp.textContent = (d.peer_name || peerId) + " ← " + task.slice(0, 140) + (d.gate && d.gate.reason ? (" — " + d.gate.reason) : ""); }
      if (box) { box.hidden = false; }
      setForgeStatus(t("fg_peer_t3"));
      return;
    }
    if (box) { box.hidden = true; }
    forgePendingPeerSend = null;
    if (out && d && d.call) { out.hidden = false; out.textContent = "[" + (d.call.peer_name || peerId) + " · Reach] " + (d.call.output || ""); }
    if (d && d.overview) { renderForgeA2APeers(d.overview); }
    setForgeStatus(t("fg_peer_sent"));
  } catch (err) {
    if (box) { box.hidden = true; }
    setForgeStatus(err.message || "External A2A send failed.");
  }
}

function renderPackInventory(inv) {
  const fill = function (elId, items, keyFn, lblFn, checkedByDefault) {
    const box = document.getElementById(elId);
    if (!box) { return; }
    if (!items || !items.length) { box.innerHTML = "<span class='text-2xs text-[#738196]'>" + escapeHtml(t("fg_pk_none")) + "</span>"; return; }
    box.innerHTML = items.map(function (it) {
      return "<label class='fg-chk-item'><input type='checkbox' value='" + escapeHtml(keyFn(it)) + "'" + (checkedByDefault ? " checked" : "") + "/><span>" + escapeHtml(lblFn(it)) + "</span></label>";
    }).join("");
  };
  fill("fg-pk-mods", inv.ready_modules, function (m) { return m.id; }, function (m) { return m.name; }, false);
  fill("fg-pk-skills", inv.skills, function (s) { return s.slug; }, function (s) { return s.name; }, true);
  fill("fg-pk-agents", inv.agents, function (a) { return a.id; }, function (a) { return a.name + (a.realm_class ? " (" + a.realm_class + ")" : ""); }, false);
  fill("fg-pk-wfs", inv.workflows, function (w) { return w.id; }, function (w) { return w.name; }, true);
}

function buildActiveChatTextForSkill() {
  if (typeof currentTurns === "undefined" || !Array.isArray(currentTurns) || !currentTurns.length) { return ""; }
  return currentTurns.slice(-8).map(function (tr) { return "User: " + (tr.query || "") + "\nAssistant: " + String(tr.answer || "").slice(0, 400); }).join("\n\n");
}

function bindForgeCreatorUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const srcSel = document.getElementById("fg-wiz-src"), wfRow = document.getElementById("fg-wiz-wf-row"), wizInp = document.getElementById("fg-wiz-input");
  if (srcSel) {
    srcSel.addEventListener("change", function () {
      const k = srcSel.value;
      if (wfRow) { wfRow.hidden = k !== "workflow"; }
      if (wizInp) { wizInp.hidden = k === "workflow"; }
    });
  }
  const wizGo = document.getElementById("fg-wiz-go");
  if (wizGo) {
    wizGo.addEventListener("click", async function () {
      const kind = srcSel ? srcSel.value : "brief";
      const wfId = (document.getElementById("fg-wiz-wf") || {}).value || "";
      const txt = kind === "chat" ? ((wizInp && wizInp.value.trim()) || buildActiveChatTextForSkill()) : ((wizInp && wizInp.value.trim()) || "");
      const title = kind === "chat" && typeof currentChatTitle !== "undefined" ? String(currentChatTitle || "") : "";
      const d = await forgeMutate("/api/skills/synthesize", "POST", { source_kind: kind, title: title, content: txt, workflow_id: wfId }, null, t("fg_wiz_done"));
      if (d && d.draft && typeof hydrateSkillForm === "function") { hydrateSkillForm(d.draft); }
    });
  }
  const scClose = document.getElementById("fg-mcp-schema-close"), scRun = document.getElementById("fg-mcp-run-args-btn");
  if (scClose) { scClose.addEventListener("click", function () { const b = document.getElementById("fg-mcp-schema-box"); if (b) { b.hidden = true; } }); }
  if (scRun) {
    scRun.addEventListener("click", function () {
      if (!forgeMcpSchemaCtx) { return; }
      const args = parseForgeMcpArgsJson();
      if (args !== null && typeof callForgeMcpTool === "function") { callForgeMcpTool(forgeMcpSchemaCtx.serverId, forgeMcpSchemaCtx.toolName, false, args); }
    });
  }
  const expForm = document.getElementById("fg-pk-export-form");
  if (expForm) {
    expForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const picks = function (id) { return Array.from(document.querySelectorAll("#" + id + " input:checked")).map(function (c) { return c.value; }); };
      const name = ((document.getElementById("fg-pk-name") || {}).value || "").trim() || "REALM Blueprint Pack";
      const author = ((document.getElementById("fg-pk-author") || {}).value || "").trim();
      const desc = ((document.getElementById("fg-pk-desc") || {}).value || "").trim();
      try {
        const res = await fetch("/api/creator-packs/export", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: name, author: author, description: desc, modules: picks("fg-pk-mods"), agent_ids: picks("fg-pk-agents"), skill_slugs: picks("fg-pk-skills"), workflow_ids: picks("fg-pk-wfs") }),
        });
        if (!res.ok) { const err = await safeJson(res); throw new Error((err && err.detail) || "Export failed."); }
        const blob = await res.blob(), url = URL.createObjectURL(blob), a = document.createElement("a");
        const cd = res.headers.get("content-disposition") || "";
        const m = cd.match(/filename="([^"]+)"/);
        a.href = url; a.download = m ? m[1] : "realm-blueprint.realm-pack.zip";
        document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
        setForgeStatus(t("fg_pk_exported"));
      } catch (err) { setForgeStatus(err.message || "Export failed."); }
    });
  }
  const fileInp = document.getElementById("fg-pk-file"), inspBtn = document.getElementById("fg-pk-inspect-btn"), applyBtn = document.getElementById("fg-pk-apply-btn");
  if (inspBtn && fileInp) {
    inspBtn.addEventListener("click", async function () {
      const f = fileInp.files && fileInp.files[0];
      if (!f) { setForgeStatus(t("fg_pk_pick_file")); return; }
      forgePackFileRef = f;
      const fd = new FormData(); fd.append("file", f);
      try {
        const res = await fetch("/api/creator-packs/inspect", { method: "POST", body: fd });
        const d = await safeJson(res);
        if (!res.ok) { throw new Error((d && d.detail) || "Invalid pack."); }
        const box = document.getElementById("fg-pk-preview"), tt = document.getElementById("fg-pk-prev-title"), pre = document.getElementById("fg-pk-prev-pre");
        if (tt) { tt.textContent = (d.manifest && d.manifest.name) || f.name; }
        if (pre) { pre.textContent = JSON.stringify({ modules: d.modules, agents: (d.agents || []).map(function (a) { return a.id; }), skills: (d.skills || []).map(function (s) { return s.slug; }), workflows: (d.workflows || []).map(function (w) { return w.name; }) }, null, 2); }
        if (box) { box.hidden = false; }
        setForgeStatus(t("fg_pk_inspected"));
      } catch (err) { setForgeStatus(err.message || "Inspect failed."); }
    });
  }
  if (applyBtn) {
    applyBtn.addEventListener("click", async function () {
      if (!forgePackFileRef) { return; }
      const fd = new FormData(); fd.append("file", forgePackFileRef);
      try {
        const res = await fetch("/api/creator-packs/import", { method: "POST", body: fd });
        const d = await safeJson(res);
        if (!res.ok) { throw new Error((d && d.detail) || "Import failed."); }
        const box = document.getElementById("fg-pk-preview"); if (box) { box.hidden = true; }
        forgePackFileRef = null;
        if (fileInp) { fileInp.value = ""; }
        if (typeof loadForgeAll === "function") { await loadForgeAll(); }
        if (typeof loadModulesState === "function") { await loadModulesState(); }
        if (typeof loadAgentTeam === "function") { await loadAgentTeam(); }
        setForgeStatus(t("fg_pk_imported"));
      } catch (err) { setForgeStatus(err.message || "Import failed."); }
    });
  }
  const peerForm = document.getElementById("fg-peer-form");
  if (peerForm) {
    peerForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const url = ((document.getElementById("fg-peer-url") || {}).value || "").trim();
      const name = ((document.getElementById("fg-peer-name") || {}).value || "").trim();
      if (!url) { return; }
      const d = await forgeMutate("/api/a2a/peers", "POST", { name: name, base_url: url }, null, t("fg_peer_saved"));
      if (d && d.overview) { renderForgeA2APeers(d.overview); const u = document.getElementById("fg-peer-url"); if (u) { u.value = ""; } }
    });
  }
  const pOk = document.getElementById("fg-peer-appr-ok"), pCan = document.getElementById("fg-peer-appr-cancel");
  if (pOk) { pOk.addEventListener("click", function () { if (forgePendingPeerSend) { sendForgeA2APeerTask(forgePendingPeerSend.peerId, forgePendingPeerSend.task, true); } }); }
  if (pCan) { pCan.addEventListener("click", function () { forgePendingPeerSend = null; const b = document.getElementById("fg-peer-approval"); if (b) { b.hidden = true; } }); }
}
"""
