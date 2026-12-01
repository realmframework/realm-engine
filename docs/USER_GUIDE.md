# REALM Engine — User Guide

This guide walks through day-to-day workflows in **REALM Knowledge Engine**: managing Knowledge Areas, enabling opt-in Modules in the Modules Hub, using Living Memory and Heartbeat, working across the 12 optional studios, editing files with Copilot and the Integrated Terminal, inspecting retrieval scores, pairing the optional Private Mobile Companion PWA, and customizing accessibility and backups.

---

## 1. Workspaces & Knowledge Areas

Click the active workspace name at the top-left of the sidebar to:

- **Switch Knowledge Areas** or select **Free Chat (No Area)** for direct conversation without RAG grounding.
- **Combine Multiple Areas:** Check multiple boxes in the workspace selector to search and chat across several vaults simultaneously.
- **+ New Area:** Create a fresh folder under `<data_dir>/<area_name>/` with optional starter folder templates.
- **Link Local Folder…:** Index an existing folder anywhere on your computer **in place** (no copying). Removing it via **Unlink Folder** never deletes your original files.
- **Auto-Sync Watcher:** REALM watches active vaults in the background and automatically detects edits, new Markdown notes, and folder changes (disable with `REALM_DISABLE_WATCHER=1`).

---

## 2. Lean Core & Modules Hub (12 Opt-In Studios & Role Packs)

Fresh workspaces start on the **Lean Core** (Chat & Specialist Agents, Files & Code Editor, Knowledge Library & Graph, Right Sidebar Copilot, Living Memory, Local AI & Privacy Shield). Open **Modules** in the left rail (or via `⌘K`) to apply a 1-click **Role Starter Pack** (*Everyday & Study*, *Solo Creator*, or *Builder & Dev*) or turn on only the studios you want:

| Module | Recommended Operating Class | What It Unlocks |
|---|---|---|
| **Work OS & Project Management** (`work_os`) | Mage | Kanban Board, Local Calendar (`.ics` + read-only external `.ics`/`webcal://` feeds), Focus Seasons & Goals, Time & Impact ROI Ledger, task extraction from notes. |
| **Workflows & Automation** (`workflows`) | Warrior | Visual node-graph multi-agent pipelines with calendar schedules and cross-studio nodes (`Web Pilot Read`, `Social Atomize`, `MCP Tool`). |
| **Study & Presentations** (`learning_craft`) | Bard | Active Recall Study Cards, Socratic Quiz, Anki `.tsv`, Slide Decks (`.pptx`/`.pdf`), and offline Solo/Duo Audio Briefings. |
| **AI Engineering & Forge** (`ai_engineering`) | Mage / Hunter | `SKILL.md` Skills & Wizard/Converter, guarded MCP Client Hub (+ 1-click Creator MCP Presets), A2A Agent Cards & party map, and `.realm-pack.zip` Blueprint Packs. |
| **Health & Vitality** (`health_vitality`) | Cleric *(Local-Only)* | Daily weight, water, sitting/standing posture, sleep, workouts, symptoms, doctor appointments, opt-in cycle log, and private/shared Calendar. |
| **Requirements Engineering** (`requirements_eng`) | Mage + Hunter | `REQ-*` specs, MoSCoW, Gherkin acceptance criteria, Hunter IEEE 29148 ambiguity linter, Traceability Matrix, frozen baselines, and Work Board push. |
| **SEO, AEO & GEO Studio** (`seo_aeo_geo`) | Bard + Hunter | Offline & live URL Search/Answer/Generative AI scoring, Schema JSON-LD builder, `llms.txt` & `robots.txt`, Content Briefs, and Browser SPA handoff. |
| **Programming Studio** (`programming`) | Warrior + Mage | Git status/diff + Tier 3 local commit, auto-detected test/lint presets, append-only `DECISIONS/` (ADRs), Spec-to-Code handoff, and REALM Autonomy Tiers. |
| **Built-In Browser & Web Pilot** (`browser_pilot`) | Hunter | Isolated local Chromium browser pane, Autonomous Web Pilot with Tier 3 Step-In approval, Clip to Codex, and 1-click SEO SPA audit. |
| **Messaging Channels Bridge** (`channels_bridge`) | Cleric | Opt-in mobile capture via authenticated Apple Shortcuts/Webhook and allowlisted Telegram Bot; offline parser routes into Health, Work OS Tasks, or Codex Inbox. |
| **Social, Media & Reels Studio** (`social_studio`) | Bard + Hunter | Multi-Platform Content Atomizer, Hunter Hook Linter, Editorial Calendar, workspace-branded 4:5 PDF Carousels, PNG Graphics, `.srt` Captions, and local `ffmpeg` Quick Reels. |
| **Solo Finance, Receipts & Invoices** (`finance_studio`) | Cleric *(Local-Only)* | Personal bookkeeping helper: OCR receipt parser from Codex docs, Subscriptions Burn Rate, Time-to-Invoice branded PDF (with Impact Ledger hours), and formula-safe Tax CSV. |

- **Non-Destructive Toggling:** Disabling a module hides its left-rail icon, bottom-panel tab, and command-palette entries **without deleting any saved data** on disk. Re-enabling brings those controls back. Turning Workflows off blocks new manual and scheduled runs and pauses pending approvals. Runs already underway can finish.
- **Workflow Studio:** Switch between **Canvas** and **Steps**, and use **Add Step** to choose a step type. Click a step to edit it in **Inspector**. Open **Settings** to rename the workflow or change its trigger, and use **Runs** to see activity. Close the panel to give the canvas the full workspace.
- **Starter Presets & Agent Binding:** Starter presets replace the current selection of optional studios. In Modules Hub, you can also toggle individual studios and bind a preferred REALM specialist agent to any module. Upgrades from older workspaces automatically preserve previously used Work OS, Workflows, or Study modules.
- **Device downloads:** In Modules Hub, open **Manage Private AI** to view model sizes, download a model, sleep the runtime to free RAM, or remove it to recover disk space. The studios themselves are built into the app.
- **Blueprint Packs:** Review a pack in Forge before importing. After importing, enable suggested studios in Modules Hub and review the imported workflows and skills before switching them on.

---

## 3. Adding, Editing & Clipping Documents

### Supported Formats (Documents + 35+ Code & Config Types)
| Category | Extensions | Notes |
|---|---|---|
| Notes & Markup | `.md`, `.txt`, `.html` | Supports YAML frontmatter (`title`, `description`, `tags`) and `# Title` / `Tags:` syntax. |
| Documents | `.pdf`, `.docx` | Local extraction with automatic **Scanned PDF OCR Rescue** when a PDF has no selectable text; Office XML decompression bounded to prevent zip bombs. |
| Images & Audio (Local OCR / STT) | `.png`, `.jpg`, `.jpeg`, `.webp`, `.m4a`, `.mp3`, `.wav`, `.ogg`, `.webm` | Local Image OCR (Apple Vision on macOS / `tesseract`, plus optional local Ollama vision) and **Offline Local Whisper** audio transcription (`whisper-cpp` / `mlx_whisper` / `whisper` CLI) convert receipts, whiteboards, and voice memos into searchable Codex Markdown even with Local-Only Lock ON. |
| Spreadsheets & Data | `.xlsx`, `.csv`, `.tsv` | Structured Markdown table conversion for clean retrieval and quoting. |
| Presentations | `.pptx` | Slide-by-slide text and speaker-note extraction. |
| Source Code & Config | `.py`, `.js`, `.ts`, `.tsx`, `.jsx`, `.json`, `.yaml`, `.yml`, `.toml`, `.css`, `.sql`, `.sh`, `.rs`, `.go`, `.java`, `.swift`, `.dart`, etc. | Opens in the Code Editor tab with language badge, synced line-number gutter, and `Ln/Col` footer. Automatically ignores `node_modules/`, `.git/`, `dist/`, `.venv/`, `__pycache__/`, lockfiles, `.env*`, and credentials. |

- **Left Files Explorer & Tabs:** Click **Files** in the left rail to filter files live, expand/collapse folders, toggle **Auto-reveal active file** or **Always open in new tab**, create any file (`New file…` / `New note here`), rename/duplicate/move/anonymize/delete files, or manage folders. Right-click any center tab to **Pin / Unpin** (persisted per workspace) or bulk close (`Close Others`, `Close to the Right`, `Close Saved`, `Close All`).
- **Live Status Indicators & Unsaved Guard:** Chat tabs and **Recent Chats** display a spinning **Working** icon while streaming in the background and a glowing **Unread** dot if an answer completes while you're on another tab. Unsaved files show a **Modified** dot on both the tab and the Files tree, and an app-wide **Save / Discard / Keep editing** prompt protects tabs, modals, workspace switches, and window close.
- **Right Sidebar Copilot (`⌘J` / `Ctrl+J`):** Ask questions or propose structured edits beside any open file, Work OS board, workflow, or agent roster. Choose any Agent, Model, or Output Format; highlight text in a file for `✦ Ask Copilot` / `✦ Edit Selection`; type `#` to attach up to 4 extra workspace files (`#server.js`, `#API.md`); preview diffs before clicking **Apply**, and reverse changes with **1-click Undo**. Copilot threads persist automatically per workspace/context.
- **Integrated Bottom Panel Terminal (`` Ctrl+` ``):** Toggle the Bottom Panel directly onto **Terminal** to run local shell commands (`git`, `uv`, `pytest`, `npm`, `python`, etc.) inside your active workspace or linked folder. Supports ANSI colors, multiple shell sessions (`+`), `↑`/`↓` command history, `Ctrl+C` interrupt, Theme-Synced vs. Classic Neutral toggle, and **`✦ Copilot`** to send selected output or the latest lines straight to Copilot for debugging.
- **Drag & Drop / Folder Import:** Drop files or nested directories onto the window (preserving native extensions for code files and skipping ignored folders), or use **Add Documents → Import Folder (with Subfolders)** via the native OS picker.
- **Web Clipper & Built-In Browser:** Paste a public `http(s)://` URL inside **Add Documents** to clip clean Markdown, or browse live JavaScript-rendered pages inside **Built-In Browser** and click **Clip to Codex** (`<area>/clips/<slug>.md`) when **Strict Local-Only Lock** is disabled.
- **Subfolder Scopes & Unloading:** Click **Chat ↗** on any folder or document to scope your conversation to that exact subtree. Use **Unload** to temporarily exclude a subfolder from search, chat, Copilot, CLI, MCP, and Public API without deleting files on disk.

---

## 4. Living Memory & Proactive Heartbeat

Open **Memory** in the left rail (or `⌘K`) to inspect and curate persistent file-first memory:

- **User Memory (`USER.md`):** Preferences, enduring context, and working style shared across areas.
- **Area Memory (`MEMORY.md`) & Daily Logs:** Inspectable Markdown per Knowledge Area so you can read, edit, or delete any stored fact directly.
- **Memory Curation Queue:** Distills candidate facts from recent chats into reviewable proposals with **1-click Approve** (writes into `USER.md` / `MEMORY.md`) or **Dismiss**.
- **Proactive Heartbeat:** Runs quiet, condition-aware background check-ins (e.g., overdue Work OS tasks or Health check-ins when those modules are enabled) and surfaces calm **Briefings** without noisy popups or surprise cloud spend.

---

## 5. Domain Studios Walkthrough

### Health & Vitality (`Cleric` · Strict Local-Only)
- **Daily Check-In:** Log weight (with 7-day rolling average), water intake (quick-add buttons), sitting vs. standing posture hours, sleep duration & quality, mood/energy, and daily reflection notes.
- **Workouts, Symptoms & Doctor Visits:** Track exercise streaks, structured symptom logs (body area, intensity, possible triggers, context for your doctor), and upcoming/past medical appointments.
- **Opt-In Cycle Log:** Completely hidden by default; enable in Health Settings to track cycle days, flow, and notes (excluded from CSV exports unless enabled).
- **Private & Shared Calendar & Local Import/Export:** Browse daily markers and appointments in a dedicated Health Calendar, optionally sync **masked** availability blocks (`Health Appointment`) to your Work OS Calendar, **import Apple Health `export.xml` / `.zip` or Health `.csv` files 100% locally** under Settings (non-destructive merge with workout deduplication), and export weekly Markdown summaries, RFC 5545 `.ics` calendars, or CSV tables.

### Requirements Engineering Studio (`Mage + Hunter`)
- **REQ Catalog & MoSCoW:** Author structured `REQ-001` items with type (Functional / Non-Functional / Constraint), MoSCoW priority, status, rationale, and **Gherkin `Given / When / Then`** acceptance criteria.
- **Hunter Ambiguity Linter:** Deterministically flags vague IEEE 29148 language (*"fast"*, *"user-friendly"*, *"etc."*, *"as needed"*, *"should"*) and suggests verifiable replacements.
- **Traceability Matrix & Baselines:** Track links across requirements, specs, Work OS tasks, and tests; freeze named **Baselines** (e.g., `v1.0-MVP`) to inspect scope drift; push any requirement straight to Work OS Board; or export **SRS Markdown**, **`.feature` Gherkin**, and **Traceability CSV**.

### SEO, AEO & GEO Growth Studio (`Bard + Hunter`)
- **Unified Audit Scorer:** Score pasted Markdown/HTML **100% offline** — or toggle **Fetch Live URL** (when Local-Only Lock is off) to audit live pages and AI crawler access (`GPTBot`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, etc.) across **SEO** (Search), **AEO** (Answer Engines), and **GEO** (Generative AI citation clarity).
- **Schema JSON-LD, `llms.txt` & `robots.txt`:** Generate valid Schema.org JSON-LD blocks, clean `llms.txt` site summaries, and AI crawler `robots.txt` snippets.
- **Content Briefs & Browser SPA Handoff:** Manage SEO briefs with 1-click **Push to Work Board**, or click **Audit in SEO Studio** inside **Built-In Browser** to score a live JS-rendered Next.js/React page directly.

### Programming Studio & REALM Autonomy Tiers (`Warrior + Mage`)
- **Git Status & Diff:** Inspect active branch, staged/unstaged changes, and unified diffs; create local commits behind **REALM Tier 3 Player Approval**.
- **Auto-Detected Test & Lint Runner:** Detects project toolchains (`pytest`, `ruff`, `pyright`, `npm test`, `cargo test`, `go test`, etc.) and runs safe `shell=False` presets under REALM Autonomy Tiers.
- **API Lab & Destination-Bound Secrets (`{{secret:slug}}`):** Test local or external HTTP endpoints with saved Servers, Test Users, `curl` import, and test suites. Click **Bound Secrets** in the API Lab top bar to store an API key locked to **one exact origin** (for example `https://api.example.com` or `http://127.0.0.1:3000`; plain `http://` is rejected outside `localhost`/loopback). Copy the placeholder (`{{secret:my_key}}`) into request headers, JSON bodies, or HTTP MCP server configs instead of pasting the real token:
  - REALM only injects the real value at the exact moment a request leaves for the matching origin — if the URL points anywhere else, REALM **blocks the request** immediately and logs the denial.
  - Real values are never echoed back in API responses, error messages, copied `curl` commands, backups, or AI prompts.
- **Official REALM v2.0 `DECISIONS/` Ledger:** Records immutable, append-only Architecture Decision Records in `<area>/DECISIONS/` with **Supersede** links to replace outdated calls cleanly without rewriting history.
- **Spec-to-Code Handoff:** Pull any `REQ-*` from Requirements Studio into a structured Warrior implementation brief and starter test stub.
- **Autonomy Tiers & Lifecycle Hooks Tabs:** Inspect or patch Workspace and per-Character Autonomy Ceilings (`autonomy.json`), or manage deterministic **Lifecycle Hooks** (`PreToolUse`, `PostToolUse`, `OnStop`) that guard every Agent Mode tool call outside the LLM — see [Agents, REALM Classes & Answer Formats](AGENTS_AND_FORMATS.md).

### Copilot Agent Mode, Workspace Rules (`AGENTS.md`), Rewind, Sandbox & Spec Check
- **Open Agent Mode:** Click the **Right Sidebar** toggle button in the top-right corner (`⌘J` / `Ctrl+J`), select **Copilot**, open the **Options** menu in the Copilot header, and switch **Workspace File Tools** ON. (Leave it OFF for normal grounded chat and native Built-In Browser assistance.)
- **Bounded Tool Loop & Auto-Verify:** Describe a multi-step task (e.g., *"Inspect the codebase, fix the bug, and run tests"*). REALM streams a live **Execution Plan**, collapsible tool steps (`list_files`, `grep_search`, `read_file`, surgical `edit_file`, `write_file`, `spawn_subagent`), inline diffs, **Auto-Verify** test/lint self-repair cycles, and **Tier 3 Approve Once / Deny** cards before any shell command or irreversible step.
- **Pre-Tool Checkpoints (`↺ Rewind`), Duplicate-Action Protection & Git Worktrees:** Before modifying any workspace file, REALM automatically writes a crash-safe undo snapshot so you can restore files with one click (**↺ Rewind**). Approved MCP and workflow actions also carry durable idempotency keys behind the scenes so retrying or resuming never accidentally runs the same external action twice. In Git repositories, turn on **Git Worktree** in the Copilot Options menu to stage edits in an isolated temporary branch and review **Merge to Workspace** or **Discard Worktree** when done.
- **Opt-In No-Internet Sandbox (`Sandbox (No Egress)`):** When **Workspace File Tools** is ON and Docker Desktop (or `sbx`) is installed and running on your machine, a **Sandbox (No Egress)** switch appears in the Copilot Options menu (default **OFF**; stays hidden automatically if Docker/`sbx` is not available so everyday users never see a broken toggle). Turning it ON runs verification checks inside a hardened read-only container with `--network=none` so untrusted test scripts cannot contact the internet — and fails closed rather than silently running on your host if the container runtime stops.
- **Independent Spec Check (`REQ-*` & Gherkin):** Prevents an AI coding agent from "grading its own homework." Whenever your workspace has at least one active requirement in **Requirements Studio**, an **Independent Spec Check** switch appears in the Copilot Options menu (stays hidden when there are no requirements). When enabled, after edits finish REALM checks whether your tests reference each `REQ-*` ID and include `Given / When / Then` acceptance criteria, then runs an isolated read-only reviewer that never saw the coding agent's chat reasoning and displays a **`✓ Specs Verified` / `✕ Spec Gaps`** summary card.
- **Workspace Constitution (`AGENTS.md` / `REALM.md` / `CLAUDE.md`):** Drop an `AGENTS.md`, `REALM.md`, `CLAUDE.md`, or `.realm/rules.md` file into any workspace to teach agents your project rules automatically. Click the **Inspector** tab in the Right Sidebar to verify the active rules file (and click **Trust Workspace Rules** if working inside an external Linked Folder).
- **Dual-Speed Utility Model:** In **Settings → AI & Voice**, optionally assign a fast local model (`utility_provider` / `utility_model`) to handle mechanical compaction and read-only research subagents while your primary model focuses on planning and edits.

### Built-In Browser & Autonomous Web Pilot (`Hunter`)
- **Browse from Chat or Copilot:** Ask the selected model to summarize the current tab or open a public URL. REALM uses the provider’s browser tool protocol with your existing model and connection settings. [Browser provider compatibility](INTEGRATIONS.md#browser-requests-from-chat-and-copilot)
- **Isolated Local Engine:** The desktop package includes a separate Chromium runtime for Browser Pilot. Its profile lives inside `<data_dir>/.browser_profile`, separate from your personal browser cookies and logins. Standard tabs share site sign-ins for the current Chromium session. Private tabs have separate sign-ins, and site sign-ins clear when the Chromium session closes.
- **Autonomous Web Pilot Goal Bar:** Enter a natural-language goal (e.g., *"Inspect pricing page and summarize the 3 tiers"*). Hunter extracts a compact interactive DOM Accessibility map wrapped in `<untrusted_reach_webpage>`, runs **Tier 1** navigation and scrolling automatically, and **pauses for your explicit Tier 3 Step-In Approval** (*Approve Once as Player*) before clicking, typing, or submitting anything.
- **Bookmarks, Clip & SEO Audit:** Save per-area bookmarks, click **Clip to Codex** to archive rendered pages as Markdown (`<area>/clips/`), or click **Audit in SEO Studio** for instant live-DOM scoring.

### Messaging Channels Bridge (`Cleric`)
- **Inbox & Offline Capture Parser:** Test or review mobile messages parsed 100% offline into **Health & Vitality** metrics (e.g., `78.2kg, 500ml water, 6k run 35min`, `symptom: ...`), **Work OS Tasks** (`task: ... due YYYY-MM-DD #high`), or **Codex Inbox notes** (`<area>/inbox/mobile-inbox.md`). Click **Approve & Apply** per item, or toggle **Auto-apply Tier 1 captures** (automatically respects REALM Autonomy ceilings).
- **Apple Shortcuts / Local Webhook:** Rotate and copy your owner-only (`0o600`) Bearer token and ready-to-paste `curl` / Shortcuts JSON payload pointing to `POST /api/channels/webhook`. Works even while Local-Only Lock is ON.
- **Opt-In Telegram Bot:** Save your `@BotFather` token (`0o600`), add at least one personal numeric **Allowed Chat ID** (fail-closed — unknown chats are silently ignored), click **Poll Telegram Now**, and send optional outbound replies behind **REALM Tier 3 Player Approval** (blocked with `403` while Local-Only Lock is ON).

### Social, Media & Reels Studio (`Bard + Hunter`)
- **Atomize & Hunter Hook Linter:** Turn a rough idea or any Codex document into platform-native drafts (LinkedIn + Carousel outline, X/Threads, IG Reels / YT Shorts beat sheets, Newsletter) paired with your **Brand Voice** and permitted Person Card *Work* facet, automatically scored (`0–100`) offline by Hunter for opening hook clarity, length bounds, and zero AI clichés.
- **Content Calendar:** Filter drafts by status (`Idea`, `Draft`, `Scheduled`, `Posted`), assign publish dates, and push publishing tasks straight to **Work OS Board**.
- **Carousels, Graphics & Local Quick Reels:** Export **4:5 PDF Carousels** (auto-stamped with your workspace logo), **PNG Quote / Square 1:1 / 16:9 Thumbnail Graphics**, **`.srt` Captions**, and ready-to-post **Asset Packs (`.zip`)** 100% locally with zero extra installs. If local `ffmpeg` is installed, render **9:16 Quick Reels (`.mp4`)** under REALM Tier 2 controls — or click **Open Creator MCP Presets** to connect **OpenCut**, **Concat**, **Remotion**, or **ComfyUI** inside AI Forge.

### Solo Finance, Receipts & Invoices (`Cleric` · Strict Local-Only)
- **Expenses & OCR Receipt Parser:** Log expenses manually or click **Parse OCR Receipt** on pasted text or any OCR'd Codex receipt document to automatically extract merchant, ISO/EU date, currency, and total.
- **Subscriptions Burn Rate:** Track monthly and yearly recurring tools with live monthly/annual burn-rate rollups.
- **Time-to-Invoice Branded PDF & Tax CSV:** See your tracked hours directly from **Work OS → Impact Ledger**, generate clean A4 **Branded PDF Invoices** (stamped with your workspace logo and theme accent), toggle Draft/Sent/Paid statuses, and export a formula-injection-safe **Accountant Tax CSV** (`finance.json` stays `0o600` locally and is never indexed by RAG or synced to cloud). *Personal bookkeeping helper — not certified tax, legal, or accounting software.*

### Background Presence & Private Mobile Companion PWA
- **Menu Bar / System Tray & Launch at Login:** Toggle in **Settings → Desktop & Shortcuts** to keep Scheduled Routines, Briefings, and local Apple Shortcuts webhooks running quietly when you close the desktop window.
- **Read-Only External `.ics` Calendar Feeds:** In **Work OS → Calendar**, subscribe to read-only Apple, Google, or Outlook `.ics`/`webcal://` URLs (when Local-Only Lock is off) so your calendar view and Cleric Morning Briefings include today's external meetings without OAuth credentials.
- **Private LAN / Tailscale Mobile Companion (`/companion`):** OFF by default (strict `127.0.0.1`). Enable under **Settings → Companion & Backup** to display a local QR code and pairing token for your phone on private Wi-Fi or Tailscale (`100.64.0.0/10`) with instant 1-click **Rotate & Revoke Devices**.

---

## 6. Keyboard Shortcuts & 3-Symbol Grammar (`@`, `/`, `#`)

Every panel and studio is reachable via clickable toolbar buttons, rail icons, and tabs. If you prefer a **mouse-first workflow** or want to prevent shortcut collisions with other apps, open **Settings → Desktop & Shortcuts** and switch **Enable Global Keyboard Shortcuts** OFF (standard Copy, Paste, Cut, Undo, Select All, Enter, and Escape always stay active).

When shortcuts are enabled, press **`?`** (when not typing) or **`⌘/`** (`Ctrl+/`) — or click the **`?` Help** button in the bottom-left utility footer — to open the **Quick Guide & Shortcuts** dialog.

| Shortcut | Action |
|---|---|
| `⌘K` / `Ctrl+K` | **Command Palette** — fuzzy search documents, recent chats, agents, workspaces, modules, and actions |
| `⌘P` / `Ctrl+P` | **Quick Open File** — fuzzy jump directly to any Markdown or code file in a center tab |
| `⌘J` / `Ctrl+J` | Toggle **Right Sidebar Copilot** |
| `` Ctrl+` `` | Toggle **Bottom Panel Terminal** |
| `⌘I` / `Ctrl+I` | Toggle **Engine Inspector** (Context Meter, Compress Context, Retrieval X-Ray) |
| `⌘S` / `Ctrl+S` | Save the active Markdown or Code Editor tab |
| `⌘/` / `Ctrl+/` or `?` | Open **Quick Guide & Shortcuts** |
| `/` (in main chat) | Open **Slash Commands** (`/explain`, `/summarize`, `/quiz`, `/compare`, `/factcheck`, `/translate`, or `/<format>`) |
| `@` (in main chat) | Summon any specialist agent for a single turn (e.g., `@Lisbeth`, `@Erika`, `@Salander`) |
| `#` (in Copilot) | Attach additional workspace files (`#API.md`, `#server.js`) as context chips |
| `F` (in Graph View) | Focus the 2D Knowledge Graph filter |
| `Esc` | Stop an answer or close the open dialog/popover |

---

## 7. Engine Inspector & Retrieval X-Ray (`⌘I` / `Ctrl+I`)

Open the right-hand **Engine Inspector** during any chat to see exactly what the model sees:

- **Context Window Meter & Auto-Compaction:** Tracks token utilization against the active model's context budget, displays **prompt cache hits (`cached`)** when supported by your provider, and automatically compacts older turns cleanly once utilization passes `78%` (or click **Compress Context** manually anytime).
- **Workspace Constitution Card:** Shows whether `AGENTS.md` / `REALM.md` / `CLAUDE.md` / `.realm/rules.md` is active for the current workspace and provides the 1-click **Trust Workspace Rules** control for external Linked Folders.
- **Retrieval X-Ray:** Displays per-passage **BM25**, **Vector Cosine**, and **RRF** scores. Click **Pin** to force a source into the next answer or **Mute** to exclude a noisy passage before re-running.
- **Mid-Chat File Attachments:** Click `+` inside the prompt pill to attach temporary files directly to the current conversation (shown as removable chips above the active input).
- **Opt-In Web Search:** Enable the Globe toggle under **Settings → RAG & Search** (DuckDuckGo, Ollama Web Search, or self-hosted SearXNG) to augment individual replies with live web snippets when Local-Only Lock is off.

---

## 8. Study Cards, Socratic Quiz, Gap Scan & Audio Briefings

- **Study Cards:** Open from **Library** (with `Study & Presentations` enabled) to generate active-recall flashcards from your guides (configurable count, optional AI card generation, spaced-repetition rating `1 Hard` / `2 Good` / `3 Easy`, **Socratic Quiz** mode, and **Anki `.tsv` export**).
- **Knowledge Gap Scan:** Detects thin coverage, orphan topics, and missing documentation sections across your active area.
- **Audio Briefings (Offline):** Generate Solo or Two-Voice Duo audio briefings (`.wav` + downloadable Markdown script) locally using Phonon TTS, or switch to OpenAI / ElevenLabs TTS when Cloud APIs are enabled.
- Set the global speech model and voice in **Settings → Voice & Audio**. To override it for an agent, open **Agent Team**, select **Edit agent**, and adjust **Voice output**. Use **Preview voice** to hear the selection, then select **Save Agent**. Choose **Use global audio** to restore inheritance.
- Set an agent’s default answer format in **Agent Team → Edit Agent**. Set the shared fallback under **Answer Formats → Workspace default answer format**. A format selected in Copilot or pinned in main chat takes priority. **Synthesize Now** applies the selected format to the current conversation once.
- Use the microphone to dictate with Whisper, or enable **Hands-Free Voice Loop** in **Voice & Audio**. Live Voice and read-aloud use the voice of the agent that wrote the reply. Cloud voices require cloud access and a configured API key for the selected provider.
- **2D Knowledge Graph:** Visualize clusters across the active area or all areas with smooth trackpad zoom, topic filtering, and clickable jump-to-reader nodes.

---

## 9. Appearance, Accessibility, Languages & Backups

- **Languages:** Switch instantly between **English**, **Deutsch**, and **Español** in **Settings → General** (all labels, modules, starter prompts, confirmations, modals, and Quick Guide translate live).
- **Themes & Reading Comfort (WCAG 2.1 AA):** Choose **System / Dark / Light (Clear)**, pick from **seven built-in themes** or create a named theme, toggle **Fix Global Theme** (off = follows each active agent's palette; on = locks one theme across every agent and view), toggle **Sync Terminal Theme** (syncs the integrated terminal to the active theme, or switch off for a classic neutral terminal from either the terminal bar or Appearance), customize Primary Accent and Ambient Glow, upload a custom workspace logo, select **Default / Hyperlegible / Dyslexia** fonts, adjust **S / M / L / XL** text size and **Focus / Normal / Wide** line measure, or enable **High-Contrast Focus**, **Reduce Motion**, and **Eco Mode**.
- **ZIP Backup & Restore:** Open **Settings → Companion & Backup**. The ZIP covers the primary workspace’s text documents, empty folders, single-area chats, portable appearance settings, named themes, and supported studio data, including social drafts. Combined chats, original binary attachments, private Health and Finance stores, credentials, and model weights need separate handling. Keep the ZIP private because it contains workspace and chat text. The limit is 64 MiB total, 15 MiB per file, and 2,048 archive entries.
- **Restore safely:** Restore into a managed workspace. Start with a fresh workspace or profile if guides, chat IDs, named themes, or studio data already differ. Restored routines and workflows start paused. Existing studio choices, privacy restrictions, and tighter budgets are preserved. Review any archived skills or workspace instructions before bringing them back into service.
- **Restoring agent settings:** A backup includes named themes and per-agent voice preferences. Review the custom agent instructions when Restore prompts you, then confirm to add them to Agent Team. The current agent stays selected, existing agent and voice edits are preserved, and voice preferences must satisfy the destination profile’s Local-Only Lock and provider policy.
- **Person Card & Calendar Scheduled Routines:** Open **Living Memory & Briefings** (or `⌘K` → *Person Card* / *Routines*) to configure your faceted **Person Card** with per-agent/per-class visibility and a live Local vs. Cloud transparency preview, or create real calendar **Scheduled Routines** (e.g., *Every Monday at 07:00*) with local-first routing, 24h missed-run catch-up, **Pre-Flight Action Plans**, and 1-click **Approve & Run** cards inside **Briefings**. Workflows Studio shares the exact same calendar picker.
- **Custom OpenAI-Compatible Endpoint & Activity Log:** Select **Custom / Gateway** under **Settings → AI & Voice** to connect LM Studio (`http://127.0.0.1:1234/v1` works even while Local-Only Lock is ON), local vLLM, LiteLLM, or Azure OpenAI. Under **Settings → Privacy & GDPR Audit**, export your local structured **Activity Log** as `.jsonl` or `.csv` anytime.


## 10. Desktop Updates

- Open **REALM Engine → Check for Updates…** on macOS, use the **Help** menu, or open **Settings → Updates**. The check contacts GitHub for public release information. Strict Local-Only Lock blocks the in-app check. **Release notes** opens in your browser.
- If a compatible installer is listed, download it in your browser. Back up the workspace, save open edits, quit REALM, then install the new app and reopen your workspace.
- Use **Modules Hub** to turn built-in studios on or off. Use **Manage Private AI** for model downloads and removals. Installing an app update and managing device downloads are separate actions.
