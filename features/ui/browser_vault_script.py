"""Client controller for the Built-In Browser local Password / Login Vault & 1-click Autofill."""

BROWSER_VAULT_SCRIPT: str = r"""
let bpVaultEntries = [], bpVaultQuery = "";

function bpCurrentUrl() {
  return ((document.getElementById("bp-url-inp") || {}).value || (typeof browserOverview === "object" && browserOverview && browserOverview.url) || "").trim();
}
function renderBrowserVaultList() {
  const list = document.getElementById("bp-v-list"), keyBtn = document.getElementById("bp-vault-btn");
  const hasMatch = bpVaultEntries.some(function (e) { return e.matches_current; });
  if (keyBtn) { keyBtn.classList.toggle("is-saved", hasMatch); }
  if (!list) { return; }
  const q = bpVaultQuery.trim().toLowerCase();
  const rows = bpVaultEntries.filter(function (e) {
    return !q || (e.label + " " + e.origin + " " + e.username).toLowerCase().includes(q);
  });
  if (!rows.length) {
    list.innerHTML = "<span class='bp-status-txt' style='text-align:left;padding:0.4rem 0'>No saved logins yet. Click <strong>+ Save Login</strong> to store local site or test user credentials.</span>";
    return;
  }
  list.innerHTML = rows.map(function (e) {
    const tag = e.matches_current ? "<span class='ch-badge ch-badge-ok'>This site</span>" : "";
    const fillAttr = e.matches_current
      ? "data-bp-v-fill='" + escapeHtml(e.id) + "' class='wb-btn wb-btn-sm wb-btn-primary'"
      : "disabled title='Open " + escapeHtml(e.origin) + " to autofill' class='wb-btn wb-btn-sm' style='opacity:0.45;cursor:not-allowed'";
    return "<div class='al-suite-row' style='flex-direction:column;align-items:stretch;gap:0.3rem'>"
      + "<div class='flex items-center justify-between gap-1.5'><strong class='text-xs text-[#EEF2F8] truncate'>" + escapeHtml(e.label) + "</strong>" + tag + "</div>"
      + "<div class='text-2xs font-mono text-[#738196] truncate'>" + escapeHtml(e.username || "(no user)") + " · " + escapeHtml(e.origin) + "</div>"
      + "<div class='flex items-center gap-1 flex-wrap'>"
      + "<button type='button' " + fillAttr + ">Autofill</button>"
      + "<button type='button' data-bp-v-cu='" + escapeHtml(e.username || "") + "' class='wb-btn wb-btn-sm'>Copy User</button>"
      + "<button type='button' data-bp-v-cp='" + escapeHtml(e.id) + "' class='wb-btn wb-btn-sm'>Copy Pass</button>"
      + "<button type='button' data-bp-v-del='" + escapeHtml(e.id) + "' aria-label='Delete saved login' class='wb-btn wb-btn-sm wb-btn-danger ml-auto'>✕</button>"
      + "</div></div>";
  }).join("");
  list.querySelectorAll("[data-bp-v-fill]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const id = b.getAttribute("data-bp-v-fill") || "";
      const r = await fetch("/api/browser/vault/" + encodeURIComponent(id) + "/autofill", { method: "POST" }), d = await safeJson(r);
      const pop = document.getElementById("bp-vault-popover"); if (pop && typeof safeHidePopover === "function") { safeHidePopover(pop); }
      if (r.ok) { if (typeof showToast === "function") { showToast("Autofilled " + ((d && d.label) || "login") + " on page.", 2200); } }
      else if (typeof showToast === "function") { showToast((d && d.detail) || "Open a webpage first to autofill.", 3000); }
    });
  });
  list.querySelectorAll("[data-bp-v-cu]").forEach(function (b) {
    b.addEventListener("click", async function () {
      if (typeof copyTextSafe === "function" && await copyTextSafe(b.getAttribute("data-bp-v-cu") || "")) {
        if (typeof showToast === "function") { showToast("Username copied.", 1600); }
      }
    });
  });
  list.querySelectorAll("[data-bp-v-cp]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await fetch("/api/browser/vault/" + encodeURIComponent(b.getAttribute("data-bp-v-cp") || "") + "/reveal"), d = await safeJson(r);
      if (r.ok && d && typeof copyTextSafe === "function" && await copyTextSafe(d.password || "")) {
        if (typeof showToast === "function") { showToast("Password copied.", 1600); }
      }
    });
  });
  list.querySelectorAll("[data-bp-v-del]").forEach(function (b) {
    b.addEventListener("click", async function () {
      const r = await fetch("/api/browser/vault/" + encodeURIComponent(b.getAttribute("data-bp-v-del") || "") + "?url=" + encodeURIComponent(bpCurrentUrl()), { method: "DELETE" }), d = await safeJson(r);
      if (r.ok && d && Array.isArray(d.entries)) { bpVaultEntries = d.entries; renderBrowserVaultList(); }
    });
  });
}
async function loadBrowserVault() {
  try {
    const r = await fetch("/api/browser/vault?url=" + encodeURIComponent(bpCurrentUrl())), d = await safeJson(r);
    if (r.ok && d && Array.isArray(d.entries)) { bpVaultEntries = d.entries; renderBrowserVaultList(); }
  } catch (_e) {}
}
function bindBrowserVaultUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  if (typeof bindAnchoredPopover === "function") { bindAnchoredPopover("bp-vault-popover", "bp-vault-btn", { align: "right" }); }
  if (typeof bindSecretToggle === "function") { bindSecretToggle("bp-v-pass", "bp-v-pass-eye"); }
  const pop = document.getElementById("bp-vault-popover"), btn = document.getElementById("bp-vault-btn");
  const toggleAdd = document.getElementById("bp-v-add-toggle"), form = document.getElementById("bp-v-form"), cancel = document.getElementById("bp-v-cancel");
  const srch = document.getElementById("bp-v-search");
  if (pop) { pop.addEventListener("toggle", function (e) { if (e.newState === "open") { loadBrowserVault(); } }); }
  if (btn) { btn.addEventListener("click", function () { loadBrowserVault(); }); }
  if (srch) { srch.addEventListener("input", function () { bpVaultQuery = srch.value || ""; renderBrowserVaultList(); }); }
  const setFormVis = function (show) {
    if (form) { form.hidden = !show; }
    if (toggleAdd) { toggleAdd.setAttribute("aria-pressed", String(Boolean(show))); }
    if (show) {
      const origEl = document.getElementById("bp-v-origin"), lblEl = document.getElementById("bp-v-label"), cur = bpCurrentUrl();
      if (origEl && !origEl.value && cur) { try { origEl.value = new URL(cur).origin; } catch (_e) { origEl.value = cur; } }
      if (lblEl && !lblEl.value && cur) { try { lblEl.value = new URL(cur).host; } catch (_e) {} }
    }
  };
  if (toggleAdd) { toggleAdd.addEventListener("click", function () { setFormVis(form ? form.hidden : true); }); }
  if (cancel) { cancel.addEventListener("click", function () { setFormVis(false); }); }
  if (form) {
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = {
        label: ((document.getElementById("bp-v-label") || {}).value || "").trim(),
        origin: ((document.getElementById("bp-v-origin") || {}).value || "").trim(),
        username: ((document.getElementById("bp-v-user") || {}).value || "").trim(),
        password: (document.getElementById("bp-v-pass") || {}).value || "",
      };
      if (!body.label || !body.origin) { return; }
      const r = await fetch("/api/browser/vault", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d && Array.isArray(d.entries)) {
        bpVaultEntries = d.entries;
        ["bp-v-label", "bp-v-origin", "bp-v-user", "bp-v-pass"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.value = ""; } });
        setFormVis(false); renderBrowserVaultList();
        if (typeof showToast === "function") { showToast("Saved login: " + body.label, 2000); }
      } else if (typeof showToast === "function") {
        showToast((d && d.detail) || "Could not save login — check site origin.", 3000);
      }
    });
  }
  loadBrowserVault();
}
"""
