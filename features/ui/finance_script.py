"""Client controller for Opt-In 13th Module: Solo Finance, Receipts & Invoices (Cleric)."""

FINANCE_SCRIPT: str = r"""
let financeOverview = null;

function setFinanceStatus(msg) { const el = document.getElementById("fin-status"); if (el && msg) { el.textContent = msg; } }

function setFinanceTab(tab) {
  const safe = ["expenses", "subs", "invoices"].includes(tab) ? tab : "expenses";
  document.querySelectorAll("[data-fin-tab]").forEach(function (btn) {
    const on = btn.getAttribute("data-fin-tab") === safe;
    btn.setAttribute("aria-selected", String(on)); btn.tabIndex = on ? 0 : -1; btn.toggleAttribute("focusgroupstart", on);
  });
  ["expenses", "subs", "invoices"].forEach(function (n) { const p = document.getElementById("fin-panel-" + n); if (p) { p.hidden = n !== safe; } });
}

function populateFinanceDocs() {
  const sel = document.getElementById("fin-ocr-doc");
  if (!sel) { return; }
  const list = typeof guidesCatalog !== "undefined" && Array.isArray(guidesCatalog) ? guidesCatalog : [];
  sel.innerHTML = "<option value=''>" + escapeHtml(t("fin_doc_none")) + "</option>" + list.slice(0, 60).map(function (g) {
    const v = g.doc_id || g.title || ""; return "<option value='" + escapeHtml(v) + "'>" + escapeHtml(g.title || v) + "</option>";
  }).join("");
}

function renderFinanceStudio(ov) {
  if (!ov) { return; }
  financeOverview = ov;
  const sum = ov.summary || {}, cur = sum.currency || "EUR";
  const kpi = document.getElementById("fin-kpi-strip");
  if (kpi) {
    const cards = [
      [t("fin_kpi_exp"), Number(sum.expenses_ytd || 0).toFixed(2) + " " + cur],
      [t("fin_kpi_ded"), Number(sum.deductible_ytd || 0).toFixed(2) + " " + cur],
      [t("fin_kpi_subs"), Number(sum.subscriptions_monthly || 0).toFixed(2) + " " + cur + "/mo"],
      [t("fin_kpi_inv"), Number(sum.invoices_paid || 0).toFixed(2) + " " + cur],
    ];
    kpi.innerHTML = cards.map(function (c) {
      return "<div class='fin-kpi'><span class='text-2xs text-[#738196]'>" + escapeHtml(c[0]) + "</span><strong class='text-base font-mono text-[#EEF2F8]'>" + escapeHtml(c[1]) + "</strong></div>";
    }).join("");
  }
  const sInp = document.getElementById("fin-inv-sender");
  if (sInp && !sInp.value && ov.sender_name) { sInp.value = ov.sender_name; }

  const eList = document.getElementById("fin-exp-list");
  if (eList) {
    const exps = Array.isArray(ov.expenses) ? ov.expenses : [];
    eList.innerHTML = exps.length ? exps.map(function (e) {
      return "<div class='mem-card' style='padding:0.55rem 0.85rem'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><strong class='text-xs text-[#EEF2F8]'>" + escapeHtml(e.merchant) + "</strong>"
        + "<span class='ch-badge'>" + escapeHtml(e.category) + "</span><span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(e.date) + "</span>"
        + (e.tax_deductible ? "<span class='ch-badge ch-badge-ok'>Tax</span>" : "") + "</div>"
        + "<div class='flex items-center gap-2'><strong class='text-xs font-mono text-[#4BB8E8]'>" + Number(e.amount || 0).toFixed(2) + " " + escapeHtml(e.currency) + "</strong>"
        + "<button type='button' data-fin-del-exp='" + escapeHtml(e.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("delete_btn")) + "</button></div></div></div>";
    }).join("") : ("<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("fin_exp_empty")) + "</p></div>");
  }

  const subList = document.getElementById("fin-sub-list");
  if (subList) {
    const subs = Array.isArray(ov.subscriptions) ? ov.subscriptions : [];
    subList.innerHTML = subs.length ? subs.map(function (s) {
      return "<div class='mem-card' style='padding:0.55rem 0.85rem'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><strong class='text-xs text-[#EEF2F8]'>" + escapeHtml(s.name) + "</strong>"
        + "<span class='ch-badge'>" + escapeHtml(s.cadence) + "</span>"
        + (s.next_renewal ? ("<span class='text-2xs font-mono text-[#738196]'>" + escapeHtml(s.next_renewal) + "</span>") : "") + "</div>"
        + "<div class='flex items-center gap-2'><strong class='text-xs font-mono text-[#4BB8E8]'>" + Number(s.amount || 0).toFixed(2) + " " + escapeHtml(s.currency) + "</strong>"
        + "<button type='button' data-fin-del-sub='" + escapeHtml(s.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("delete_btn")) + "</button></div></div></div>";
    }).join("") : ("<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("fin_sub_empty")) + "</p></div>");
  }

  const invList = document.getElementById("fin-inv-list");
  if (invList) {
    const invs = Array.isArray(ov.invoices) ? ov.invoices : [];
    invList.innerHTML = invs.length ? invs.map(function (inv) {
      const sub = (inv.items || []).reduce(function (acc, it) { return acc + Number(it.qty || 0) * Number(it.unit_price || 0); }, 0);
      const tot = sub * (1 + Number(inv.tax_rate || 0) / 100);
      const stCls = inv.status === "paid" ? "ch-badge-ok" : "ch-badge-pend";
      return "<div class='mem-card' style='padding:0.6rem 0.85rem'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-2 flex-wrap'><code class='text-xs font-mono text-[#4BB8E8]'>" + escapeHtml(inv.invoice_number) + "</code>"
        + "<strong class='text-xs text-[#EEF2F8]'>" + escapeHtml(inv.client_name) + "</strong>"
        + "<span class='ch-badge " + stCls + "'>" + escapeHtml(inv.status) + "</span>"
        + "<strong class='text-xs font-mono'>" + tot.toFixed(2) + " " + escapeHtml(inv.currency) + "</strong></div>"
        + "<div class='flex items-center gap-1.5 flex-wrap'>"
        + "<select data-fin-inv-st='" + escapeHtml(inv.id) + "' aria-label='Invoice status' class='fg-inp' style='width:auto;padding:0.18rem 1.7rem 0.18rem 0.45rem;font-size:0.74rem'>"
        + ["draft", "sent", "paid"].map(function (st) { return "<option value='" + st + "'" + (inv.status === st ? " selected" : "") + ">" + st + "</option>"; }).join("") + "</select>"
        + "<button type='button' data-fin-inv-pdf='" + escapeHtml(inv.id) + "' class='wb-btn wb-btn-sm'>PDF</button>"
        + "<button type='button' data-fin-del-inv='" + escapeHtml(inv.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("delete_btn")) + "</button>"
        + "</div></div></div>";
    }).join("") : ("<div class='mem-card'><p class='mem-card-copy'>" + escapeHtml(t("fin_inv_empty")) + "</p></div>");
  }
  bindFinanceDynamicButtons();
}

function bindFinanceDynamicButtons() {
  const bindDel = function (attr, prefix) {
    document.querySelectorAll("[" + attr + "]").forEach(function (b) {
      b.addEventListener("click", async function () {
        const r = await fetch(prefix + encodeURIComponent(b.getAttribute(attr) || ""), { method: "DELETE" }), d = await safeJson(r);
        if (r.ok && d && d.overview) { renderFinanceStudio(d.overview); setFinanceStatus(t("fin_deleted")); }
      });
    });
  };
  bindDel("data-fin-del-exp", "/api/finance/expenses/");
  bindDel("data-fin-del-sub", "/api/finance/subscriptions/");
  bindDel("data-fin-del-inv", "/api/finance/invoices/");
  document.querySelectorAll("[data-fin-inv-pdf]").forEach(function (b) {
    b.addEventListener("click", function () { window.location.href = "/api/finance/invoices/" + encodeURIComponent(b.getAttribute("data-fin-inv-pdf") || "") + "/pdf"; });
  });
  document.querySelectorAll("[data-fin-inv-st]").forEach(function (sel) {
    sel.addEventListener("change", async function () {
      const r = await fetch("/api/finance/invoices/" + encodeURIComponent(sel.getAttribute("data-fin-inv-st") || ""), { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: sel.value }) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { renderFinanceStudio(d.overview); setFinanceStatus(t("fin_saved")); }
    });
  });
}

async function loadFinanceOverview() {
  try { const r = await fetch("/api/finance"), d = await safeJson(r); if (r.ok && d) { renderFinanceStudio(d); } } catch (_e) {}
}

async function openFinanceStudio(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("finance_studio")) { if (typeof openModulesHub === "function") { openModulesHub(); } return; }
  const modal = document.getElementById("finance-modal");
  if (!modal) { return; }
  populateFinanceDocs(); setFinanceTab(tab || "expenses");
  await loadFinanceOverview();
  if (!modal.open) { modal.showModal(); }
}

function bindFinanceStudioUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-finance", mod: "finance_studio", label: t("fin_title"), sub: "Cleric · Receipts, Subscriptions & Invoices", kbd: "", run: function () { openFinanceStudio("expenses"); } }; });
  const modal = document.getElementById("finance-modal"), railBtn = document.getElementById("rail-finance-btn");
  if (railBtn) { railBtn.addEventListener("click", function () { openFinanceStudio("expenses"); }); }
  ["close-finance-modal", "fin-done-btn"].forEach(function (id) { const b = document.getElementById(id); if (b && modal) { b.addEventListener("click", function () { modal.close(); }); } });
  if (modal && !("closedBy" in HTMLDialogElement.prototype)) {
    let downOut = false;
    const isOut = function (ev) { const r = modal.getBoundingClientRect(); return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom; };
    modal.addEventListener("pointerdown", function (ev) { downOut = isOut(ev); });
    modal.addEventListener("pointerup", function (ev) { if (downOut && isOut(ev)) { modal.close(); } downOut = false; });
  }
  const tabs = Array.from(document.querySelectorAll("[data-fin-tab]"));
  tabs.forEach(function (btn, idx) {
    btn.addEventListener("click", function () { setFinanceTab(btn.getAttribute("data-fin-tab") || "expenses"); });
    btn.addEventListener("keydown", function (ev) {
      if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") { return; }
      const nxt = tabs[(idx + (ev.key === "ArrowRight" ? 1 : -1) + tabs.length) % tabs.length];
      if (nxt) { nxt.focus(); setFinanceTab(nxt.getAttribute("data-fin-tab") || "expenses"); }
    });
  });
  const expForm = document.getElementById("fin-exp-form");
  if (expForm) {
    expForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = {
        merchant: ((document.getElementById("fin-exp-merchant") || {}).value || "").trim(),
        amount: Number((document.getElementById("fin-exp-amount") || {}).value || 0),
        date: ((document.getElementById("fin-exp-date") || {}).value || "").trim(),
        currency: (document.getElementById("fin-exp-cur") || {}).value || "EUR",
        category: (document.getElementById("fin-exp-cat") || {}).value || "other",
        tax_deductible: Boolean((document.getElementById("fin-exp-ded") || {}).checked),
      };
      const r = await fetch("/api/finance/expenses", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { document.getElementById("fin-exp-merchant").value = ""; document.getElementById("fin-exp-amount").value = ""; renderFinanceStudio(d.overview); setFinanceStatus(t("fin_saved")); }
    });
  }
  const ocrForm = document.getElementById("fin-ocr-form");
  if (ocrForm) {
    ocrForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = { raw_text: ((document.getElementById("fin-ocr-text") || {}).value || "").trim(), source_doc_id: ((document.getElementById("fin-ocr-doc") || {}).value || "").trim() };
      const r = await fetch("/api/finance/expenses/parse-ocr", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { document.getElementById("fin-ocr-text").value = ""; renderFinanceStudio(d.overview); setFinanceStatus(t("fin_ocr_ok")); }
      else { setFinanceStatus((d && d.detail) || "OCR parse failed."); }
    });
  }
  const subForm = document.getElementById("fin-sub-form");
  if (subForm) {
    subForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = {
        name: ((document.getElementById("fin-sub-name") || {}).value || "").trim(),
        amount: Number((document.getElementById("fin-sub-amount") || {}).value || 0),
        cadence: (document.getElementById("fin-sub-cad") || {}).value || "monthly",
        currency: (document.getElementById("fin-sub-cur") || {}).value || "EUR",
        next_renewal: ((document.getElementById("fin-sub-ren") || {}).value || "").trim(),
      };
      const r = await fetch("/api/finance/subscriptions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { document.getElementById("fin-sub-name").value = ""; document.getElementById("fin-sub-amount").value = ""; renderFinanceStudio(d.overview); setFinanceStatus(t("fin_saved")); }
    });
  }
  const invForm = document.getElementById("fin-inv-form");
  if (invForm) {
    invForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const body = {
        sender_name: ((document.getElementById("fin-inv-sender") || {}).value || "").trim(),
        client_name: ((document.getElementById("fin-inv-client") || {}).value || "").trim(),
        due_date: ((document.getElementById("fin-inv-due") || {}).value || "").trim(),
        currency: (document.getElementById("fin-inv-cur") || {}).value || "EUR",
        tax_rate: Number((document.getElementById("fin-inv-tax") || {}).value || 0),
        items: [{ description: ((document.getElementById("fin-inv-desc") || {}).value || "").trim(), qty: Number((document.getElementById("fin-inv-qty") || {}).value || 1), unit_price: Number((document.getElementById("fin-inv-rate") || {}).value || 0) }],
      };
      const r = await fetch("/api/finance/invoices", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }), d = await safeJson(r);
      if (r.ok && d && d.overview) { document.getElementById("fin-inv-client").value = ""; document.getElementById("fin-inv-desc").value = ""; renderFinanceStudio(d.overview); setFinanceStatus(t("fin_saved")); }
    });
  }
  const pullBtn = document.getElementById("fin-pull-hrs-btn");
  if (pullBtn) {
    pullBtn.addEventListener("click", function () {
      const hrs = Number((financeOverview && financeOverview.tracked_impact_hours) || 0);
      const q = document.getElementById("fin-inv-qty");
      if (q && hrs > 0) { q.value = String(hrs); setFinanceStatus(t("fin_hrs_pulled", { h: hrs })); }
      else { setFinanceStatus(t("fin_hrs_none")); }
    });
  }
  const csvBtn = document.getElementById("fin-csv-btn");
  if (csvBtn) { csvBtn.addEventListener("click", function () { window.location.href = "/api/finance/export.csv"; }); }
}
"""
