"""VS Code-style Source Control (Git) Left Drawer Panel template."""

from features.ui import icons as ic

GIT_DRAWER_HTML: str = (
    '<div id="drawer-panel-git" hidden class="drawer-panel left-files-pane">'
    '<div class="ft-head">'
    '<span class="ft-ws-title">Source Control</span>'
    '<div class="ft-head-actions">'
    f'<button id="git-refresh-btn" type="button" aria-label="Refresh Git status" title="Refresh Git status" class="wb-icon-btn ft-act-btn">{ic.ICON_REFRESH}</button>'
    '<button id="git-pull-btn" type="button" aria-label="Pull from remote" title="Pull (git pull --ff-only)" class="wb-icon-btn ft-act-btn"><svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14m0 0-5-5m5 5 5-5"/></svg></button>'
    '<button id="git-push-btn" type="button" aria-label="Push to remote" title="Push (git push)" class="wb-icon-btn ft-act-btn"><svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5m0 0-5 5m5-5 5 5"/></svg></button>'
    "</div></div>"
    '<div class="git-branch-bar">'
    f'<span class="git-branch-ico">{ic.ICON_GIT_BRANCH}</span>'
    '<span id="git-branch-name" class="git-branch-name">main</span>'
    '<span id="git-sync-badge" hidden class="git-sync-badge"></span>'
    "</div>"
    '<form id="git-commit-form" class="git-commit-box">'
    '<textarea id="git-commit-msg" rows="2" maxlength="200" spellcheck="false" aria-label="Commit message" placeholder="Commit message (⌘Enter)…" class="git-msg-inp"></textarea>'
    '<div class="git-commit-acts">'
    '<button id="git-commit-btn" type="submit" class="git-primary-btn">Commit</button>'
    '<button id="git-sync-btn" type="button" class="wb-btn wb-btn-sm git-sync-act">Sync</button>'
    "</div>"
    '<p id="git-status-msg" role="status" class="git-status-msg"></p>'
    "</form>"
    '<div id="git-tree-scroll" class="git-tree-scroll">'
    '<div id="git-sec-staged-wrap" hidden class="git-sec-wrap">'
    '<div class="git-sec-bar"><span class="git-sec-lbl">Staged Changes</span><span id="git-staged-cnt" class="git-cnt">0</span>'
    '<button id="git-unstage-all-btn" type="button" title="Unstage all changes" aria-label="Unstage all changes" class="git-sec-act">−</button></div>'
    '<div id="git-staged-list" class="git-list"></div></div>'
    '<div id="git-sec-changes-wrap" class="git-sec-wrap">'
    '<div class="git-sec-bar"><span class="git-sec-lbl">Changes</span><span id="git-changes-cnt" class="git-cnt">0</span>'
    '<button id="git-stage-all-btn" type="button" title="Stage all changes" aria-label="Stage all changes" class="git-sec-act">+</button></div>'
    '<div id="git-changes-list" class="git-list"></div></div>'
    '<details id="git-sec-graph" class="git-sec-details" open>'
    '<summary class="git-sec-sum"><span>Commits</span><span id="git-commits-cnt" class="git-cnt">0</span></summary>'
    '<div id="git-commits-list" class="git-graph-list"></div>'
    "</details>"
    "</div>"
    "</div>"
)
