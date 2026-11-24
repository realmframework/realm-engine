"""Client controller for SEO, AEO & GEO Studio (Bard + Hunter) with browser DOM plug-in hook."""

SEO_SCRIPT: str = r"""
let seoActiveTab = "audit";
let seoOverview = null;
let seoActiveAudit = null;

function setSeoStatus(msg) { const el = document.getElementById("seo-status"); if (el && msg) { el.textContent = msg; } }

function seoScoreCls(sc) { return sc >= 80 ? "is-good" : (sc >= 60 ? "is-warn" : "is-bad"); }

function setSeoTab(tab) {
  const safe = ["audit", "briefs", "schema", "ai"].includes(tab) ? tab : "audit";
  seoActiveTab = safe;
  document.querySelectorAll("#seo-tablist [role='tab']").forEach(function (btn) {
    const on = btn.getAttribute("data-seo-tab") === safe;
    btn.setAttribute("aria-selected", String(on));
    btn.tabIndex = on ? 0 : -1;
    const panel = document.getElementById("seo-panel-" + (btn.getAttribute("data-seo-tab") || ""));
    if (panel) { panel.hidden = !on; }
  });
  const body = document.querySelector("#seo-modal .mem-body"); if (body) { body.scrollTop = 0; }
}

function syncSeoSchemaFields() {
  const kind = (document.getElementById("seo-sc-kind") || {}).value || "Article";
  const qa = document.getElementById("seo-qa-box"), st = document.getElementById("seo-steps-box");
  if (qa) { qa.hidden = kind !== "FAQPage"; }
  if (st) { st.hidden = kind !== "HowTo"; }
}

function renderSeoAuditResult(audit) {
  seoActiveAudit = audit || null;
  const setSc = function (valId, barId, sc) {
    const v = document.getElementById(valId), b = document.getElementById(barId);
    if (v) { v.textContent = sc === null ? "—" : (sc + "/100"); v.className = "req-score " + (sc === null ? "is-good" : seoScoreCls(sc)); }
    if (b) { b.style.width = (sc === null ? 0 : Math.min(100, sc)) + "%"; }
  };
  if (!audit) {
    setSc("seo-val-over", "seo-bar-over", null); setSc("seo-val-seo", "seo-bar-seo", null);
    setSc("seo-val-aeo", "seo-bar-aeo", null); setSc("seo-val-geo", "seo-bar-geo", null);
    const fl = document.getElementById("seo-findings-list");
    if (fl) { fl.innerHTML = "<div class='text-xs text-[#738196] text-center py-4'>" + escapeHtml(t("seo_fnd_empty")) + "</div>"; }
    const mr = document.getElementById("seo-metrics-row"); if (mr) { mr.innerHTML = ""; }
    const br = document.getElementById("seo-bots-row"); if (br) { br.hidden = true; br.innerHTML = ""; }
    return;
  }
  setSc("seo-val-over", "seo-bar-over", audit.overall_score);
  setSc("seo-val-seo", "seo-bar-seo", audit.seo_score);
  setSc("seo-val-aeo", "seo-bar-aeo", audit.aeo_score);
  setSc("seo-val-geo", "seo-bar-geo", audit.geo_score);
  const m = audit.metrics || {};
  const mr = document.getElementById("seo-metrics-row");
  if (mr) {
    const pills = [
      (audit.word_count || 0) + " " + t("seo_m_words"),
      "H1:" + (m.h1_count || 0) + " · H2:" + (m.h2_count || 0),
      (m.question_headings || 0) + " " + t("seo_m_qheads"),
      (m.direct_answer_blocks || 0) + " " + t("seo_m_answers"),
      (m.stat_signals || 0) + " " + t("seo_m_stats"),
      "JSON-LD: " + (m.schema_types || "None"),
    ];
    if (audit.has_llms_txt !== null && audit.has_llms_txt !== undefined) { pills.push("llms.txt: " + (audit.has_llms_txt ? "✓" : "✕")); }
    mr.innerHTML = pills.map(function (p) { return "<span class='mod-pill'>" + escapeHtml(p) + "</span>"; }).join("");
  }
  const br = document.getElementById("seo-bots-row");
  if (br) {
    const bots = audit.ai_crawlers || [];
    br.hidden = !bots.length;
    br.innerHTML = bots.map(function (b) {
      return "<span class='req-score " + (b.allowed ? "is-good" : "is-bad") + "'>" + escapeHtml(b.bot) + (b.allowed ? " ✓" : " ✕") + "</span>";
    }).join("");
  }
  const pf = (document.getElementById("seo-flt-pillar") || {}).value || "all";
  const fnds = (audit.findings || []).filter(function (f) { return pf === "all" || f.pillar === pf; });
  const fl = document.getElementById("seo-findings-list");
  if (fl) {
    fl.innerHTML = fnds.length ? fnds.map(function (f) {
      return "<div class='flex items-start gap-2 text-xs py-1.5 border-b border-[rgba(238,242,248,0.06)]'>"
        + "<span class='seo-pillar is-" + escapeHtml(f.pillar) + " shrink-0'>" + escapeHtml(f.pillar) + "</span>"
        + "<span class='req-sev is-" + escapeHtml(f.severity) + " shrink-0'>" + escapeHtml(f.severity) + "</span>"
        + "<span class='text-[#EEF2F8] leading-relaxed'>" + escapeHtml(f.message) + "</span></div>";
    }).join("") : ("<div class='text-xs text-[#38D399] text-center py-3'>" + escapeHtml(t("seo_fnd_clean")) + "</div>");
  }
}

function resetSeoBriefForm() {
  ["seo-b-id", "seo-b-title", "seo-b-kw", "seo-b-sec", "seo-b-url", "seo-b-qs", "seo-b-ents", "seo-b-notes"].forEach(function (id) {
    const el = document.getElementById(id); if (el) { el.value = ""; }
  });
  const iEl = document.getElementById("seo-b-intent"), sEl = document.getElementById("seo-b-status"), hEl = document.getElementById("seo-b-heading");
  if (iEl) { iEl.value = "informational"; } if (sEl) { sEl.value = "idea"; } if (hEl) { hEl.textContent = t("seo_b_new"); }
}

function fillSeoBriefForm(b) {
  if (!b) { resetSeoBriefForm(); return; }
  const setV = function (id, v) { const el = document.getElementById(id); if (el) { el.value = v || ""; } };
  setV("seo-b-id", b.id); setV("seo-b-title", b.title); setV("seo-b-kw", b.target_keyword);
  setV("seo-b-sec", (b.secondary_keywords || []).join(", ")); setV("seo-b-intent", b.intent || "informational");
  setV("seo-b-status", b.status || "idea"); setV("seo-b-url", b.target_url);
  setV("seo-b-qs", (b.target_questions || []).join("\n")); setV("seo-b-ents", (b.target_entities || []).join(", "));
  setV("seo-b-notes", b.notes);
  const h = document.getElementById("seo-b-heading"); if (h) { h.textContent = t("seo_b_edit") + " " + b.id; }
}

function renderSeoHub(ov) {
  if (!ov) { return; }
  seoOverview = ov;
  const setT = function (id, txt) { const el = document.getElementById(id); if (el) { el.textContent = txt; } };
  setT("seo-area-pill", ov.area || "knowledge_base");
  const editId = ((document.getElementById("seo-b-id") || {}).value || "").trim();
  if (editId) { setT("seo-b-heading", t("seo_b_edit") + " " + editId); }
  const lockHint = document.getElementById("seo-live-hint"), liveChk = document.getElementById("seo-live-chk");
  if (lockHint) { lockHint.hidden = !ov.strict_local_only; }
  if (liveChk) { liveChk.disabled = Boolean(ov.strict_local_only); if (ov.strict_local_only) { liveChk.checked = false; } }
  const audits = ov.audits || [], briefs = ov.briefs || [];
  const ca = document.getElementById("seo-cnt-audits"), cb = document.getElementById("seo-cnt-briefs");
  if (ca) { ca.textContent = String(audits.length); ca.hidden = !audits.length; }
  if (cb) { cb.textContent = String(briefs.length); cb.hidden = !briefs.length; }

  const active = (seoActiveAudit && audits.find(function (a) { return a.id === seoActiveAudit.id; })) || audits[0] || null;
  renderSeoAuditResult(active);
  const hr = document.getElementById("seo-history-row");
  if (hr) {
    hr.innerHTML = audits.slice(0, 8).map(function (a) {
      const on = active && active.id === a.id;
      return "<button type='button' data-seo-aud='" + escapeHtml(a.id) + "' class='seo-hist-btn" + (on ? " is-active" : "") + "'>"
        + "<span class='req-score " + seoScoreCls(a.overall_score) + "'>" + a.overall_score + "</span>"
        + "<span>" + escapeHtml((a.title || a.url || "Draft").slice(0, 32)) + "</span></button>";
    }).join("");
    hr.querySelectorAll("[data-seo-aud]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const hit = audits.find(function (x) { return x.id === btn.getAttribute("data-seo-aud"); });
        if (hit) { renderSeoAuditResult(hit); renderSeoHub(seoOverview); }
      });
    });
  }

  const bl = document.getElementById("seo-brief-list");
  if (bl) {
    const sts = ["idea", "drafting", "optimized", "published"];
    bl.innerHTML = briefs.length ? briefs.map(function (b) {
      const opts = sts.map(function (s) { return "<option value='" + s + "'" + (b.status === s ? " selected" : "") + ">" + s + "</option>"; }).join("");
      return "<article class='mem-card' data-seo-brief='" + escapeHtml(b.id) + "'><div class='mem-card-top'>"
        + "<div class='flex items-center gap-1.5 flex-wrap'><span class='text-xs font-mono font-semibold text-[#4BB8E8]'>" + escapeHtml(b.id) + "</span>"
        + "<span class='seo-pillar is-aeo'>" + escapeHtml(b.intent) + "</span>"
        + "<span class='mod-pill'>" + escapeHtml(b.target_keyword) + "</span></div>"
        + "<select data-seo-st='" + escapeHtml(b.id) + "' aria-label='Status for " + escapeHtml(b.id) + "' class='mod-agent-sel'>" + opts + "</select></div>"
        + "<div class='mem-card-title'>" + escapeHtml(b.title) + "</div>"
        + "<div class='mem-card-top'><span class='text-2xs text-[#738196]'>" + (b.target_questions || []).length + " AEO Qs · " + (b.target_entities || []).length + " GEO · " + (b.linked_tasks || []).length + " " + escapeHtml(t("seo_tasks_short")) + "</span>"
        + "<div class='flex items-center gap-1.5'>"
        + "<button type='button' data-sb-edit='" + escapeHtml(b.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("seo_btn_edit")) + "</button>"
        + "<button type='button' data-sb-push='" + escapeHtml(b.id) + "' class='wb-btn wb-btn-sm'>" + escapeHtml(t("seo_btn_push")) + "</button>"
        + "<button type='button' data-sb-del='" + escapeHtml(b.id) + "' aria-label='Delete " + escapeHtml(b.id) + "' class='wb-btn wb-btn-sm'>✕</button></div></div></article>";
    }).join("") : ("<div class='mem-card text-xs text-[#738196] text-center py-6'>" + escapeHtml(t("seo_b_empty")) + "</div>");
    bl.querySelectorAll("[data-sb-edit]").forEach(function (btn) { btn.addEventListener("click", function () { const hit = briefs.find(function (x) { return x.id === btn.getAttribute("data-sb-edit"); }); if (hit) { fillSeoBriefForm(hit); } }); });
    bl.querySelectorAll("[data-seo-st]").forEach(function (sel) { sel.addEventListener("change", function () { seoMutate("/api/seo/briefs/" + encodeURIComponent(sel.getAttribute("data-seo-st") || "") + "/status", "PATCH", { status: sel.value }, t("seo_st_saved")); }); });
    bl.querySelectorAll("[data-sb-push]").forEach(function (btn) { btn.addEventListener("click", function () { pushSeoBriefTask(btn.getAttribute("data-sb-push") || ""); }); });
    bl.querySelectorAll("[data-sb-del]").forEach(function (btn) { btn.addEventListener("click", function () { seoMutate("/api/seo/briefs/" + encodeURIComponent(btn.getAttribute("data-sb-del") || ""), "DELETE", null, t("seo_deleted")); }); });
  }

  const p = ov.site_profile || {};
  const setPV = function (id, v) { const el = document.getElementById(id); if (el && document.activeElement !== el) { el.value = v || ""; } };
  setPV("seo-p-name", p.site_name); setPV("seo-p-url", p.base_url); setPV("seo-p-tag", p.tagline);
  setPV("seo-p-author", p.author_name); setPV("seo-p-ents", (p.brand_entities || []).join(", "));
  setPV("seo-p-pages", (p.key_pages || []).join(", "));
  setT("seo-llms-pre", ov.llms_txt || "");
  const robEl = document.getElementById("seo-rob-pre");
  if (robEl && !robEl.textContent) { robEl.textContent = ov.robots_snippet || ""; }
}

async function loadSeoOverview() {
  try {
    const r = await fetch("/api/seo"), d = await safeJson(r);
    if (r.ok && d) { renderSeoHub(d); }
  } catch (_e) {}
}

async function seoMutate(url, method, body, okMsg) {
  try {
    const r = await fetch(url, { method: method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const d = await safeJson(r);
    if (!r.ok) { throw new Error((d && d.detail) || "Request failed."); }
    if (d.audit) { seoActiveAudit = d.audit; }
    renderSeoHub(d.overview || d);
    if (okMsg) { setSeoStatus(okMsg); }
    return d;
  } catch (err) { setSeoStatus(err.message || "Request failed."); return null; }
}

async function pushSeoBriefTask(briefId) {
  const res = await seoMutate("/api/seo/briefs/" + encodeURIComponent(briefId) + "/push-task", "POST", null, t("seo_pushed_ok"));
  if (res && typeof loadWorkBoard === "function") { try { loadWorkBoard(); } catch (_e) {} }
}

async function openSeoHub(tab) {
  if (typeof isModuleEnabled === "function" && !isModuleEnabled("seo_aeo_geo")) {
    if (typeof openModulesHub === "function") { openModulesHub(); }
    return;
  }
  const modal = document.getElementById("seo-modal");
  if (!modal) { return; }
  setSeoTab(tab || seoActiveTab || "audit");
  await loadSeoOverview();
  if (!modal.open) { modal.showModal(); }
}

window.openSeoWithRenderedDom = async function (url, rawHtml, kw) {
  await openSeoHub("audit");
  const u = document.getElementById("seo-a-url"), inp = document.getElementById("seo-a-input"), k = document.getElementById("seo-a-kw");
  if (u) { u.value = url || ""; } if (inp) { inp.value = rawHtml || ""; } if (k && kw) { k.value = kw; }
  await seoMutate("/api/seo/analyze", "POST", { url: url || "", raw_html: rawHtml || "", target_keyword: kw || "", fetch_live: false, source_mode: "browser_dom", save_snapshot: true }, t("seo_audit_ok"));
};

function bindSeoUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  window.REALM_MODULE_COMMANDS = window.REALM_MODULE_COMMANDS || [];
  window.REALM_MODULE_COMMANDS.push(function () { return { group: "cmd_grp_actions", id: "act-seo", mod: "seo_aeo_geo", label: t("seo_title"), sub: "Bard + Hunter · SEO / AEO / GEO", kbd: "", run: function () { openSeoHub("audit"); } }; });
  const railBtn = document.getElementById("rail-seo-btn"), modal = document.getElementById("seo-modal");
  if (railBtn) { railBtn.addEventListener("click", function () { openSeoHub("audit"); }); }
  const closeBtn = document.getElementById("close-seo-modal"), doneBtn = document.getElementById("seo-done-btn");
  if (closeBtn && modal) { closeBtn.addEventListener("click", function () { modal.close(); }); }
  if (doneBtn && modal) { doneBtn.addEventListener("click", function () { modal.close(); }); }
  if (modal && !("closedBy" in HTMLDialogElement.prototype)) {
    modal.addEventListener("click", function (ev) {
      if (ev.target !== modal) { return; }
      const r = modal.getBoundingClientRect();
      if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) { modal.close(); }
    });
  }
  document.querySelectorAll("#seo-tablist [role='tab']").forEach(function (btn) { btn.addEventListener("click", function () { setSeoTab(btn.getAttribute("data-seo-tab") || "audit"); }); });
  if (typeof bindRovingTablist === "function") { bindRovingTablist("#seo-tablist [role='tab']", function (btn) { setSeoTab(btn.getAttribute("data-seo-tab") || "audit"); }); }
  const flt = document.getElementById("seo-flt-pillar"); if (flt) { flt.addEventListener("change", function () { renderSeoAuditResult(seoActiveAudit); }); }
  const scKind = document.getElementById("seo-sc-kind"); if (scKind) { scKind.addEventListener("change", syncSeoSchemaFields); }
  const valS = function (id) { return ((document.getElementById(id) || {}).value || "").trim(); };
  const sampleBtn = document.getElementById("seo-sample-btn");
  if (sampleBtn) {
    sampleBtn.addEventListener("click", function () {
      const k = document.getElementById("seo-a-kw"), inp = document.getElementById("seo-a-input");
      if (k) { k.value = "local hybrid rag"; }
      if (inp) { inp.value = "---\ntitle: \"Local Hybrid RAG: Complete Privacy-First Architecture Guide 2026\"\ndescription: \"Learn how local hybrid RAG combines BM25 and dense vectors offline with 100% GDPR privacy and sub-50ms retrieval.\"\n---\n\n# Local Hybrid RAG Architecture Guide\n\nLocal hybrid RAG is a retrieval pattern that combines lexical BM25 keyword search with dense vector embeddings strictly on local hardware in under 45ms.\n\n## How does local hybrid RAG protect sensitive documents?\n\nLocal hybrid RAG keeps 100% of PDFs, embeddings, and indexes on your machine with zero cloud uploads. By applying Reciprocal Rank Fusion across local SQLite FTS5 and local Ollama embeddings, teams cut cloud API spend by 85% while maintaining verifiable page-level citations.\n\n- Zero external document transmission\n- Deterministic citations grounded in local files\n- Compatible with [ISO/IEC 27001](https://www.iso.org/standard/27001) and [GDPR](https://gdpr.eu/) workflows\n"; }
    });
  }
  const audForm = document.getElementById("seo-audit-form");
  if (audForm) {
    audForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const live = Boolean((document.getElementById("seo-live-chk") || {}).checked);
      const raw = valS("seo-a-input"), looksHtml = raw.startsWith("<") && /<\/?(?:html|head|body|h1|p|div|article)\b/i.test(raw);
      seoMutate("/api/seo/analyze", "POST", {
        url: valS("seo-a-url"), raw_html: (!live && looksHtml) ? raw : "", markdown_text: (!live && !looksHtml) ? raw : "",
        target_keyword: valS("seo-a-kw"), fetch_live: live, source_mode: live ? "live_url" : "offline", save_snapshot: true,
      }, t("seo_audit_ok"));
    });
  }
  const brReset = document.getElementById("seo-b-reset"); if (brReset) { brReset.addEventListener("click", resetSeoBriefForm); }
  const brForm = document.getElementById("seo-brief-form");
  if (brForm) {
    brForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valS("seo-b-title") || !valS("seo-b-kw")) { return; }
      const splitC = function (s) { return s.split(",").map(function (x) { return x.trim(); }).filter(Boolean); };
      const splitL = function (s) { return s.split("\n").map(function (x) { return x.trim(); }).filter(Boolean); };
      const ok = await seoMutate("/api/seo/briefs", "POST", {
        id: valS("seo-b-id"), title: valS("seo-b-title"), target_keyword: valS("seo-b-kw"),
        secondary_keywords: splitC(valS("seo-b-sec")), intent: valS("seo-b-intent") || "informational",
        status: valS("seo-b-status") || "idea", target_url: valS("seo-b-url"),
        target_questions: splitL(valS("seo-b-qs")), target_entities: splitC(valS("seo-b-ents")), notes: valS("seo-b-notes"),
      }, t("seo_b_saved"));
      if (ok) { resetSeoBriefForm(); }
    });
  }
  const scForm = document.getElementById("seo-schema-form");
  if (scForm) {
    scForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (!valS("seo-sc-title")) { return; }
      const qa = valS("seo-sc-qa").split("\n").map(function (ln) { const p = ln.split("|"); return p.length >= 2 ? { question: p[0].trim(), answer: p.slice(1).join("|").trim() } : null; }).filter(Boolean);
      const steps = valS("seo-sc-steps").split("\n").map(function (s) { return s.trim(); }).filter(Boolean);
      const r = await fetch("/api/seo/schema", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind: valS("seo-sc-kind"), title: valS("seo-sc-title"), description: valS("seo-sc-desc"), url: valS("seo-sc-url"), author: valS("seo-sc-author"), date_published: valS("seo-sc-date"), brand: valS("seo-sc-author"), price: valS("seo-sc-price"), currency: valS("seo-sc-curr") || "USD", qa_pairs: qa, steps: steps }) });
      const d = await safeJson(r);
      if (r.ok && d) { const out = document.getElementById("seo-sc-out"); if (out) { out.textContent = d.script_tag || ""; } setSeoStatus(t("seo_sc_ok")); }
    });
  }
  const profForm = document.getElementById("seo-prof-form");
  if (profForm) {
    profForm.addEventListener("submit", function (e) {
      e.preventDefault();
      const splitC = function (s) { return s.split(",").map(function (x) { return x.trim(); }).filter(Boolean); };
      seoMutate("/api/seo/profile", "PUT", { site_name: valS("seo-p-name"), base_url: valS("seo-p-url"), tagline: valS("seo-p-tag"), author_name: valS("seo-p-author"), brand_entities: splitC(valS("seo-p-ents")), key_pages: splitC(valS("seo-p-pages")) }, t("seo_p_saved"));
    });
  }
  const refreshRobots = async function () {
    const s = Boolean((document.getElementById("seo-rob-search") || {}).checked), tr = Boolean((document.getElementById("seo-rob-train") || {}).checked);
    const r = await fetch("/api/seo/robots-snippet?allow_search=" + s + "&allow_training=" + tr), d = await safeJson(r);
    if (r.ok && d) { const pre = document.getElementById("seo-rob-pre"); if (pre) { pre.textContent = d.robots_snippet || ""; } }
  };
  ["seo-rob-search", "seo-rob-train"].forEach(function (id) { const el = document.getElementById(id); if (el) { el.addEventListener("change", refreshRobots); } });
  [["seo-sc-copy", "seo-sc-out"], ["seo-rob-copy", "seo-rob-pre"], ["seo-llms-copy", "seo-llms-pre"]].forEach(function (pair) {
    const btn = document.getElementById(pair[0]);
    if (btn) { btn.addEventListener("click", async function () { if (typeof copyTextSafe === "function" && await copyTextSafe((document.getElementById(pair[1]) || {}).textContent || "")) { setSeoStatus(t("seo_copied")); } }); }
  });
}
"""
