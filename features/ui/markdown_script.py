"""XSS-safe Markdown renderer with fenced code, tables, blockquotes, equations, and vault links."""

MARKDOWN_SCRIPT: str = r"""
function safeMarkdownHref(raw) {
  const url = String(raw || "").trim();
  if (!url || /[\u0000-\u001f"'<>`]/.test(url) || /^(?:javascript|data|vbscript|file|mailto|tel):/i.test(url)) { return null; }
  if (/^https?:\/\//i.test(url)) { return { kind: "external", href: url }; }
  if (url.startsWith("#") || url.startsWith("//") || /^[a-z][a-z0-9+.-]*:/i.test(url)) { return null; }
  if (/^[./A-Za-z0-9_%@+-](?:[./A-Za-z0-9_%@+ -]*[A-Za-z0-9_+-])?(?:#[^#]*)?$/.test(url)) { return { kind: "guide", href: url }; }
  return null;
}
function resolveRelativeGuideId(currentDocId, relativeHref) {
  let cleanHref = String(relativeHref || "").split("#")[0].trim();
  try { cleanHref = decodeURIComponent(cleanHref); } catch (_e) {}
  cleanHref = cleanHref.replace(/^\/+/, "").replace(/\.md$/i, "");
  const parts = String(currentDocId || "").split("::").pop().split("/");
  parts.pop();
  for (const seg of cleanHref.split("/")) {
    if (!seg || seg === ".") { continue; }
    if (seg === "..") { parts.pop(); } else { parts.push(seg); }
  }
  const areaPrefix = String(currentDocId || "").includes("::") ? String(currentDocId).split("::")[0] + "::" : "";
  return areaPrefix + parts.join("/");
}
function resolveRelativeWorkspacePath(currentDocId, relativeHref) {
  let cleanHref = String(relativeHref || "").split("#")[0].trim();
  try { cleanHref = decodeURIComponent(cleanHref); } catch (_e) {}
  const hadLeadingSlash = cleanHref.startsWith("/");
  cleanHref = cleanHref.replace(/^\/+/, "");
  const parts = hadLeadingSlash ? [] : String(currentDocId || "").split("::").pop().split("/");
  if (!hadLeadingSlash) { parts.pop(); }
  for (const seg of cleanHref.split("/")) {
    if (!seg || seg === ".") { continue; }
    if (seg === "..") { parts.pop(); } else { parts.push(seg); }
  }
  return parts.join("/");
}
function findGuideForMarkdownLink(list, currentDocId, rawHref) {
  if (!Array.isArray(list) || !list.length) { return null; }
  const targetId = resolveRelativeGuideId(currentDocId, rawHref);
  const relPath = resolveRelativeWorkspacePath(currentDocId, rawHref);
  const lowId = targetId.toLowerCase(), lowRel = relPath.toLowerCase();
  const stemRel = lowRel.replace(/\.[^./]+$/, "");
  const baseName = lowRel.split("/").pop() || "";
  const curArea = String(currentDocId || "").includes("::") ? String(currentDocId).split("::")[0] : "";
  const guideRel = function (g) {
    const fn = typeof ftFileNameOf === "function" ? ftFileNameOf(g) : (g.file_path ? String(g.file_path).split("/").pop() : (g.doc_id || ""));
    return (g.subfolder ? (g.subfolder + "/" + fn) : fn).toLowerCase();
  };
  return list.find(function (g) { return g.doc_id === targetId; })
    || list.find(function (g) { return (!curArea || g.area === curArea) && guideRel(g) === lowRel; })
    || list.find(function (g) { return guideRel(g) === lowRel; })
    || list.find(function (g) { return String(g.doc_id || "").toLowerCase() === lowId || String(g.doc_id || "").toLowerCase().endsWith("/" + stemRel); })
    || list.find(function (g) { return baseName && guideRel(g).endsWith("/" + baseName); })
    || list.find(function (g) { return baseName && guideRel(g) === baseName; })
    || null;
}
function formatInline(rawText) {
  const codeSpans = [];
  let text = String(rawText || "").replace(/\u0000/g, "").replace(/`([^`\n]+)`/g, function (_m, code) {
    const idx = codeSpans.push("<code class='md-code-inline'>" + escapeHtml(code) + "</code>") - 1;
    return "\u0000C" + idx + "\u0000";
  });
  const linkSpans = [];
  text = text.replace(/\[\[([^\]|]+?)(?:\|([^\]]+))?\]\]/g, function (_m, target, alias) {
    const safe = safeMarkdownHref(target.trim());
    if (!safe || safe.kind !== "guide") { return alias || target; }
    const html = "<button type='button' data-md-doc='" + escapeHtml(safe.href) + "' class='md-link'>" + escapeHtml((alias || target).trim()) + "</button>";
    return "\u0000L" + (linkSpans.push(html) - 1) + "\u0000";
  });
  text = text.replace(/\[([^\]]+)\]\(([^)\n]+)\)/g, function (_m, label, href) {
    const safe = safeMarkdownHref(href.trim().split(/\s+"/)[0]);
    if (!safe) { return label; }
    const renderedLabel = escapeHtml(label);
    const html = safe.kind === "external"
      ? "<a href='" + escapeHtml(safe.href) + "' target='_blank' rel='noopener noreferrer' class='md-link'>" + renderedLabel + " ↗</a>"
      : "<button type='button' data-md-doc='" + escapeHtml(safe.href) + "' class='md-link'>" + renderedLabel + "</button>";
    const idx = linkSpans.push(html) - 1;
    return "\u0000L" + idx + "\u0000";
  });
  let escaped = escapeHtml(text);
  escaped = escaped.replace(/\*\*([^*]+)\*\*/g, "<strong class='text-[#EEF2F8] font-semibold'>$1</strong>");
  escaped = escaped.replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, "$1<em class='text-[#EEF2F8]/90 italic'>$2</em>");
  escaped = escaped.replace(/(^|[\s(])_([^_\n]+)_(?=$|[\s.,;:!?)\]])/g, "$1<em class='text-[#EEF2F8]/90 italic'>$2</em>");
  return escaped.replace(/\u0000([LC])(\d+)\u0000/g, function (_m, kind, i) {
    return (kind === "L" ? linkSpans : codeSpans)[Number(i)] || "";
  });
}
function parseTableRow(line) {
  return line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map(function (cell) { return cell.trim(); });
}
function isTableSeparator(line) {
  const cells = parseTableRow(line);
  return cells.length > 0 && cells.every(function (c) { return /^:?-{3,}:?$/.test(c); });
}
function renderMarkdownTable(lines) {
  const headers = parseTableRow(lines[0]), rows = lines.slice(2).map(parseTableRow);
  const thead = "<thead><tr>" + headers.map(function (h) { return "<th>" + formatInline(h) + "</th>"; }).join("") + "</tr></thead>";
  const tbody = "<tbody>" + rows.map(function (r) {
    return "<tr>" + headers.map(function (_h, i) { return "<td>" + formatInline(r[i] || "") + "</td>"; }).join("") + "</tr>";
  }).join("") + "</tbody>";
  return "<div class='md-table-wrap'><table class='md-table'>" + thead + tbody + "</table></div>";
}
function formatMarkdown(raw, stripFooter, baseHeading) {
  let cleaned = String(raw || "").replace(/\r\n?/g, "\n");
  if (stripFooter) {
    cleaned = cleaned.replace(/\n+[ \t]*(?:\*\*|#{1,3}[ \t]*)?(?:Sources|Cited Sources|References|Knowledge Gap)[ \t]*(?:\*\*)?[ \t]*:[\s\S]*$/i, "");
  }
  cleaned = cleaned.trim();
  if (!cleaned) { return ""; }
  const hBase = Math.max(2, Math.min(5, Number(baseHeading) || 2));
  const lines = cleaned.split("\n"), out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i], trimmed = line.trim();
    if (!trimmed) { i++; continue; }
    if (/^```/.test(trimmed)) {
      const lang = trimmed.slice(3).trim(), buf = [];
      i++;
      while (i < lines.length && !/^```/.test(lines[i].trim())) { buf.push(lines[i]); i++; }
      if (i < lines.length) { i++; }
      const label = lang ? "<div class='md-pre-lang'>" + escapeHtml(lang) + "</div>" : "";
      out.push("<div class='md-pre-wrap'>" + label + "<pre class='md-pre'><code>" + escapeHtml(buf.join("\n")) + "</code></pre></div>");
      continue;
    }
    if (trimmed === "$$") {
      const buf = []; i++;
      while (i < lines.length && lines[i].trim() !== "$$") { buf.push(lines[i]); i++; }
      if (i < lines.length) { i++; }
      out.push("<div class='md-math'><code>" + escapeHtml(buf.join("\n").trim()) + "</code></div>");
      continue;
    }
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) { out.push("<hr class='md-hr'/>"); i++; continue; }
    const heading = trimmed.match(/^(#{1,4})\s+(.*)$/);
    if (heading) {
      const level = heading[1].length, cls = level <= 2 ? "text-lg font-semibold text-[#EEF2F8] mt-3 mb-1" : "text-base font-semibold text-[#EEF2F8] mt-3 mb-0.5";
      const hTag = "h" + Math.min(6, hBase + level - 1);
      out.push("<" + hTag + " class='" + cls + "'>" + formatInline(heading[2]) + "</" + hTag + ">");
      i++; continue;
    }
    if (trimmed.startsWith(">")) {
      const qLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) { qLines.push(lines[i].trim().replace(/^>\s?/, "")); i++; }
      out.push("<blockquote class='md-quote'>" + qLines.map(formatInline).join("<br/>") + "</blockquote>");
      continue;
    }
    if (trimmed.includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1])) {
      const tLines = [lines[i], lines[i + 1]]; i += 2;
      while (i < lines.length && lines[i].trim() && lines[i].includes("|")) { tLines.push(lines[i]); i++; }
      out.push(renderMarkdownTable(tLines));
      continue;
    }
    if (/^\s*(?:[-*+]|\d+\.)\s+/.test(line)) {
      const items = [];
      let isOrdered = false, firstSet = false;
      while (i < lines.length) {
        const cur = lines[i];
        if (!cur.trim()) {
          if (i + 1 < lines.length && /^\s*(?:[-*+]|\d+\.)\s+/.test(lines[i + 1])) { i++; continue; }
          break;
        }
        const m = cur.match(/^(\s*)(?:([-*+])|(\d+\.))\s+(.*)$/);
        if (!m) { break; }
        if (!firstSet) { isOrdered = Boolean(m[3]); firstSet = true; }
        const depth = Math.min(3, Math.floor(m[1].length / 2)), marker = m[3] || "•";
        items.push("<li class='md-list-item' style='padding-inline-start:" + (depth * 1.1) + "rem'><span class='md-list-marker' aria-hidden='true'>" + escapeHtml(marker) + "</span><span class='flex-1 leading-relaxed'>" + formatInline(m[4]) + "</span></li>");
        i++;
      }
      const listTag = isOrdered ? "ol" : "ul";
      out.push("<" + listTag + " role='list' class='md-list'>" + items.join("") + "</" + listTag + ">");
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !/^(```|\$\$|#{1,4}\s|>|[-*+]\s|\d+\.\s|-{3,}$|\*{3,}$)/.test(lines[i].trim())) {
      if (lines[i].includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1])) { break; }
      para.push(lines[i].trim()); i++;
    }
    if (para.length) { out.push("<p class='md-p'>" + para.map(formatInline).join(" ") + "</p>"); }
    else { i++; }
  }
  return out.join("");
}
let mdLinkMenuTarget = null, mdLinkMenuOpenedAt = 0;
function showMdLinkHover(urlText, hintText) {
  const bar = document.getElementById("md-link-hover-bar"), uEl = document.getElementById("md-link-hover-url"), hEl = document.getElementById("md-link-hover-hint");
  if (!bar || !uEl) { return; }
  uEl.textContent = String(urlText || "");
  if (hEl) { hEl.textContent = hintText ? ("· " + hintText) : ""; }
  bar.hidden = !urlText;
}
function hideMdLinkHover() {
  const bar = document.getElementById("md-link-hover-bar");
  if (bar) { bar.hidden = true; }
}
function openExternalBrowserUrl(url) {
  const clean = String(url || "").trim();
  if (!/^https?:\/\//i.test(clean)) { return; }
  if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.open_external_url === "function") {
    try { window.pywebview.api.open_external_url(clean); return; } catch (_e) {}
  }
  window.open(clean, "_blank", "noopener,noreferrer");
}
function openLinkInBuiltInBrowser(url) {
  const clean = String(url || "").trim();
  if (!/^https?:\/\//i.test(clean)) { return; }
  const canBuiltin = typeof openBrowserHub === "function" && (typeof IS_EMBED === "undefined" || !IS_EMBED) && (typeof isModuleEnabled !== "function" || isModuleEnabled("browser_pilot"));
  if (!canBuiltin) { openExternalBrowserUrl(clean); return; }
  const isLoopback = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:\d+)?(\/|$)/i.test(clean);
  if (!isLoopback && typeof localOnly === "function" && localOnly()) {
    if (typeof showToast === "function") { showToast("Local-Only Lock is ON — use ⌘+Click or right-click to open in External Browser.", 3800); }
    return;
  }
  openBrowserHub(clean, { newTab: true, allowLoopback: isLoopback });
}
function openMdLinkContextMenu(info, point) {
  const pop = document.getElementById("md-link-context-menu");
  if (!pop || !info) { return; }
  if (Date.now() - mdLinkMenuOpenedAt < 120) { return; }
  mdLinkMenuOpenedAt = Date.now();
  mdLinkMenuTarget = info;
  const isExt = info.kind === "external";
  const bIn = document.getElementById("mlm-open-builtin"), bPriv = document.getElementById("mlm-open-private"), bExt = document.getElementById("mlm-open-external"), bTab = document.getElementById("mlm-open-tab");
  if (bIn) { bIn.hidden = !isExt; }
  if (bPriv) { bPriv.hidden = !isExt; }
  if (bExt) { bExt.hidden = !isExt; }
  if (bTab) { bTab.hidden = isExt; }
  hideMdLinkHover();
  if (typeof idePositionPopoverAt === "function") { idePositionPopoverAt(pop, null, point); }
  const firstBtn = pop.querySelector("button:not([hidden]):not([disabled])");
  if (firstBtn && firstBtn.focus) { try { firstBtn.focus({ preventScroll: true }); } catch (_e) {} }
}
function bindMdLinkMenuTrigger(el, info) {
  el.addEventListener("contextmenu", function (event) {
    event.preventDefault(); event.stopPropagation();
    const pt = (event.clientX || event.clientY) ? { x: event.clientX, y: event.clientY } : (function () { const r = el.getBoundingClientRect(); return { x: Math.round(r.left), y: Math.round(r.bottom + 4) }; })();
    setTimeout(function () { openMdLinkContextMenu(info, pt); }, 0);
  });
  el.addEventListener("pointerup", function (event) {
    if (event.button === 2) {
      event.preventDefault(); event.stopPropagation();
      openMdLinkContextMenu(info, { x: event.clientX, y: event.clientY });
    }
  });
}
function bindMdLinkContextMenu() {
  const pop = document.getElementById("md-link-context-menu");
  if (!pop || pop.dataset.mdMenuBound) { return; }
  pop.dataset.mdMenuBound = "1";
  pop.querySelectorAll("[data-mlm-act]").forEach(function (btn) {
    btn.addEventListener("click", async function () {
      const act = btn.getAttribute("data-mlm-act") || "", info = mdLinkMenuTarget;
      if (typeof safeHidePopover === "function") { safeHidePopover(pop); }
      if (!info) { return; }
      if (act === "builtin" && info.url) { openLinkInBuiltInBrowser(info.url); }
      else if (act === "private" && info.url && typeof openBrowserHub === "function") { openBrowserHub(info.url, { newTab: true, private: true, allowLoopback: true }); }
      else if (act === "external" && info.url) { openExternalBrowserUrl(info.url); }
      else if (act === "tab" && info.openInternal) { info.openInternal(); }
      else if (act === "copy") {
        const txt = info.url || info.display || "";
        const ok = typeof copyTextSafe === "function" ? await copyTextSafe(txt) : false;
        if (ok && typeof showToast === "function") { showToast("Copied: " + txt, 2200); }
      }
    });
  });
}
function bindMarkdownLinks(root, currentDocId, previousTag) {
  if (!root) { return; }
  const openInternalHref = async function (rawHref) {
    const version = areaVersion;
    try {
      const list = allGuides.length ? allGuides : await loadGuidesCatalog(null);
      if (version !== areaVersion) { return; }
      const target = findGuideForMarkdownLink(list, currentDocId, rawHref);
      if (target) {
        if (typeof openFileInCenterTab === "function" && (typeof IS_EMBED === "undefined" || !IS_EMBED)) {
          if (typeof closeAllCanvasSurfaces === "function" && !await closeAllCanvasSurfaces()) { return; }
          await openFileInCenterTab(target.doc_id, { pin: true });
        } else {
          await renderGuideReader(target, previousTag);
        }
      } else { showToast(t("toast_doc_not_found", { id: rawHref })); }
    } catch (_e) { showToast(t("toast_doc_open_err")); }
  };
  root.querySelectorAll("[data-md-doc]").forEach(function (button) {
    if (button.dataset.mdBound) { return; }
    button.dataset.mdBound = "1";
    const rawHref = button.getAttribute("data-md-doc") || "";
    const resolved = resolveRelativeWorkspacePath(currentDocId, rawHref) || rawHref;
    const onShow = function () { showMdLinkHover(resolved, "Open in tab"); };
    button.addEventListener("mouseenter", onShow);
    button.addEventListener("focus", onShow);
    button.addEventListener("mouseleave", hideMdLinkHover);
    button.addEventListener("blur", hideMdLinkHover);
    button.addEventListener("click", function (event) { event.preventDefault(); event.stopPropagation(); hideMdLinkHover(); openInternalHref(rawHref); });
    bindMdLinkMenuTrigger(button, { kind: "guide", display: resolved, openInternal: function () { openInternalHref(rawHref); } });
  });
  root.querySelectorAll("a.md-link[href]").forEach(function (anchor) {
    if (anchor.dataset.mdBound) { return; }
    anchor.dataset.mdBound = "1";
    const href = anchor.getAttribute("href") || "";
    if (!/^https?:\/\//i.test(href)) { return; }
    const isMac = /mac/i.test(navigator.platform || navigator.userAgent || "");
    const modHint = (isMac ? "⌘" : "Ctrl") + "+Click external";
    const onShow = function () { showMdLinkHover(href, "Built-in Browser · " + modHint); };
    anchor.addEventListener("mouseenter", onShow);
    anchor.addEventListener("focus", onShow);
    anchor.addEventListener("mouseleave", hideMdLinkHover);
    anchor.addEventListener("blur", hideMdLinkHover);
    anchor.addEventListener("click", function (event) {
      event.preventDefault(); event.stopPropagation(); hideMdLinkHover();
      if (event.metaKey || event.ctrlKey) { openExternalBrowserUrl(href); }
      else { openLinkInBuiltInBrowser(href); }
    });
    bindMdLinkMenuTrigger(anchor, { kind: "external", url: href, display: href });
  });
}
"""
