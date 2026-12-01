"""Client controller for 1-click Dev Services (Docker Compose, npm/UI, custom services & live logs)."""

DEV_SERVICES_SCRIPT: str = r"""
let dsOverview = null, dsFilter = "all", dsSelectedId = "", dsBusyId = "", dsPollTimer = null;

function dsStopPolling() {
  if (dsPollTimer) { clearInterval(dsPollTimer); dsPollTimer = null; }
}
function dsEnsurePolling() {
  const modal = document.getElementById("prog-modal");
  const visible = Boolean(modal && modal.open && typeof progActiveTab !== "undefined" && progActiveTab === "services");
  if (!visible) { dsStopPolling(); return; }
  if (!dsPollTimer) {
    dsPollTimer = setInterval(function () {
      const m = document.getElementById("prog-modal");
      if (!m || !m.open || typeof progActiveTab === "undefined" || progActiveTab !== "services") { dsStopPolling(); return; }
      if (dsSelectedId) { loadDevServiceLogs(dsSelectedId, true); }
    }, 1800);
  }
}
function dsSyncTabBadge(ov) {
  const cnt = document.getElementById("pr-cnt-services");
  const n = Number((ov && ov.running_count) || 0);
  if (cnt) { cnt.textContent = String(n); cnt.hidden = n <= 0; }
}
function dsOpenPreviewUrl(url, isPrivate) {
  const clean = String(url || "").trim();
  if (!clean) { return; }
  const modal = document.getElementById("prog-modal");
  if (modal && modal.open) { modal.close(); }
  if (typeof openBrowserHub === "function") {
    openBrowserHub(clean, { newTab: true, private: Boolean(isPrivate), allowLoopback: true });
  }
}
function dsSendToTerminal(svc) {
  if (!svc) { return; }
  const modal = document.getElementById("prog-modal");
  if (modal && modal.open) { modal.close(); }
  const cmd = svc.cwd_rel ? ("cd " + JSON.stringify(svc.cwd_rel) + " && " + svc.display) : svc.display;
  if (typeof openBottomPanel === "function") { openBottomPanel("terminal"); }
  setTimeout(function () {
    if (typeof dispatchCommandToTerminal === "function") { dispatchCommandToTerminal(cmd, false); }
  }, 160);
}
function renderDevServices() {
  const list = document.getElementById("ds-list");
  if (!list || !dsOverview) { return; }
  dsSyncTabBadge(dsOverview);
  const cwdEl = document.getElementById("ds-cwd-pill"), dkEl = document.getElementById("ds-docker-badge");
  if (cwdEl) { cwdEl.textContent = dsOverview.cwd || ""; }
  if (dkEl) {
    dkEl.textContent = dsOverview.docker_available ? "Docker Ready" : "Docker CLI Not Found";
    dkEl.className = "ch-badge " + (dsOverview.docker_available ? "ch-badge-ok" : "");
  }
  const all = Array.isArray(dsOverview.services) ? dsOverview.services : [];
  const rows = all.filter(function (s) {
    if (dsFilter === "running") { return s.status === "running" || s.status === "starting"; }
    if (dsFilter === "custom") { return s.source === "custom"; }
    if (dsFilter !== "all" && s.kind !== dsFilter) { return false; }
    return true;
  });
  if (!rows.length) {
    list.innerHTML = "<div class='mem-card text-xs text-[#738196] text-center py-6' style='grid-column:1/-1'>"
      + (all.length ? "No services match this filter." : "No <code>docker-compose.yml</code> or <code>package.json</code> scripts detected in this workspace yet.<br/>Click <strong>+ Add Service</strong> to save any one-click command.")
      + "</div>";
    return;
  }
  const kindLbl = { docker: "Docker", npm: "npm / UI", python: "Python", custom: "Custom" };
  list.innerHTML = rows.map(function (s) {
    const running = s.status === "running" || s.status === "starting", busy = dsBusyId === s.id, sel = dsSelectedId === s.id;
    const url = s.detected_url || s.url || "";
    const statusTxt = busy ? "Working…" : (s.status === "running" ? "Running" : (s.status === "starting" ? "Starting…" : (s.status === "error" ? ("Error" + (s.exit_code !== null && s.exit_code !== undefined ? (" · " + s.exit_code) : "")) : "Stopped")));
    const stCls = s.status === "running" ? "ch-badge ch-badge-ok" : (s.status === "error" ? "ch-badge soc-score-lo" : "ch-badge");
    const urlRow = url
      ? ("<div class='ds-url-row'><span class='ds-url-chip' title='" + escapeHtml(url) + "'>" + escapeHtml(url) + "</span><span class='ds-url-btns'>"
        + "<button type='button' data-ds-open='" + escapeHtml(url) + "' aria-label='Open " + escapeHtml(s.name) + " in Built-In Browser' class='wb-btn wb-btn-sm'>Open</button>"
        + "<button type='button' data-ds-priv='" + escapeHtml(url) + "' aria-label='Open " + escapeHtml(s.name) + " in Private Browser Tab' class='wb-btn wb-btn-sm'>Private</button></span></div>")
      : "";
    const primaryBtn = running
      ? ("<button type='button' data-ds-stop='" + escapeHtml(s.id) + "'" + (busy ? " disabled" : "") + " aria-label='Stop " + escapeHtml(s.name) + "' class='wb-btn wb-btn-sm wb-btn-danger'>■ Stop</button>"
        + "<button type='button' data-ds-restart='" + escapeHtml(s.id) + "'" + (busy ? " disabled" : "") + " aria-label='Restart " + escapeHtml(s.name) + "' class='wb-btn wb-btn-sm'>↻</button>")
      : ("<button type='button' data-ds-start='" + escapeHtml(s.id) + "'" + (busy ? " disabled" : "") + " aria-label='Start " + escapeHtml(s.name) + "' class='wb-btn wb-btn-sm wb-btn-primary'>▶ Start</button>");
    const delBtn = s.source === "custom"
      ? ("<button type='button' data-ds-del='" + escapeHtml(s.id) + "' aria-label='Remove " + escapeHtml(s.name) + "' class='wb-btn wb-btn-sm wb-btn-danger ml-auto'>✕</button>") : "";
    return "<article class='ds-card" + (running ? " is-running" : (s.status === "error" ? " is-error" : "")) + (sel ? " is-selected" : "") + "'>"
      + "<div class='ds-head'><span class='ds-name-wrap'><span class='ds-dot is-" + escapeHtml(s.status || "stopped") + "' aria-hidden='true'></span><span class='truncate'>" + escapeHtml(s.name) + "</span></span>"
      + "<span class='" + stCls + "'>" + escapeHtml(statusTxt) + "</span></div>"
      + "<div class='flex items-center gap-1.5 flex-wrap'><span class='ch-badge'>" + escapeHtml(kindLbl[s.kind] || s.kind) + "</span>"
      + (s.cwd_rel ? ("<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(s.cwd_rel) + "/</span>") : "")
      + (s.pid ? ("<span class='text-2xs font-mono text-[#738196]'>PID " + escapeHtml(String(s.pid)) + "</span>") : "") + "</div>"
      + "<code class='ds-cmd' title='" + escapeHtml(s.display) + "'>$ " + escapeHtml(s.display) + "</code>"
      + urlRow
      + "<div class='ds-acts'>" + primaryBtn
      + "<button type='button' data-ds-logs='" + escapeHtml(s.id) + "' aria-label='View logs for " + escapeHtml(s.name) + "' class='wb-btn wb-btn-sm'>Logs</button>"
      + "<button type='button' data-ds-term='" + escapeHtml(s.id) + "' aria-label='Send " + escapeHtml(s.name) + " command to terminal' class='wb-btn wb-btn-sm'>Terminal</button>"
      + delBtn + "</div></article>";
  }).join("");
  const byId = function (id) { return all.find(function (x) { return x.id === id; }) || null; };
  list.querySelectorAll("[data-ds-start]").forEach(function (b) { b.addEventListener("click", function () { runDevServiceAction("start", byId(b.getAttribute("data-ds-start"))); }); });
  list.querySelectorAll("[data-ds-stop]").forEach(function (b) { b.addEventListener("click", function () { runDevServiceAction("stop", byId(b.getAttribute("data-ds-stop"))); }); });
  list.querySelectorAll("[data-ds-restart]").forEach(function (b) { b.addEventListener("click", function () { runDevServiceAction("restart", byId(b.getAttribute("data-ds-restart"))); }); });
  list.querySelectorAll("[data-ds-logs]").forEach(function (b) { b.addEventListener("click", function () { dsSelectedId = b.getAttribute("data-ds-logs") || ""; renderDevServices(); loadDevServiceLogs(dsSelectedId, false); }); });
  list.querySelectorAll("[data-ds-term]").forEach(function (b) { b.addEventListener("click", function () { dsSendToTerminal(byId(b.getAttribute("data-ds-term"))); }); });
  list.querySelectorAll("[data-ds-open]").forEach(function (b) { b.addEventListener("click", function () { dsOpenPreviewUrl(b.getAttribute("data-ds-open") || "", false); }); });
  list.querySelectorAll("[data-ds-priv]").forEach(function (b) { b.addEventListener("click", function () { dsOpenPreviewUrl(b.getAttribute("data-ds-priv") || "", true); }); });
  list.querySelectorAll("[data-ds-del]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await fetch("/api/programming/services/custom/" + encodeURIComponent(b.getAttribute("data-ds-del") || ""), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d && d.overview) { dsOverview = d.overview; renderDevServices(); setProgStatus("Custom service removed."); }
    });
  });
}
function renderDevServiceLogs(data) {
  const pre = document.getElementById("ds-log-pre"), ttl = document.getElementById("ds-log-title"), bdg = document.getElementById("ds-log-badge"), cpBtn = document.getElementById("ds-log-copilot");
  const svc = ((dsOverview && dsOverview.services) || []).find(function (x) { return x.id === (data && data.service_id); });
  if (ttl) { ttl.textContent = svc ? ("Logs · " + svc.name) : "Live Service Logs"; }
  if (bdg) {
    const st = (data && data.status) || "stopped";
    bdg.textContent = st === "running" ? "Running" : (st === "error" ? "Error" : (st === "starting" ? "Starting" : "Idle"));
    bdg.className = "ch-badge " + (st === "running" ? "ch-badge-ok" : (st === "error" ? "soc-score-lo" : ""));
  }
  const lines = (data && Array.isArray(data.lines)) ? data.lines : [];
  if (pre) {
    const atBottom = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 36;
    pre.innerHTML = lines.length ? formatColoredLines(lines.join("\n"), false) : "No log output captured for this service yet. Click ▶ Start to launch it.";
    if (atBottom) { pre.scrollTop = pre.scrollHeight; }
  }
  if (cpBtn) { cpBtn.hidden = !lines.length; }
}
async function loadDevServiceLogs(serviceId, quiet) {
  if (!serviceId) { return; }
  try {
    const r = await fetch("/api/programming/services/" + encodeURIComponent(serviceId) + "/logs"), d = await safeJson(r);
    if (r.ok && d) {
      renderDevServiceLogs(d);
      const svc = ((dsOverview && dsOverview.services) || []).find(function (x) { return x.id === serviceId; });
      if (svc && (svc.status !== d.status || (d.detected_url && svc.detected_url !== d.detected_url))) {
        svc.status = d.status; if (d.detected_url) { svc.detected_url = d.detected_url; }
        renderDevServices();
      }
    }
  } catch (_e) { if (!quiet) { setProgStatus("Could not fetch service logs."); } }
}
async function loadDevServices(quiet) {
  try {
    const r = await fetch("/api/programming/services"), d = await safeJson(r);
    if (r.ok && d) {
      dsOverview = d;
      if (!dsSelectedId && d.services && d.services.length) {
        const running = d.services.find(function (s) { return s.status === "running"; });
        dsSelectedId = (running || d.services[0]).id;
      }
      renderDevServices();
      if (dsSelectedId) { loadDevServiceLogs(dsSelectedId, true); }
      dsEnsurePolling();
    }
  } catch (_e) { if (!quiet) { setProgStatus("Could not scan workspace services."); } }
}
async function runDevServiceAction(action, svc, approved) {
  if (!svc || dsBusyId) { return; }
  if (typeof hideProgApproval === "function") { hideProgApproval(); }
  dsBusyId = svc.id; dsSelectedId = svc.id;
  renderDevServices();
  setProgStatus((action === "start" ? "Starting " : (action === "stop" ? "Stopping " : "Restarting ")) + svc.name + "…");
  try {
    const r = await fetch("/api/programming/services/" + action, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ service_id: svc.id, approved: Boolean(approved) }),
    });
    const d = await safeJson(r);
    if (d && d.needs_approval) {
      if (typeof showProgApproval === "function") {
        showProgApproval(t("pr_app_t3"), (d.gate && d.gate.reason) || ("Confirm running workspace service " + svc.name), function () { runDevServiceAction(action, svc, true); });
      }
      setProgStatus(t("pr_app_t3"));
      return;
    }
    if (!r.ok) { setProgStatus((d && d.detail) || "Service action failed."); return; }
    if (d && d.overview) { dsOverview = d.overview; }
    if (d && d.run) { renderDevServiceLogs(d.run); }
    setProgStatus(svc.name + " · " + ((d && d.run && d.run.status) || "done"));
    dsEnsurePolling();
  } finally { dsBusyId = ""; renderDevServices(); }
}
function bindDevServicesUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-dev-services", mod: "programming", label: "Dev Services (Docker & npm)", sub: "Start/stop Docker Compose & npm servers in 1 click", kbd: "", run: function () { if (typeof openProgrammingHub === "function") { openProgrammingHub("services"); } } }; });
  const termSvcBtn = document.getElementById("term-services-btn");
  if (termSvcBtn) { termSvcBtn.addEventListener("click", function () { if (typeof openProgrammingHub === "function") { openProgrammingHub("services"); } }); }
  const refBtn = document.getElementById("ds-refresh-btn"), stopAll = document.getElementById("ds-stop-all-btn");
  if (refBtn) { refBtn.addEventListener("click", function () { loadDevServices(false); }); }
  if (stopAll) {
    stopAll.addEventListener("click", async function () {
      const r = await fetch("/api/programming/services/stop-all", { method: "POST" }), d = await safeJson(r);
      if (r.ok && d && d.overview) { dsOverview = d.overview; renderDevServices(); setProgStatus("Stopped " + (d.stopped || 0) + " managed service(s)."); }
    });
  }
  document.querySelectorAll("#ds-filter-bar [data-ds-flt]").forEach(function (b) {
    b.addEventListener("click", function () {
      dsFilter = b.getAttribute("data-ds-flt") || "all";
      document.querySelectorAll("#ds-filter-bar [data-ds-flt]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      renderDevServices();
    });
  });
  const addTgl = document.getElementById("ds-add-toggle"), fm = document.getElementById("ds-custom-form"), can = document.getElementById("ds-custom-cancel");
  const setForm = function (show) { if (fm) { fm.hidden = !show; } if (addTgl) { addTgl.setAttribute("aria-expanded", String(Boolean(show))); } };
  if (addTgl) { addTgl.addEventListener("click", function () { setForm(fm ? fm.hidden : true); }); }
  if (can) { can.addEventListener("click", function () { setForm(false); }); }
  if (fm) {
    fm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = {
        name: (document.getElementById("ds-f-name").value || "").trim(),
        kind: document.getElementById("ds-f-kind").value || "custom",
        cwd_rel: (document.getElementById("ds-f-cwd").value || "").trim(),
        url: (document.getElementById("ds-f-url").value || "").trim(),
        command_text: (document.getElementById("ds-f-cmd").value || "").trim(),
        stop_command_text: (document.getElementById("ds-f-stop").value || "").trim(),
        detached: Boolean(document.getElementById("ds-f-detached").checked),
      };
      if (!body.name || !body.command_text) { return; }
      const r = await fetch("/api/programming/services/custom", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (!r.ok) { setProgStatus((d && d.detail) || "Could not save service."); return; }
      fm.reset(); setForm(false);
      if (d && d.overview) { dsOverview = d.overview; renderDevServices(); }
      setProgStatus("Saved custom service: " + body.name);
    });
  }
  const cpLog = document.getElementById("ds-log-copy"), aiLog = document.getElementById("ds-log-copilot");
  if (cpLog) { cpLog.addEventListener("click", async function () { if (typeof copyTextSafe === "function" && await copyTextSafe((document.getElementById("ds-log-pre") || {}).textContent || "")) { setProgStatus("Logs copied."); } }); }
  if (aiLog) { aiLog.addEventListener("click", function () { if (typeof sendProgContextToCopilot === "function") { sendProgContextToCopilot("Dev Service Logs", (document.getElementById("ds-log-pre") || {}).textContent || "", "Diagnose any issues in these service logs:"); } }); }
  const modal = document.getElementById("prog-modal");
  if (modal) { modal.addEventListener("close", dsStopPolling); }
}
"""
