"""Client controller for the Postman-style local API Lab inside Programming Studio."""

API_LAB_SCRIPT: str = r"""
let apiLabState = { active_env_id: "", active_user_id: "", environments: [], users: [], requests: [] };
let alActiveReqId = "", alLastResp = null, alRespView = "body", alCaseQuery = "", alLastSuiteMap = {};

function alParseKv(raw, sep) {
  const out = {};
  String(raw || "").split("\n").forEach(function (ln) {
    const idx = ln.indexOf(sep);
    if (idx > 0) { const k = ln.slice(0, idx).trim(), v = ln.slice(idx + 1).trim(); if (k) { out[k] = v; } }
  });
  return out;
}
function alFmtKv(obj, sep) {
  return Object.keys(obj || {}).map(function (k) { return k + sep + obj[k]; }).join("\n");
}
function alParseAsserts(raw) {
  const out = [];
  String(raw || "").split("\n").forEach(function (ln) {
    const s = ln.trim(); if (!s) { return; }
    if (/^status\s*==\s*/i.test(s)) { out.push({ kind: "status", target: "status", expected: s.replace(/^status\s*==\s*/i, "").trim() }); }
    else if (/^contains\s+/i.test(s)) { out.push({ kind: "contains", target: "body", expected: s.replace(/^contains\s+/i, "").trim() }); }
    else if (s.includes("==")) {
      const parts = s.split("=="), tgt = parts[0].trim().replace(/^json\./i, ""), exp = parts.slice(1).join("==").trim();
      if (tgt) { out.push({ kind: "json_eq", target: tgt, expected: exp }); }
    }
  });
  return out;
}
function alFmtAsserts(list) {
  return (list || []).map(function (a) {
    if (a.kind === "status") { return "status == " + a.expected; }
    if (a.kind === "contains") { return "contains " + a.expected; }
    return "json." + a.target + " == " + a.expected;
  }).join("\n");
}
function alReadEditorPayload() {
  const g = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
  return {
    id: alActiveReqId, collection: g("al-req-col") || "General", name: g("al-req-name") || (g("al-req-method") + " " + g("al-req-url").slice(0, 48)),
    method: g("al-req-method") || "GET", url: g("al-req-url"), headers: alParseKv((document.getElementById("al-req-headers") || {}).value, ":"),
    params: alParseKv((document.getElementById("al-req-params") || {}).value, "="), body: (document.getElementById("al-req-body") || {}).value || "",
    user_id: "", assertions: alParseAsserts((document.getElementById("al-req-asserts") || {}).value),
  };
}
function alLoadCaseIntoEditor(c) {
  alActiveReqId = (c && c.id) || "";
  const s = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v; } };
  s("al-req-col", (c && c.collection) || "General"); s("al-req-name", (c && c.name) || "");
  s("al-req-method", (c && c.method) || "POST"); s("al-req-url", (c && c.url) || "");
  s("al-req-body", (c && c.body) || ""); s("al-req-headers", alFmtKv(c && c.headers, ": "));
  s("al-req-params", alFmtKv(c && c.params, "=")); s("al-req-asserts", alFmtAsserts(c && c.assertions));
  const delB = document.getElementById("al-del-req-btn"); if (delB) { delB.hidden = !alActiveReqId; }
  renderApiLabCases();
}
function renderApiLabCases() {
  const list = document.getElementById("al-cases-list"); if (!list) { return; }
  const q = alCaseQuery.trim().toLowerCase(), reqs = (apiLabState.requests || []).filter(function (r) {
    return !q || (r.collection + " " + r.name + " " + r.method + " " + r.url).toLowerCase().includes(q);
  });
  if (!reqs.length) {
    list.innerHTML = "<div class='text-xs text-[#738196] py-5 text-center'>No saved cases yet.<br/>Click <strong>Paste curl</strong> or build a request → Save Case.</div>";
    return;
  }
  const byCol = {};
  reqs.forEach(function (r) { const c = r.collection || "General"; (byCol[c] = byCol[c] || []).push(r); });
  list.innerHTML = Object.keys(byCol).sort().map(function (col) {
    return "<span class='al-col-hdr'>" + escapeHtml(col) + "</span>" + byCol[col].map(function (r) {
      const st = alLastSuiteMap[r.id], dot = st === true ? "<span class='prov-dot is-ok' title='Passed'></span>" : (st === false ? "<span class='prov-dot is-bad' title='Failed'></span>" : "");
      return "<button type='button' data-al-case='" + escapeHtml(r.id) + "' class='al-case-row" + (r.id === alActiveReqId ? " is-active" : "") + "'>"
        + "<span class='al-meth al-m-" + escapeHtml(r.method) + "'>" + escapeHtml(r.method) + "</span>"
        + "<span class='truncate flex-1'>" + escapeHtml(r.name) + "</span>" + dot + "</button>";
    }).join("");
  }).join("");
  list.querySelectorAll("[data-al-case]").forEach(function (b) {
    b.addEventListener("click", function () {
      const hit = (apiLabState.requests || []).find(function (x) { return x.id === b.getAttribute("data-al-case"); });
      if (hit) { alLoadCaseIntoEditor(hit); }
    });
  });
}
function renderApiLabResponse() {
  const pre = document.getElementById("al-resp-pre"), stEl = document.getElementById("al-resp-status"), metaEl = document.getElementById("al-resp-meta"), asEl = document.getElementById("al-resp-asserts");
  if (!alLastResp || !pre) { return; }
  if (!alLastResp.ok) {
    if (stEl) { stEl.textContent = "ERROR"; stEl.className = "req-score is-bad"; }
    if (metaEl) { metaEl.textContent = (alLastResp.elapsed_ms || 0) + " ms"; }
    if (asEl) { asEl.hidden = true; }
    pre.textContent = alLastResp.error || "Request failed.";
    return;
  }
  const code = Number(alLastResp.status || 0);
  if (stEl) { stEl.textContent = code + " " + (alLastResp.reason || ""); stEl.className = "req-score " + (code >= 200 && code < 300 ? "is-good" : (code >= 400 ? "is-bad" : "is-warn")); }
  if (metaEl) { metaEl.textContent = (alLastResp.elapsed_ms || 0) + " ms · " + (alLastResp.size_bytes || 0) + " B · " + (alLastResp.url || ""); }
  if (asEl) {
    const as = alLastResp.assertions || [];
    asEl.hidden = !as.length;
    asEl.innerHTML = as.map(function (a) { return "<span class='al-assert-pill " + (a.passed ? "is-pass" : "is-fail") + "'>" + (a.passed ? "PASS" : "FAIL") + " · " + escapeHtml(a.target + " == " + a.expected + " (" + a.actual + ")") + "</span>"; }).join("");
  }
  pre.textContent = alRespView === "headers" ? alFmtKv(alLastResp.headers, ": ") : (alLastResp.body || "(empty body)");
}
function renderApiLabState(st) {
  if (!st) { return; }
  apiLabState = st;
  const eSel = document.getElementById("al-env-sel"), uSel = document.getElementById("al-user-sel"), cnt = document.getElementById("pr-cnt-apilab");
  if (cnt) { const n = (st.requests || []).length; cnt.textContent = String(n); cnt.hidden = !n; }
  if (eSel) {
    eSel.innerHTML = "<option value=''>No Server (Full URL)</option>" + (st.environments || []).map(function (e) { return "<option value='" + escapeHtml(e.id) + "'>" + escapeHtml(e.name + " (" + e.base_url + ")") + "</option>"; }).join("");
    eSel.value = st.active_env_id || "";
  }
  if (uSel) {
    uSel.innerHTML = "<option value=''>No Active User</option>" + (st.users || []).map(function (u) { return "<option value='" + escapeHtml(u.id) + "'>" + escapeHtml(u.label + (u.role ? (" · " + u.role) : "")) + "</option>"; }).join("");
    uSel.value = st.active_user_id || "";
  }
  const eList = document.getElementById("al-env-list");
  if (eList) {
    eList.innerHTML = (st.environments || []).length ? st.environments.map(function (e) {
      return "<div class='al-suite-row'><button type='button' data-al-edit-env='" + escapeHtml(e.id) + "' class='text-left flex-1 min-w-0 truncate'><strong class='text-[#EEF2F8]'>" + escapeHtml(e.name) + "</strong> <span class='font-mono text-2xs text-[#4BB8E8]'>" + escapeHtml(e.base_url) + "</span></button>"
        + "<button type='button' data-al-del-env='" + escapeHtml(e.id) + "' aria-label='Delete server' class='wb-btn wb-btn-sm wb-btn-danger'>✕</button></div>";
    }).join("") : "<span class='text-xs text-[#738196]'>No servers saved yet — add http://127.0.0.1:3000 on the right.</span>";
    eList.querySelectorAll("[data-al-edit-env]").forEach(function (b) {
      b.addEventListener("click", function () {
        const hit = (apiLabState.environments || []).find(function (x) { return x.id === b.getAttribute("data-al-edit-env"); });
        if (hit) { document.getElementById("al-env-id").value = hit.id; document.getElementById("al-env-name").value = hit.name; document.getElementById("al-env-url").value = hit.base_url; document.getElementById("al-env-vars").value = alFmtKv(hit.variables, "="); }
      });
    });
    eList.querySelectorAll("[data-al-del-env]").forEach(function (b) {
      b.addEventListener("click", async function () { const r = await fetch("/api/programming/api-lab/environments/" + encodeURIComponent(b.getAttribute("data-al-del-env") || ""), { method: "DELETE" }), d = await safeJson(r); if (r.ok && d.state) { renderApiLabState(d.state); } });
    });
  }
  const uList = document.getElementById("al-user-list");
  if (uList) {
    uList.innerHTML = (st.users || []).length ? st.users.map(function (u) {
      return "<div class='al-suite-row'><button type='button' data-al-edit-u='" + escapeHtml(u.id) + "' class='text-left flex-1 min-w-0 truncate'><strong class='text-[#EEF2F8]'>" + escapeHtml(u.label) + "</strong> <span class='font-mono text-2xs text-[#738196]'>" + escapeHtml(u.auth_kind + (u.username ? (" · " + u.username) : (u.header_name ? (" · " + u.header_name) : ""))) + "</span></button>"
        + "<button type='button' data-al-del-u='" + escapeHtml(u.id) + "' aria-label='Delete test user' class='wb-btn wb-btn-sm wb-btn-danger'>✕</button></div>";
    }).join("") : "<span class='text-xs text-[#738196]'>Save test accounts, Bearer tokens, or device keys like X-Geraet-Schluessel here.</span>";
    uList.querySelectorAll("[data-al-edit-u]").forEach(function (b) {
      b.addEventListener("click", function () {
        const hit = (apiLabState.users || []).find(function (x) { return x.id === b.getAttribute("data-al-edit-u"); });
        if (!hit) { return; }
        document.getElementById("al-u-id").value = hit.id; document.getElementById("al-u-label").value = hit.label; document.getElementById("al-u-kind").value = hit.auth_kind;
        document.getElementById("al-u-name").value = hit.username || ""; document.getElementById("al-u-pass").value = hit.password || "";
        document.getElementById("al-u-hname").value = hit.header_name || ""; document.getElementById("al-u-hval").value = hit.auth_kind === "bearer" ? (hit.token || "") : (hit.header_value || "");
        document.getElementById("al-u-role").value = hit.role || ""; document.getElementById("al-u-vars").value = alFmtKv(hit.extra_vars, "=");
      });
    });
    uList.querySelectorAll("[data-al-del-u]").forEach(function (b) {
      b.addEventListener("click", async function () { const r = await fetch("/api/programming/api-lab/users/" + encodeURIComponent(b.getAttribute("data-al-del-u") || ""), { method: "DELETE" }), d = await safeJson(r); if (r.ok && d.state) { renderApiLabState(d.state); } });
    });
  }
  renderApiLabCases();
}
async function loadBoundSecrets() {
  try { const r = await fetch("/api/secrets/bound"), d = await safeJson(r); if (r.ok && d) { renderBoundSecrets(d.secrets || []); } } catch (_e) {}
}
function renderBoundSecrets(list) {
  const box = document.getElementById("al-sec-list"); if (!box) { return; }
  box.innerHTML = (list || []).length ? list.map(function (s) {
    const ph = s.placeholder || ("{{secret:" + s.slug + "}}");
    return "<div class='al-suite-row'><div class='flex-1 min-w-0 truncate'><strong class='font-mono text-[#EEF2F8]'>" + escapeHtml(s.slug) + "</strong> "
      + "<span class='font-mono text-2xs text-[#4BB8E8]'>" + escapeHtml(s.bound_origin) + "</span> "
      + "<span class='font-mono text-2xs text-[#738196]'>" + escapeHtml(s.value_hint || "••••") + "</span></div>"
      + "<div class='flex items-center gap-1 shrink-0'>"
      + "<button type='button' data-al-copy-sec='" + escapeHtml(ph) + "' class='wb-btn wb-btn-sm'>Copy {{}}</button>"
      + "<button type='button' data-al-del-sec='" + escapeHtml(s.slug) + "' aria-label='Delete bound secret " + escapeHtml(s.slug) + "' class='wb-btn wb-btn-sm wb-btn-danger'>✕</button></div></div>";
  }).join("") : "<span class='text-xs text-[#738196]'>No bound secrets yet — add a slug and exact origin to use {{secret:slug}} safely in headers, body, or MCP.</span>";
  box.querySelectorAll("[data-al-copy-sec]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const ph = b.getAttribute("data-al-copy-sec") || "";
      if (typeof copyTextSafe === "function" && await copyTextSafe(ph)) { if (typeof showToast === "function") { showToast("Copied " + ph, 2000); } }
    });
  });
  box.querySelectorAll("[data-al-del-sec]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const slug = b.getAttribute("data-al-del-sec") || "";
      const r = await fetch("/api/secrets/bound/" + encodeURIComponent(slug), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d) { renderBoundSecrets(d.secrets || []); if (typeof showToast === "function") { showToast("Deleted bound secret: " + slug, 1800); } }
    });
  });
}
async function loadApiLabState() {
  try { const r = await fetch("/api/programming/api-lab"), d = await safeJson(r); if (r.ok && d) { renderApiLabState(d); } } catch (_e) {}
  loadBoundSecrets();
}
function toggleApiLabDrawer(which) {
  ["env", "user", "curl", "sec"].forEach(function (k) {
    const dr = document.getElementById("al-" + k + "-drawer"), btn = document.getElementById("al-" + k + "-toggle-btn");
    const openNow = k === which && dr && dr.hidden;
    if (dr) { dr.hidden = !openNow; }
    if (btn) {
      btn.setAttribute("aria-pressed", String(Boolean(openNow)));
      if (btn.hasAttribute("aria-expanded")) { btn.setAttribute("aria-expanded", String(Boolean(openNow))); }
    }
    if (openNow && k === "sec") { loadBoundSecrets(); }
  });
}
function bindApiLabUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const on = function (id, ev, fn) { const el = document.getElementById(id); if (el) { el.addEventListener(ev, fn); } };
  if (typeof bindSecretToggle === "function") { bindSecretToggle("al-u-pass", "al-u-pass-eye"); bindSecretToggle("al-sec-val", "al-sec-val-eye"); }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-apilab", mod: "programming", label: "API Lab (Postman)", sub: "Servers, Test Users, curl Import & Assertions", kbd: "", run: function () { openProgrammingHub("apilab"); } }; });
  ["env", "user", "curl", "sec"].forEach(function (k) {
    on("al-" + k + "-toggle-btn", "click", function () { toggleApiLabDrawer(k); });
    on("al-" + k + "-close", "click", function () { toggleApiLabDrawer(""); });
  });
  on("al-sec-form", "submit", async function (e) {
    e.preventDefault();
    const btn = document.getElementById("al-sec-save-btn"), st = document.getElementById("al-sec-status");
    const slugEl = document.getElementById("al-sec-slug"), origEl = document.getElementById("al-sec-origin"), valEl = document.getElementById("al-sec-val"), noteEl = document.getElementById("al-sec-note");
    if (!slugEl || !origEl || !valEl) { return; }
    if (btn) { btn.disabled = true; }
    try {
      const r = await fetch("/api/secrets/bound", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ slug: slugEl.value.trim(), bound_origin: origEl.value.trim(), value: valEl.value, note: (noteEl && noteEl.value.trim()) || "" }) }), d = await safeJson(r);
      if (!r.ok) {
        const msg = (d && d.detail) || "Failed to save bound secret.";
        if (st) { st.textContent = msg; }
        origEl.setAttribute("aria-invalid", "true"); origEl.focus();
        return;
      }
      origEl.removeAttribute("aria-invalid"); valEl.value = "";
      if (d && d.secrets) { renderBoundSecrets(d.secrets); }
      const ph = (d && d.secret && d.secret.placeholder) || ("{{secret:" + slugEl.value.trim().toLowerCase() + "}}");
      if (st) { st.textContent = "Saved " + ph + " (bound to " + ((d && d.secret && d.secret.bound_origin) || origEl.value.trim()) + ")."; }
      if (typeof showToast === "function") { showToast("Saved " + ph, 2200); }
    } finally { if (btn) { btn.disabled = false; } }
  });
  on("al-sec-origin", "input", function (e) { e.target.removeAttribute("aria-invalid"); });
  on("al-env-sel", "change", async function (e) { const r = await fetch("/api/programming/api-lab/active", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ active_env_id: e.target.value }) }), d = await safeJson(r); if (r.ok) { renderApiLabState(d); } });
  on("al-user-sel", "change", async function (e) { const r = await fetch("/api/programming/api-lab/active", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ active_user_id: e.target.value }) }), d = await safeJson(r); if (r.ok) { renderApiLabState(d); } });
  on("al-env-reset", "click", function () { ["al-env-id", "al-env-name", "al-env-url", "al-env-vars"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } }); });
  on("al-env-form", "submit", async function (e) {
    e.preventDefault();
    const body = { id: document.getElementById("al-env-id").value, name: document.getElementById("al-env-name").value.trim(), base_url: document.getElementById("al-env-url").value.trim(), variables: alParseKv(document.getElementById("al-env-vars").value, "=") };
    const r = await fetch("/api/programming/api-lab/environments", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
    if (r.ok && d.state) { renderApiLabState(d.state); document.getElementById("al-env-id").value = d.environment.id; if (typeof showToast === "function") { showToast("Server saved: " + body.name, 2000); } }
  });
  on("al-u-reset", "click", function () { ["al-u-id", "al-u-label", "al-u-name", "al-u-pass", "al-u-hname", "al-u-hval", "al-u-role", "al-u-vars"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } }); });
  on("al-user-form", "submit", async function (e) {
    e.preventDefault();
    const kind = document.getElementById("al-u-kind").value, hv = document.getElementById("al-u-hval").value.trim();
    const body = { id: document.getElementById("al-u-id").value, label: document.getElementById("al-u-label").value.trim(), role: document.getElementById("al-u-role").value.trim(), auth_kind: kind, username: document.getElementById("al-u-name").value.trim(), password: document.getElementById("al-u-pass").value, header_name: document.getElementById("al-u-hname").value.trim(), header_value: kind === "bearer" ? "" : hv, token: kind === "bearer" ? hv : "", extra_vars: alParseKv(document.getElementById("al-u-vars").value, "=") };
    const r = await fetch("/api/programming/api-lab/users", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
    if (r.ok && d.state) { renderApiLabState(d.state); document.getElementById("al-u-id").value = d.user.id; if (typeof showToast === "function") { showToast("Test user saved: " + body.label, 2000); } }
  });
  on("al-import-vault-btn", "click", async function () {
    const r = await fetch("/api/browser/vault"), d = await safeJson(r);
    if (!r.ok || !d || !(d.entries || []).length) { if (typeof showToast === "function") { showToast("No saved logins in Browser Vault yet.", 2400); } return; }
    for (const ent of d.entries.slice(0, 12)) {
      const rv = await fetch("/api/browser/vault/" + encodeURIComponent(ent.id) + "/reveal"), rvd = await safeJson(rv);
      await fetch("/api/programming/api-lab/users", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ label: ent.label + " (Vault)", role: "vault", auth_kind: "basic", username: ent.username, password: (rvd && rvd.password) || "" }) });
    }
    await loadApiLabState();
    if (typeof showToast === "function") { showToast("Imported Browser Vault logins into Test Users.", 2400); }
  });
  const doImportCurl = async function (saveNow) {
    const raw = ((document.getElementById("al-curl-inp") || {}).value || "").trim(); if (!raw) { return; }
    const r = await fetch("/api/programming/api-lab/import-curl", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ curl: raw, collection: "Imported", save: saveNow }) }), d = await safeJson(r);
    if (!r.ok) { if (typeof showToast === "function") { showToast((d && d.detail) || "Invalid curl command.", 3200); } return; }
    if (d.state) { renderApiLabState(d.state); }
    if (d.parsed) { alLoadCaseIntoEditor(d.parsed); }
    toggleApiLabDrawer("");
    if (typeof showToast === "function") { showToast(saveNow ? "curl imported & saved." : "curl loaded into editor.", 2200); }
  };
  on("al-curl-load-btn", "click", function () { doImportCurl(false); });
  on("al-curl-save-btn", "click", function () { doImportCurl(true); });
  on("al-new-req-btn", "click", function () { alLoadCaseIntoEditor({ collection: "General", method: "POST", url: "{{baseUrl}}/" }); });
  on("al-case-search", "input", function (e) { alCaseQuery = e.target.value || ""; renderApiLabCases(); });
  document.querySelectorAll("#al-req-subtabs [data-al-sub]").forEach(function (b) {
    b.addEventListener("click", function () {
      const sub = b.getAttribute("data-al-sub");
      document.querySelectorAll("#al-req-subtabs [data-al-sub]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      document.querySelectorAll("[data-al-pane]").forEach(function (p) { p.hidden = p.getAttribute("data-al-pane") !== sub; });
    });
  });
  document.querySelectorAll("[data-al-rview]").forEach(function (b) {
    b.addEventListener("click", function () {
      alRespView = b.getAttribute("data-al-rview") || "body";
      document.querySelectorAll("[data-al-rview]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      renderApiLabResponse();
    });
  });
  on("al-fmt-json-btn", "click", function () { const el = document.getElementById("al-req-body"); if (!el) { return; } try { el.value = JSON.stringify(JSON.parse(el.value), null, 2); } catch (_e) { if (typeof showToast === "function") { showToast("Body is not valid JSON (or contains {{vars}}).", 2400); } } });
  on("al-save-req-btn", "click", async function () {
    const p = alReadEditorPayload(); if (!p.url) { return; }
    const r = await fetch("/api/programming/api-lab/requests", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(p) }), d = await safeJson(r);
    if (r.ok && d.state) { alActiveReqId = d.request.id; renderApiLabState(d.state); alLoadCaseIntoEditor(d.request); if (typeof showToast === "function") { showToast("Saved: " + d.request.name, 2000); } }
  });
  on("al-del-req-btn", "click", async function () {
    if (!alActiveReqId) { return; }
    const r = await fetch("/api/programming/api-lab/requests/" + encodeURIComponent(alActiveReqId), { method: "DELETE" }), d = await safeJson(r);
    if (r.ok && d.state) { renderApiLabState(d.state); alLoadCaseIntoEditor({ collection: "General", method: "POST", url: "" }); }
  });
  on("al-send-btn", "click", async function () {
    const p = alReadEditorPayload(), btn = document.getElementById("al-send-btn"); if (!p.url || !btn) { return; }
    btn.disabled = true; btn.textContent = "Sending…";
    try {
      const r = await fetch("/api/programming/api-lab/send", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ method: p.method, url: p.url, headers: p.headers, params: p.params, body: p.body, env_id: apiLabState.active_env_id || "", user_id: apiLabState.active_user_id || "", assertions: p.assertions }) });
      const d = await safeJson(r);
      alLastResp = r.ok ? d : { ok: false, error: (d && d.detail) || ("HTTP " + r.status), elapsed_ms: 0 };
      renderApiLabResponse();
    } finally { btn.disabled = false; btn.textContent = "Send"; }
  });
  on("al-run-suite-btn", "click", async function () {
    const btn = document.getElementById("al-run-suite-btn"); if (!btn) { return; }
    btn.disabled = true; btn.textContent = "Running…";
    try {
      const r = await fetch("/api/programming/api-lab/run-suite", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ env_id: apiLabState.active_env_id || "", user_id: apiLabState.active_user_id || "" }) }), d = await safeJson(r);
      if (!r.ok) { if (typeof showToast === "function") { showToast((d && d.detail) || "Suite failed.", 3000); } return; }
      alLastSuiteMap = {}; (d.results || []).forEach(function (x) { alLastSuiteMap[x.id] = Boolean(x.passed); });
      renderApiLabCases();
      const box = document.getElementById("al-suite-box"), tl = document.getElementById("al-suite-title"), sl = document.getElementById("al-suite-list");
      if (tl) { tl.textContent = "Suite: " + d.passed + " passed · " + d.failed + " failed (" + d.total + " total)"; }
      if (sl) { sl.innerHTML = (d.results || []).map(function (x) { return "<div class='al-suite-row'><span class='flex items-center gap-2 min-w-0'><span class='al-meth al-m-" + escapeHtml(x.method) + "'>" + escapeHtml(x.method) + "</span><span class='truncate'>" + escapeHtml(x.name) + "</span></span><span class='al-assert-pill " + (x.passed ? "is-pass" : "is-fail") + "'>" + (x.passed ? "PASS" : "FAIL") + " · " + (x.status || "ERR") + " · " + x.elapsed_ms + "ms</span></div>"; }).join("") || "<span class='text-xs text-[#738196]'>No saved test cases to run.</span>"; }
      if (box) { box.hidden = false; }
    } finally { btn.disabled = false; btn.textContent = "▶ Run Suite"; }
  });
  on("al-suite-close", "click", function () { const b = document.getElementById("al-suite-box"); if (b) { b.hidden = true; } });
  const buildLocalCurl = function () {
    if (alLastResp && alLastResp.curl) { return alLastResp.curl; }
    const p = alReadEditorPayload(), parts = ["curl", "-sS"];
    if (p.method !== "GET") { parts.push("-X", p.method); }
    Object.keys(p.headers).forEach(function (k) { parts.push("-H", "'" + k + ": " + p.headers[k] + "'"); });
    if (p.body && p.method !== "GET") { parts.push("-d", "'" + p.body.replace(/'/g, "'\\''") + "'"); }
    parts.push("'" + p.url + "'");
    return parts.join(" ");
  };
  on("al-copy-curl-btn", "click", async function () { if (typeof copyTextSafe === "function" && await copyTextSafe(buildLocalCurl())) { if (typeof showToast === "function") { showToast("Copied curl command.", 2000); } } });
  on("al-copy-resp-btn", "click", async function () { const txt = (document.getElementById("al-resp-pre") || {}).textContent || ""; if (typeof copyTextSafe === "function" && await copyTextSafe(txt)) { if (typeof showToast === "function") { showToast("Response copied.", 1800); } } });
  on("al-save-term-btn", "click", async function () {
    const p = alReadEditorPayload(), cmd = buildLocalCurl();
    const r = await fetch("/api/terminal/snippets", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: p.name || "API Request", command: cmd, category: "API", description: p.method + " " + p.url }) });
    if (r.ok) { if (typeof loadTerminalSnippets === "function") { loadTerminalSnippets(); } if (typeof showToast === "function") { showToast("Saved to Terminal Commands!", 2200); } }
  });
}
"""
