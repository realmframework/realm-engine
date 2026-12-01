"""VS Code-style Center Diff Tab: Side-by-Side & Inline Git Diff with Word-Level Highlights."""

DIFF_TAB_SCRIPT: str = r"""
const GD_DIFF_SVG = "<svg class='ft-icon' aria-hidden='true' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'><path d='M12 3v18M4 9h6M7 6v6M14 15h6'/></svg>";

function gdComputeOps(leftText, rightText) {
  const a = leftText === "" ? [] : String(leftText).replace(/\r\n?/g, "\n").split("\n");
  const b = rightText === "" ? [] : String(rightText).replace(/\r\n?/g, "\n").split("\n");
  const n = a.length, m = b.length;
  if (n + m > 2200) {
    const out = [];
    let i = 0, j = 0;
    while (i < n || j < m) {
      if (i < n && j < m && a[i] === b[j]) { out.push({ t: "eq", l: a[i], r: b[j], ln: i + 1, rn: j + 1 }); i++; j++; }
      else if (i < n && j < m) { out.push({ t: "chg", l: a[i], r: b[j], ln: i + 1, rn: j + 1 }); i++; j++; }
      else if (i < n) { out.push({ t: "del", l: a[i], r: null, ln: i + 1, rn: null }); i++; }
      else { out.push({ t: "add", l: null, r: b[j], ln: null, rn: j + 1 }); j++; }
    }
    return out;
  }
  const dp = new Array(n + 1);
  for (let i = 0; i <= n; i++) { dp[i] = new Int32Array(m + 1); }
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      dp[i][j] = a[i] === b[j] ? (dp[i + 1][j + 1] + 1) : (dp[i + 1][j] >= dp[i][j + 1] ? dp[i + 1][j] : dp[i][j + 1]);
    }
  }
  const raw = [];
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) { raw.push({ t: "eq", l: a[i], r: b[j], ln: i + 1, rn: j + 1 }); i++; j++; }
    else if (dp[i + 1][j] >= dp[i][j + 1]) { raw.push({ t: "del", l: a[i], ln: i + 1 }); i++; }
    else { raw.push({ t: "add", r: b[j], rn: j + 1 }); j++; }
  }
  while (i < n) { raw.push({ t: "del", l: a[i], ln: i + 1 }); i++; }
  while (j < m) { raw.push({ t: "add", r: b[j], rn: j + 1 }); j++; }
  const rows = [];
  for (let k = 0; k < raw.length;) {
    if (raw[k].t === "eq") { rows.push(raw[k]); k++; continue; }
    const dels = [], adds = [];
    while (k < raw.length && raw[k].t !== "eq") {
      if (raw[k].t === "del") { dels.push(raw[k]); } else { adds.push(raw[k]); }
      k++;
    }
    const maxLen = Math.max(dels.length, adds.length);
    for (let p = 0; p < maxLen; p++) {
      const d = dels[p], ad = adds[p];
      if (d && ad) { rows.push({ t: "chg", l: d.l, r: ad.r, ln: d.ln, rn: ad.rn }); }
      else if (d) { rows.push({ t: "del", l: d.l, r: null, ln: d.ln, rn: null }); }
      else { rows.push({ t: "add", l: null, r: ad.r, ln: null, rn: ad.rn }); }
    }
  }
  return rows;
}

function gdHighlightPair(oldLine, newLine) {
  const a = String(oldLine || ""), b = String(newLine || "");
  if (a === b) { const e = escapeHtml(a); return { l: e, r: e }; }
  let pre = 0, aEnd = a.length, bEnd = b.length;
  while (pre < aEnd && pre < bEnd && a[pre] === b[pre]) { pre++; }
  while (aEnd > pre && bEnd > pre && a[aEnd - 1] === b[bEnd - 1]) { aEnd--; bEnd--; }
  const lHtml = escapeHtml(a.slice(0, pre)) + (aEnd > pre ? ("<mark class='gd-tok-del'>" + escapeHtml(a.slice(pre, aEnd)) + "</mark>") : "") + escapeHtml(a.slice(aEnd));
  const rHtml = escapeHtml(b.slice(0, pre)) + (bEnd > pre ? ("<mark class='gd-tok-add'>" + escapeHtml(b.slice(pre, bEnd)) + "</mark>") : "") + escapeHtml(b.slice(bEnd));
  return { l: lHtml, r: rHtml };
}

function gdBuildSideBySideHtml(rows) {
  let adds = 0, dels = 0, hunkIdx = 0, inChg = false;
  const cells = rows.map(function (row) {
    const isChg = row.t !== "eq";
    const hAttr = (isChg && !inChg) ? (" data-gd-hunk='" + (hunkIdx++) + "'") : "";
    inChg = isChg;
    if (row.t === "eq") {
      const code = escapeHtml(row.l || "") || " ";
      return "<div class='gd-pane-cell gd-pane-left'><span class='gd-ln'>" + row.ln + "</span><span class='gd-sig'></span><span class='gd-code'>" + code + "</span></div>"
        + "<div class='gd-pane-cell'><span class='gd-ln'>" + row.rn + "</span><span class='gd-sig'></span><span class='gd-code'>" + code + "</span></div>";
    }
    if (row.t === "chg") {
      adds++; dels++;
      const hl = gdHighlightPair(row.l, row.r);
      return "<div class='gd-pane-cell gd-pane-left gd-row-del'" + hAttr + "><span class='gd-ln'>" + row.ln + "</span><span class='gd-sig'>−</span><span class='gd-code'>" + (hl.l || " ") + "</span></div>"
        + "<div class='gd-pane-cell gd-row-add'><span class='gd-ln'>" + row.rn + "</span><span class='gd-sig'>+</span><span class='gd-code'>" + (hl.r || " ") + "</span></div>";
    }
    if (row.t === "del") {
      dels++;
      return "<div class='gd-pane-cell gd-pane-left gd-row-del'" + hAttr + "><span class='gd-ln'>" + row.ln + "</span><span class='gd-sig'>−</span><span class='gd-code'>" + (escapeHtml(row.l || "") || " ") + "</span></div>"
        + "<div class='gd-pane-cell gd-row-pad'><span class='gd-ln'></span><span class='gd-sig'></span><span class='gd-code'> </span></div>";
    }
    adds++;
    return "<div class='gd-pane-cell gd-pane-left gd-row-pad'" + hAttr + "><span class='gd-ln'></span><span class='gd-sig'></span><span class='gd-code'> </span></div>"
      + "<div class='gd-pane-cell gd-row-add'><span class='gd-ln'>" + row.rn + "</span><span class='gd-sig'>+</span><span class='gd-code'>" + (escapeHtml(row.r || "") || " ") + "</span></div>";
  }).join("");
  return { html: "<div class='gd-split-grid'>" + cells + "</div>", adds: adds, dels: dels, hunks: hunkIdx };
}

function gdBuildInlineHtml(rows) {
  let adds = 0, dels = 0, hunkIdx = 0, inChg = false;
  const lines = [];
  rows.forEach(function (row) {
    const isChg = row.t !== "eq";
    const hAttr = (isChg && !inChg) ? (" data-gd-hunk='" + (hunkIdx++) + "'") : "";
    inChg = isChg;
    if (row.t === "eq") {
      lines.push("<div class='gd-inline-row'><span class='gd-ln'>" + row.ln + "</span><span class='gd-ln'>" + row.rn + "</span><span class='gd-sig'></span><span class='gd-code'>" + (escapeHtml(row.l || "") || " ") + "</span></div>");
    } else if (row.t === "chg") {
      dels++; adds++;
      const hl = gdHighlightPair(row.l, row.r);
      lines.push("<div class='gd-inline-row gd-row-del'" + hAttr + "><span class='gd-ln'>" + row.ln + "</span><span class='gd-ln'></span><span class='gd-sig'>−</span><span class='gd-code'>" + (hl.l || " ") + "</span></div>");
      lines.push("<div class='gd-inline-row gd-row-add'><span class='gd-ln'></span><span class='gd-ln'>" + row.rn + "</span><span class='gd-sig'>+</span><span class='gd-code'>" + (hl.r || " ") + "</span></div>");
    } else if (row.t === "del") {
      dels++;
      lines.push("<div class='gd-inline-row gd-row-del'" + hAttr + "><span class='gd-ln'>" + row.ln + "</span><span class='gd-ln'></span><span class='gd-sig'>−</span><span class='gd-code'>" + (escapeHtml(row.l || "") || " ") + "</span></div>");
    } else {
      adds++;
      lines.push("<div class='gd-inline-row gd-row-add'" + hAttr + "><span class='gd-ln'></span><span class='gd-ln'>" + row.rn + "</span><span class='gd-sig'>+</span><span class='gd-code'>" + (escapeHtml(row.r || "") || " ") + "</span></div>");
    }
  });
  return { html: lines.join(""), adds: adds, dels: dels, hunks: hunkIdx };
}

async function openGitDiffTab(opts) {
  if (!opts || typeof centerChatTabs === "undefined") { return; }
  const relPath = String(opts.path || ""), staged = Boolean(opts.staged), commit = String(opts.commit || "");
  const key = (commit ? ("c:" + commit + ":") : (staged ? "s:" : "w:")) + relPath;
  if (typeof closeAllCanvasSurfaces === "function" && !await closeAllCanvasSurfaces()) { return; }
  const existing = centerChatTabs.find(function (tb) { return tb.kind === "diff" && tb.diffKey === key; });
  if (existing) {
    existing.diffData = null; existing.loading = true;
    activateCenterChatTab(existing.id);
    await loadGitDiffTab(existing);
    return;
  }
  const baseName = relPath ? (relPath.split("/").pop() || relPath) : ("Commit " + commit.slice(0, 7));
  const title = commit ? (baseName + " (" + commit.slice(0, 7) + ")") : (baseName + (staged ? " (Staged)" : " (Changes)"));
  const tab = {
    id: "df_" + (++wbTabSeq), kind: "diff", diffKey: key, title: title,
    relPath: relPath, staged: staged, commit: commit, viewMode: "split",
    hunkCursor: 0, loading: true, error: "", diffData: null,
  };
  if (typeof snapshotActiveCenterTab === "function") { snapshotActiveCenterTab(); }
  centerChatTabs.push(tab);
  activateCenterChatTab(tab.id);
  await loadGitDiffTab(tab);
}

async function loadGitDiffTab(tab) {
  if (!tab) { return; }
  tab.loading = true; tab.error = "";
  if (activeCenterTabId === tab.id) { renderCenterDiffTab(tab); }
  try {
    const qs = tab.commit
      ? ("commit=" + encodeURIComponent(tab.commit) + (tab.relPath ? ("&path=" + encodeURIComponent(tab.relPath)) : ""))
      : ("path=" + encodeURIComponent(tab.relPath) + "&staged=" + (tab.staged ? "true" : "false"));
    const r = await fetch("/api/programming/git/diff?" + qs), d = await safeJson(r);
    if (!r.ok) { throw new Error((d && d.detail) || "Failed to load diff."); }
    tab.diffData = d;
    if (d && tab.commit && tab.relPath) {
      const base = tab.relPath.split("/").pop() || tab.relPath;
      tab.title = d.parent_hash ? (base + " (" + d.parent_hash + " ↔ " + tab.commit.slice(0, 7) + ")") : (base + " (" + tab.commit.slice(0, 7) + ")");
    }
    tab.loading = false;
  } catch (err) {
    tab.loading = false; tab.error = (err && err.message) || "Failed to load diff.";
  }
  if (typeof renderCenterChatTabs === "function") { renderCenterChatTabs(); }
  if (activeCenterTabId === tab.id) { renderCenterDiffTab(tab); }
}

function renderCenterDiffTab(tab) {
  const box = document.getElementById("center-file-view");
  if (!box || !tab) { return; }
  if (tab.loading) {
    box.innerHTML = "<div class='gd-tab-bar'><div class='gd-tab-head'>" + GD_DIFF_SVG + "<span class='gd-tab-path'>" + escapeHtml(tab.title) + "</span></div></div><div class='gd-empty-box'>Loading diff…</div>";
    return;
  }
  if (tab.error || !tab.diffData) {
    box.innerHTML = "<div class='gd-tab-bar'><div class='gd-tab-head'>" + GD_DIFF_SVG + "<span class='gd-tab-path'>" + escapeHtml(tab.title) + "</span></div></div><div class='gd-empty-box'>" + escapeHtml(tab.error || "No diff data.") + "</div>";
    return;
  }
  const d = tab.diffData, mode = tab.viewMode === "inline" ? "inline" : "split";
  const rows = gdComputeOps(d.left_text || "", d.right_text || "");
  const built = mode === "split" ? gdBuildSideBySideHtml(rows) : gdBuildInlineHtml(rows);
  const revTxt = (d.left_label || "Original") + " ↔ " + (d.right_label || "Modified");
  const canOpen = Boolean(tab.relPath && typeof findGuideForMarkdownLink === "function" && findGuideForMarkdownLink(typeof allGuides !== "undefined" ? allGuides : [], "", tab.relPath));
  const navBtns = built.hunks > 0
    ? "<button id='gd-prev-hunk' type='button' class='wb-icon-btn' aria-label='Previous change' title='Previous change'>↑</button>"
      + "<button id='gd-next-hunk' type='button' class='wb-icon-btn' aria-label='Next change' title='Next change'>↓</button>"
    : "";
  const colHdr = mode === "split"
    ? ("<div class='gd-col-headers'><div>" + escapeHtml((tab.relPath || "File") + " · " + (d.left_label || "Original")) + "</div><div>" + escapeHtml((tab.relPath || "File") + " · " + (d.right_label || "Modified")) + "</div></div>")
    : "";
  const bodyHtml = rows.length ? built.html : ("<div class='gd-empty-box'>" + (d.diff ? ("<pre style='text-align:left;white-space:pre-wrap'>" + escapeHtml(d.diff) + "</pre>") : "No textual changes.") + "</div>");
  box.innerHTML = "<div class='gd-tab-bar'>"
    + "<div class='gd-tab-head'>" + GD_DIFF_SVG + "<span class='gd-tab-path' title='" + escapeHtml(tab.relPath || tab.title) + "'>" + escapeHtml(tab.relPath || tab.title) + "</span>"
    + "<span class='gd-rev-pill'>" + escapeHtml(revTxt) + "</span>"
    + "<span class='gd-stat'><span class='gd-stat-add'>+" + built.adds + "</span><span class='gd-stat-del'>−" + built.dels + "</span></span></div>"
    + "<div class='gd-tab-ctrls'>" + navBtns
    + "<div class='cf-seg' role='group' aria-label='Diff layout'>"
    + "<button type='button' data-gd-mode='split' aria-pressed='" + String(mode === "split") + "'>Side-by-Side</button>"
    + "<button type='button' data-gd-mode='inline' aria-pressed='" + String(mode === "inline") + "'>Inline</button></div>"
    + (canOpen ? "<button id='gd-open-file-btn' type='button' class='wb-btn wb-btn-sm'>Open File</button>" : "")
    + "</div></div>" + colHdr
    + "<div id='gd-diff-scroll' class='gd-scroll' role='region' aria-label='Git diff comparison' tabindex='0'>" + bodyHtml + "</div>";
  box.querySelectorAll("[data-gd-mode]").forEach(function (b) {
    b.addEventListener("click", function () { tab.viewMode = b.getAttribute("data-gd-mode") || "split"; renderCenterDiffTab(tab); });
  });
  const scrollToHunk = function (delta) {
    const list = box.querySelectorAll("[data-gd-hunk]");
    if (!list.length) { return; }
    tab.hunkCursor = (tab.hunkCursor + delta + list.length) % list.length;
    list[tab.hunkCursor].scrollIntoView({ behavior: "smooth", block: "center" });
  };
  const prevB = document.getElementById("gd-prev-hunk"), nextB = document.getElementById("gd-next-hunk"), openB = document.getElementById("gd-open-file-btn");
  if (prevB) { prevB.addEventListener("click", function () { scrollToHunk(-1); }); }
  if (nextB) { nextB.addEventListener("click", function () { scrollToHunk(1); }); }
  if (openB) { openB.addEventListener("click", function () { if (typeof openGitPathInTab === "function") { openGitPathInTab(tab.relPath); } }); }
  const firstHunk = box.querySelector("[data-gd-hunk='0']");
  if (firstHunk && firstHunk.scrollIntoView) { firstHunk.scrollIntoView({ block: "center" }); }
}
"""
