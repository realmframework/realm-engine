"""VS Code-style Auto-Detected Source Control (Git Tree, Commit Files, Stage/Unstage, Commit & Sync)."""

GIT_SIDEBAR_SCRIPT: str = r"""
let gitSidebarState = null;
let gitSidebarBusy = false;
const gitExpandedCommits = new Set();
const gitCommitFilesCache = new Map();

function setGitStatusText(msg, isErr) {
  const el = document.getElementById("git-status-msg");
  if (!el) { return; }
  el.textContent = msg || "";
  el.classList.toggle("is-err", Boolean(isErr));
}

function gitStatusBadgeMeta(code) {
  const ch = String(code || "M").trim()[0] || "M";
  if (ch === "U" || ch === "?") { return { label: "U", cls: "is-u", title: "Untracked" }; }
  if (ch === "A") { return { label: "A", cls: "is-a", title: "Added" }; }
  if (ch === "D") { return { label: "D", cls: "is-d", title: "Deleted" }; }
  if (ch === "R") { return { label: "R", cls: "is-r", title: "Renamed" }; }
  return { label: "M", cls: "is-m", title: "Modified" };
}

function openGitPathInTab(relPath) {
  if (!relPath || typeof findGuideForMarkdownLink !== "function" || typeof openFileInCenterTab !== "function") { return; }
  const hit = findGuideForMarkdownLink(typeof allGuides !== "undefined" ? allGuides : [], "", relPath);
  if (hit) { openFileInCenterTab(hit.doc_id, { pin: true }); }
  else if (typeof openGitDiffTab === "function") { openGitDiffTab({ path: relPath, staged: false, commit: "" }); }
}

function renderGitFileRows(container, items, isStaged) {
  if (!container) { return; }
  if (!items.length) {
    container.innerHTML = "<div class='git-empty'>" + (isStaged ? "No staged files." : "Working tree clean.") + "</div>";
    return;
  }
  container.innerHTML = items.map(function (it) {
    const badge = gitStatusBadgeMeta(it.status);
    const parts = String(it.path || "").split("/"), name = parts.pop() || it.path, dir = parts.join("/");
    const actBtns = isStaged
      ? ("<button type='button' data-git-open-file='" + escapeHtml(it.path) + "' title='Open file' aria-label='Open file' class='git-row-act'>↗</button>"
        + "<button type='button' data-git-unstage='" + escapeHtml(it.path) + "' title='Unstage file' aria-label='Unstage file' class='git-row-act'>−</button>")
      : ("<button type='button' data-git-open-file='" + escapeHtml(it.path) + "' title='Open file' aria-label='Open file' class='git-row-act'>↗</button>"
        + "<button type='button' data-git-discard='" + escapeHtml(it.path) + "' title='Discard changes' aria-label='Discard changes' class='git-row-act is-danger'>↩</button>"
        + "<button type='button' data-git-stage='" + escapeHtml(it.path) + "' title='Stage file' aria-label='Stage file' class='git-row-act'>+</button>");
    return "<div class='git-row'>"
      + "<button type='button' data-git-diff='" + escapeHtml(it.path) + "' data-git-staged='" + (isStaged ? "1" : "0") + "' class='git-row-main' title='Open diff: " + escapeHtml(it.path) + "'>"
      + "<span class='git-row-name'>" + escapeHtml(name) + "</span>"
      + (dir ? ("<span class='git-row-dir'>" + escapeHtml(dir) + "</span>") : "")
      + "</button>"
      + "<div class='git-row-acts'>" + actBtns + "</div>"
      + "<span class='git-badge " + badge.cls + "' title='" + badge.title + "'>" + badge.label + "</span></div>";
  }).join("");
  container.querySelectorAll("[data-git-diff]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (typeof openGitDiffTab === "function") { openGitDiffTab({ path: b.getAttribute("data-git-diff") || "", staged: b.getAttribute("data-git-staged") === "1", commit: "" }); }
    });
  });
  container.querySelectorAll("[data-git-open-file]").forEach(function (b) {
    b.addEventListener("click", function (e) { e.stopPropagation(); openGitPathInTab(b.getAttribute("data-git-open-file") || ""); });
  });
  container.querySelectorAll("[data-git-stage]").forEach(function (b) {
    b.addEventListener("click", function (e) { e.stopPropagation(); runGitPathAction("stage", b.getAttribute("data-git-stage") || "", false); });
  });
  container.querySelectorAll("[data-git-unstage]").forEach(function (b) {
    b.addEventListener("click", function (e) { e.stopPropagation(); runGitPathAction("unstage", b.getAttribute("data-git-unstage") || "", false); });
  });
  container.querySelectorAll("[data-git-discard]").forEach(function (b) {
    b.addEventListener("click", async function (e) {
      e.stopPropagation();
      const rel = b.getAttribute("data-git-discard") || "";
      if (typeof confirmDeletion === "function") {
        const ok = await confirmDeletion(t("git_discard_t"), t("git_discard_m", { path: rel }));
        if (!ok) { return; }
      }
      runGitPathAction("discard", rel, false);
    });
  });
}

async function toggleGitCommitFiles(hash) {
  if (!hash) { return; }
  if (gitExpandedCommits.has(hash)) {
    gitExpandedCommits.delete(hash);
    if (gitSidebarState) { renderGitCommitsList(gitSidebarState); }
    return;
  }
  gitExpandedCommits.add(hash);
  if (gitSidebarState) { renderGitCommitsList(gitSidebarState); }
  if (!gitCommitFilesCache.has(hash)) {
    try {
      const r = await fetch("/api/programming/git/commit/" + encodeURIComponent(hash) + "/files"), d = await safeJson(r);
      gitCommitFilesCache.set(hash, r.ok && d && Array.isArray(d.files) ? d.files : []);
    } catch (_e) { gitCommitFilesCache.set(hash, []); }
    if (gitSidebarState) { renderGitCommitsList(gitSidebarState); }
  }
}

function renderGitCommitsList(git) {
  const commits = Array.isArray(git.commits) ? git.commits : [];
  const cmCnt = document.getElementById("git-commits-cnt"), cmList = document.getElementById("git-commits-list");
  if (cmCnt) { cmCnt.textContent = String(commits.length); }
  if (!cmList) { return; }
  cmList.innerHTML = commits.length ? commits.map(function (c, idx) {
    const expanded = gitExpandedCommits.has(c.hash);
    const refTag = c.refs ? ("<span class='git-ref-tag'>" + escapeHtml(c.refs.split(",")[0].replace("HEAD -> ", "").trim()) + "</span>") : "";
    let filesHtml = "";
    if (expanded) {
      const fl = gitCommitFilesCache.get(c.hash);
      if (fl === undefined) {
        filesHtml = "<div class='git-commit-files'><div class='git-empty'>Loading files…</div></div>";
      } else if (!fl.length) {
        filesHtml = "<div class='git-commit-files'><div class='git-empty'>No files recorded.</div></div>";
      } else {
        filesHtml = "<div class='git-commit-files'>" + fl.map(function (f) {
          const b = gitStatusBadgeMeta(f.status);
          const fn = String(f.path || "").split("/").pop() || f.path;
          return "<button type='button' class='git-cf-row' data-git-cf-hash='" + escapeHtml(c.hash) + "' data-git-cf-path='" + escapeHtml(f.path) + "' title='" + escapeHtml(f.path) + "'>"
            + "<span class='git-cf-name'>" + escapeHtml(fn) + "</span>"
            + "<span class='git-badge " + b.cls + "' title='" + b.title + "'>" + b.label + "</span></button>";
        }).join("") + "</div>";
      }
    }
    return "<div class='git-commit-group'>"
      + "<button type='button' data-git-commit='" + escapeHtml(c.hash) + "' aria-expanded='" + String(expanded) + "' class='git-commit-row" + (expanded ? " is-expanded" : "") + "' title='" + escapeHtml(c.hash + " · " + c.subject) + "'>"
      + "<span class='git-rail-col' aria-hidden='true'><span class='git-dot" + (idx === 0 ? " is-head" : "") + "'></span>" + (idx < commits.length - 1 ? "<span class='git-stem'></span>" : "") + "</span>"
      + "<span class='git-commit-body'><span class='git-commit-subj'>" + escapeHtml(c.subject) + "</span>"
      + "<span class='git-commit-meta'><span class='git-commit-hash'>" + escapeHtml(c.hash) + "</span>" + refTag + "<span>" + escapeHtml(c.date) + "</span></span></span></button>"
      + filesHtml + "</div>";
  }).join("") : "<div class='git-empty'>No commits yet.</div>";
  cmList.querySelectorAll("[data-git-commit]").forEach(function (b) {
    b.addEventListener("click", function () { toggleGitCommitFiles(b.getAttribute("data-git-commit") || ""); });
  });
  cmList.querySelectorAll("[data-git-cf-path]").forEach(function (b) {
    b.addEventListener("click", function () {
      if (typeof openGitDiffTab === "function") {
        openGitDiffTab({ commit: b.getAttribute("data-git-cf-hash") || "", path: b.getAttribute("data-git-cf-path") || "", staged: false });
      }
    });
  });
}

function renderGitSidebar(git) {
  gitSidebarState = git || null;
  const isRepo = Boolean(git && git.is_repo);
  const railBtn = document.getElementById("rail-git-btn"), mobBtn = document.getElementById("mobile-rail-git-btn"), cntBadge = document.getElementById("rail-git-count");
  if (railBtn) { railBtn.hidden = !isRepo; }
  if (mobBtn) { mobBtn.hidden = !isRepo; }
  const totalChanges = isRepo ? Number(git.change_count || 0) : 0;
  if (cntBadge) { cntBadge.textContent = String(totalChanges > 99 ? "99+" : totalChanges); cntBadge.hidden = !(isRepo && totalChanges > 0); }
  if (!isRepo) {
    if (typeof activeRailSection !== "undefined" && activeRailSection === "git" && typeof setActiveRailSection === "function") { setActiveRailSection("files", false); }
    return;
  }
  const brEl = document.getElementById("git-branch-name"), syncB = document.getElementById("git-sync-badge"), syncAct = document.getElementById("git-sync-btn");
  if (brEl) { brEl.textContent = git.branch || "HEAD"; brEl.title = (git.remote ? (git.branch + " → " + git.remote) : git.branch) || ""; }
  const ahead = Number(git.ahead || 0), behind = Number(git.behind || 0);
  if (syncB) {
    const parts = [];
    if (ahead > 0) { parts.push("↑" + ahead); }
    if (behind > 0) { parts.push("↓" + behind); }
    syncB.textContent = parts.join(" "); syncB.hidden = !parts.length;
  }
  if (syncAct) {
    syncAct.textContent = ahead > 0 ? ("Push ↑" + ahead) : (behind > 0 ? ("Pull ↓" + behind) : "Sync");
    syncAct.dataset.syncMode = ahead > 0 ? "push" : (behind > 0 ? "pull" : "fetch");
  }
  const staged = Array.isArray(git.staged) ? git.staged : [], unstaged = Array.isArray(git.unstaged) ? git.unstaged : [];
  const stWrap = document.getElementById("git-sec-staged-wrap"), stCnt = document.getElementById("git-staged-cnt"), chCnt = document.getElementById("git-changes-cnt");
  if (stWrap) { stWrap.hidden = !staged.length; }
  if (stCnt) { stCnt.textContent = String(staged.length); }
  if (chCnt) { chCnt.textContent = String(unstaged.length); }
  renderGitFileRows(document.getElementById("git-staged-list"), staged, true);
  renderGitFileRows(document.getElementById("git-changes-list"), unstaged, false);
  const cBtn = document.getElementById("git-commit-btn");
  if (cBtn) { cBtn.textContent = staged.length ? ("Commit (" + staged.length + ")") : "Commit"; }
  renderGitCommitsList(git);
}

async function refreshGitSidebar(showFeedback) {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  try {
    const r = await fetch("/api/programming/git"), d = await safeJson(r);
    if (r.ok && d && d.git) {
      gitCommitFilesCache.clear();
      renderGitSidebar(d.git);
      if (showFeedback) { setGitStatusText(""); }
    }
  } catch (_e) {}
}

async function runGitPathAction(endpoint, relPath, all) {
  if (gitSidebarBusy) { return; }
  gitSidebarBusy = true;
  try {
    const r = await fetch("/api/programming/git/" + endpoint, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: relPath || "", all: Boolean(all) }) });
    const d = await safeJson(r);
    if (!r.ok) { setGitStatusText((d && d.detail) || "Git action failed.", true); return; }
    if (d && d.git) { renderGitSidebar(d.git); }
    setGitStatusText("");
    if (endpoint === "discard" && typeof loadGuidesCatalog === "function") { await loadGuidesCatalog(null); if (typeof renderWorkspaceFilesTree === "function") { renderWorkspaceFilesTree(); } }
  } catch (_e) { setGitStatusText("Git action failed.", true); }
  finally { gitSidebarBusy = false; }
}

async function runGitSyncAction(action) {
  if (gitSidebarBusy) { return; }
  gitSidebarBusy = true;
  setGitStatusText("Running git " + action + "…", false);
  try {
    const r = await fetch("/api/programming/git/sync", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: action, approved: true }) });
    const d = await safeJson(r);
    if (!r.ok) {
      const msg = (d && d.detail) || ("git " + action + " failed.");
      setGitStatusText(msg, true);
      if (typeof showToast === "function") { showToast(msg, 3600); }
      return;
    }
    if (d && d.git) { renderGitSidebar(d.git); }
    const okMsg = "git " + action + " completed.";
    setGitStatusText(okMsg, false);
    if (typeof showToast === "function") { showToast(okMsg, 2600); }
    if (action === "pull" && typeof loadGuidesCatalog === "function") { await loadGuidesCatalog(null); if (typeof renderWorkspaceFilesTree === "function") { renderWorkspaceFilesTree(); } }
  } catch (_e) { setGitStatusText("Git sync failed.", true); }
  finally { gitSidebarBusy = false; }
}

async function submitGitSidebarCommit() {
  const inp = document.getElementById("git-commit-msg");
  const msg = ((inp && inp.value) || "").trim();
  if (msg.length < 3) { setGitStatusText("Enter a commit message (min 3 chars).", true); if (inp) { inp.focus(); } return; }
  if (gitSidebarBusy) { return; }
  gitSidebarBusy = true;
  setGitStatusText("Committing…", false);
  const hasStaged = Boolean(gitSidebarState && Array.isArray(gitSidebarState.staged) && gitSidebarState.staged.length > 0);
  try {
    const r = await fetch("/api/programming/commit", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: msg, approved: true, stage_all: !hasStaged }) });
    const d = await safeJson(r);
    if (!r.ok) { setGitStatusText((d && d.detail) || "Commit failed.", true); return; }
    if (inp) { inp.value = ""; }
    gitCommitFilesCache.clear();
    if (d && d.git) { renderGitSidebar(d.git); }
    if (d && d.overview && typeof renderProgrammingHub === "function") { renderProgrammingHub(d.overview); }
    const sha = (d && d.commit && d.commit.hash) || "";
    const okMsg = "Committed" + (sha ? (" " + sha) : "") + ".";
    setGitStatusText(okMsg, false);
    if (typeof showToast === "function") { showToast(okMsg, 2800); }
  } catch (_e) { setGitStatusText("Commit failed.", true); }
  finally { gitSidebarBusy = false; }
}

function bindGitSidebarUX() {
  if (typeof IS_EMBED !== "undefined" && IS_EMBED) { return; }
  const form = document.getElementById("git-commit-form"), msgInp = document.getElementById("git-commit-msg");
  if (form) { form.addEventListener("submit", function (e) { e.preventDefault(); submitGitSidebarCommit(); }); }
  if (msgInp) { msgInp.addEventListener("keydown", function (e) { if ((e.metaKey || e.ctrlKey) && e.key === "Enter") { e.preventDefault(); submitGitSidebarCommit(); } }); }
  const refB = document.getElementById("git-refresh-btn"), pullB = document.getElementById("git-pull-btn"), pushB = document.getElementById("git-push-btn"), syncB = document.getElementById("git-sync-btn");
  if (refB) { refB.addEventListener("click", function () { refreshGitSidebar(true); }); }
  if (pullB) { pullB.addEventListener("click", function () { runGitSyncAction("pull"); }); }
  if (pushB) { pushB.addEventListener("click", function () { runGitSyncAction("push"); }); }
  if (syncB) { syncB.addEventListener("click", function () { runGitSyncAction(syncB.dataset.syncMode || "fetch"); }); }
  const stAll = document.getElementById("git-stage-all-btn"), unAll = document.getElementById("git-unstage-all-btn");
  if (stAll) { stAll.addEventListener("click", function () { runGitPathAction("stage", "", true); }); }
  if (unAll) { unAll.addEventListener("click", function () { runGitPathAction("unstage", "", true); }); }
  refreshGitSidebar(false);
}
"""
