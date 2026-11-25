"""Markup for 1-click Dev Services launcher inside Programming Studio."""

DEV_SERVICES_PANEL_HTML: str = (
    '<section id="pr-panel-services" role="tabpanel" aria-labelledby="pr-tab-services" hidden class="mem-panel">'
    '<div class="ds-toolbar">'
    '<div class="flex items-center gap-2 flex-wrap min-w-0">'
    '<span class="mem-card-title">Dev Services &amp; Stacks</span>'
    '<span id="ds-docker-badge" class="ch-badge">Docker</span>'
    '<span id="ds-cwd-pill" class="text-2xs font-mono text-[#738196] truncate"></span>'
    "</div>"
    '<div class="flex items-center gap-1.5 flex-wrap">'
    '<button id="ds-add-toggle" type="button" aria-expanded="false" aria-controls="ds-custom-form" class="wb-btn wb-btn-sm wb-btn-primary">+ Add Service</button>'
    '<button id="ds-stop-all-btn" type="button" class="wb-btn wb-btn-sm wb-btn-danger">■ Stop All</button>'
    '<button id="ds-refresh-btn" type="button" class="wb-btn wb-btn-sm">↻ Rescan</button>'
    "</div></div>"
    '<div id="ds-filter-bar" role="group" aria-label="Filter dev services" class="prov-filter-row">'
    '<button type="button" data-ds-flt="all" aria-pressed="true" class="prov-filter-btn">All</button>'
    '<button type="button" data-ds-flt="docker" aria-pressed="false" class="prov-filter-btn">Docker Compose</button>'
    '<button type="button" data-ds-flt="npm" aria-pressed="false" class="prov-filter-btn">npm / UI</button>'
    '<button type="button" data-ds-flt="custom" aria-pressed="false" class="prov-filter-btn">Custom</button>'
    '<button type="button" data-ds-flt="running" aria-pressed="false" class="prov-filter-btn">Running</button>'
    "</div>"
    '<form id="ds-custom-form" hidden class="ds-custom-form" aria-labelledby="ds-custom-head">'
    '<div class="flex items-center justify-between gap-2"><strong id="ds-custom-head" class="text-xs font-semibold text-[#EEF2F8]">Add Click-to-Run Workspace Service</strong>'
    '<button id="ds-custom-cancel" type="button" class="wb-btn wb-btn-sm">Cancel</button></div>'
    '<div class="fg-grid-2">'
    '<div class="flex flex-col gap-1"><label for="ds-f-name" class="text-2xs text-[#A0B0C8]">Service Name</label><input id="ds-f-name" type="text" required maxlength="100" placeholder="e.g. Postgres DB / UI Dev Server" class="fg-inp"/></div>'
    '<div class="flex flex-col gap-1"><label for="ds-f-kind" class="text-2xs text-[#A0B0C8]">Category</label><select id="ds-f-kind" class="fg-inp"><option value="docker">Docker Compose</option><option value="npm" selected>npm / Frontend UI</option><option value="python">Python / API</option><option value="custom">Custom</option></select></div>'
    '<div class="flex flex-col gap-1"><label for="ds-f-cwd" class="text-2xs text-[#A0B0C8]">Subfolder (optional)</label><input id="ds-f-cwd" type="text" maxlength="200" placeholder="e.g. frontend or backend (blank = root)" class="fg-inp font-mono"/></div>'
    '<div class="flex flex-col gap-1"><label for="ds-f-url" class="text-2xs text-[#A0B0C8]">Preview URL (optional)</label><input id="ds-f-url" type="url" maxlength="300" placeholder="http://localhost:3000" class="fg-inp font-mono"/></div>'
    "</div>"
    '<div class="flex flex-col gap-1"><label for="ds-f-cmd" class="text-2xs text-[#A0B0C8]">Start Command</label><input id="ds-f-cmd" type="text" required maxlength="600" placeholder="npm run dev   or   docker compose up -d db" class="fg-inp font-mono"/></div>'
    '<div class="flex flex-col gap-1"><label for="ds-f-stop" class="text-2xs text-[#A0B0C8]">Stop Command (optional, e.g. for docker compose)</label><input id="ds-f-stop" type="text" maxlength="600" placeholder="docker compose stop db   (blank kills process cleanly)" class="fg-inp font-mono"/></div>'
    '<div class="flex items-center justify-between gap-2 flex-wrap">'
    '<label for="ds-f-detached" class="inline-flex items-center gap-2 text-xs text-[#A0B0C8] cursor-pointer"><input id="ds-f-detached" type="checkbox" style="accent-color:var(--accent)"/> Detached command (exits after starting containers, e.g. <code>up -d</code>)</label>'
    '<button type="submit" class="wb-btn wb-btn-sm wb-btn-primary">Save Service</button>'
    "</div></form>"
    '<div class="ds-split">'
    '<div id="ds-list" class="ds-list"></div>'
    '<div class="ds-log-box">'
    '<div class="pr-console-bar"><div class="pr-console-title"><span id="ds-log-title" class="mem-card-title">Live Service Logs</span><span id="ds-log-badge" class="ch-badge">Idle</span></div>'
    '<div class="pr-console-acts"><button id="ds-log-copy" type="button" class="wb-btn wb-btn-sm">Copy</button><button id="ds-log-copilot" type="button" hidden class="wb-btn wb-btn-sm wb-btn-primary">Ask Copilot →</button></div></div>'
    '<pre id="ds-log-pre" class="ds-log-pre">Click ▶ Start on any Docker Compose service or npm script — live output and detected localhost URLs appear here.</pre>'
    "</div></div></section>"
)
