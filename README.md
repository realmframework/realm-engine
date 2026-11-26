# REALM Knowledge Engine (`realm-engine`)

A local-first, privacy-hardened **Company-of-One Operating System, AI Knowledge Workbench, Hybrid RAG Engine & Modular Studio Suite** built on the [REALM Framework v2.0](https://realmframework.org/) with FastAPI, strict Pydantic v2 contracts, and a Gemini-Stitch luminous glass desktop & web interface (Dark & Light WCAG 2.1 AA themes, English / Deutsch / Español).

Start with a **Lean Core** — grounded multi-turn AI chat, **Code & Markdown IDE tabs** (45+ document, spreadsheet, presentation, image OCR, audio transcription, and source-code formats + in-place Linked Folders), **Right Sidebar Copilot** (with **Chat** and bounded **Agent Mode** multi-step tool loop, Auto-Verify, Lifecycle Hooks, Turn Checkpoints/Rewind & Git Worktrees), **Built-in Private AI** (zero external Ollama setup required), **REALM v2.0 5-Class Specialist Agents**, **Living Memory (`USER.md` / `MEMORY.md`) & Heartbeat**, **2D Knowledge Graph**, and **GDPR/DSGVO PII redaction** — and switch on any of **13 self-contained opt-in modules** inside the **Modules Hub** (individually or via 1-click Role Starter Packs) without bloating your workspace or deleting data when toggled off.

![REALM Engine — Dark IDE Workbench with Code Editor, Files Explorer & Copilot](docs/assets/realm-workspace-dark.png)

<details>
<summary>Preview Light (Clear) Mode</summary>

![REALM Engine — Light Mode IDE Workbench](docs/assets/realm-workspace-light.png)

</details>

---

## Highlights

- **100% Local-First & Private by Default:** Starts with **Strict Local-Only Lock** enabled, zero external CDN or telemetry requests, loopback-only binding, strict Host/Origin/CSRF/CSP middleware, `0o600` owner-only local secret storage, and automatic skipping of `.env*`, credentials, lockfiles, and build folders (`node_modules/`, `dist/`, `.venv/`, `__pycache__/`).
- **Lean Core + 13 Self-Contained Opt-In Modules (`Modules Hub`):**
  - Fresh workspaces start lean and calm; enable only the studios you need (or apply 1-click **Role Starter Packs**: *Everyday & Study*, *Solo Creator*, *Builder & Dev*) and bind a preferred REALM agent to each module. Disabling a module cleanly hides its rail icons, bottom-panel tabs, and command-palette actions while keeping your files intact on disk.
  - **All 13 Ready Modules:**
    1. **Work OS & Project Management** *(Mage)* — Kanban Board, Local Calendar (`.ics` + read-only external `.ics`/`webcal://` feeds), Focus Seasons & Goals, Time & Impact ROI Ledger.
    2. **Workflows & Automation** *(Warrior)* — Visual node-graph multi-agent pipelines with calendar schedules and cross-studio nodes (`Web Pilot Read` [Tier 1], `Social Atomize` [Tier 2], `MCP Tool` [Tier 3]) plus 5 starter templates.
    3. **Developer & Integrated Terminal** *(Warrior)* — Built-in PTY/ANSI shell (`` Ctrl+` ``) with Theme-Synced / Classic Neutral toggle & `Send to Copilot`.
    4. **Study & Presentations** *(Bard)* — Active Recall Study Cards, Socratic Quiz, Anki `.tsv`, Slide Decks (`.pptx`/`.pdf`), and offline Solo/Duo Audio Briefings.
    5. **AI Engineering & Creator Forge** *(Mage / Hunter)* — File-first `SKILL.md` skills with progressive disclosure & Skill Wizard/Converter, guarded **MCP Client Hub** (schema inspector + per-tool `allow`/`ask`/`block` + 1-click **Creator MCP Presets** for OpenCut, Concat, Remotion, ComfyUI & local OS notes), **A2A Agent Cards** (`/.well-known/agent.json`), internal party delegation & opt-in Tier 3 guarded **External A2A Peers**, and shareable declarative **Blueprint Packs (`.realm-pack.zip`)**.
    6. **Health & Vitality** *(Cleric · Strict Local-Only)* — Weight & 7-day average, water hydration, sitting/standing posture, sleep, workouts & streaks, symptom notes, doctor appointments, opt-in cycle log, dedicated Health Calendar with optional masked Work Calendar sync, local **Apple Health XML/ZIP & CSV importer**, plus weekly Markdown, `.ics`, and CSV exports.
    7. **Requirements Engineering Studio** *(Mage + Hunter)* — `REQ-*` catalog, MoSCoW prioritization, Gherkin Given/When/Then acceptance criteria, Hunter IEEE 29148 ambiguity linter, responsive Traceability Matrix, frozen baselines with scope-drift tracking, Work Board task push, and SRS/Gherkin/CSV exports.
    8. **SEO, AEO & GEO Growth Studio** *(Bard + Hunter)* — Offline Markdown/HTML and SSRF-guarded live URL scoring across Search (SEO), Answer Engines (AEO), and Generative AI (GEO), Schema.org JSON-LD builder, `llms.txt` & `robots.txt` generators, Content Briefs + Work Board push, and live SPA DOM handoff from Built-In Browser.
    9. **Programming Studio** *(Warrior + Mage)* — Git status/diff viewer + Tier 3 local commit, auto-detected `shell=False` test/lint presets, append-only official REALM v2.0 `DECISIONS/` (ADR) ledger with Supersede linking, and Spec-to-Code handoff from Requirements Studio.
    10. **Built-In Browser & Autonomous Web Pilot** *(Hunter)* — Isolated Chromium browser pane with a dedicated runtime (`<data_dir>/.browser_profile`, zero personal cookies) with goal-driven **Autonomous Web Pilot** (DOM Accessibility snapshot, bounded multi-step trace, `<untrusted_reach_webpage>` safety framing, SSRF & Local-Only Lock guards, **REALM Tier 3 Step-In Pause** before clicks/typing), 1-click **Clip to Codex**, and 1-click **Audit in SEO Studio** on live JS-rendered DOMs.
    11. **Messaging Channels Bridge** *(Cleric)* — Opt-in mobile capture via authenticated local **Apple Shortcuts / Signal-Bridge Webhook** (`0o600` Bearer token) and fail-closed allowlisted **Telegram Bot** long-poll; 100% offline parser routes incoming texts into **Health & Vitality**, **Work OS Tasks**, or **Codex Inbox (`mobile-inbox.md`)** with review queue and REALM Tier 3 outbound reply approval.
    12. **Social, Media & Reels Studio** *(Bard + Hunter)* — 100% local creator studio: Multi-Platform Content Atomizer (LinkedIn + Carousel outline, X/Threads, IG Reels / YT Shorts beat sheets, Newsletter) paired with Brand Voice & Person Card *Work* facet, zero-token **Hunter Hook & Cliché Linter (`0–100`)**, Editorial Calendar + Work Board push, zero-dependency **4:5 PDF Carousel** (`fpdf2`, auto-branded with workspace logo), **PNG Quote/Thumbnail Graphics** (`Pillow`), **`.srt` Captions**, **Asset Pack `.zip`**, optional auto-detected local `ffmpeg` **9:16 Quick Reel `.mp4`** renderer (`shell=False`, Tier 2 gated), and 1-click bridge to OpenCut/Concat/Remotion/ComfyUI MCP presets.
    13. **Solo Finance, Receipts & Invoices** *(Cleric · Strict Local-Only)* — Personal bookkeeping helper (`0o600` `finance.json`, excluded from RAG & cloud) with deterministic **OCR Receipt Parser** from scanned Codex receipts, recurring **Subscriptions Burn Rate**, **Time-to-Invoice Branded PDF** (`fpdf2` + workspace logo + Impact Ledger tracked hours), and formula-injection-safe **Accountant Tax CSV**.
- **REALM Agentic Harness Core (Copilot Agent Mode, Workspace Constitution, Lifecycle Hooks & Rewind):**
  - **Copilot `Chat | Agent` Mode:** Click the Right Sidebar icon → **Copilot → Agent** to run a bounded multi-step local tool loop (`list_files`, `grep_search`, `read_file`, surgical `edit_file`, `write_file`, `run_verification`, Tier 3 `run_command`, `update_plan`, `spawn_subagent`) using native provider tool calling (with `<tool_call>` fallback for local models), live plan checklists, collapsible diffs, **Auto-Verify** self-repair cycles, **Turn Checkpoints with 1-click `↺ Rewind`**, and optional **Git Worktree** isolated branches with Merge/Discard review.
  - **Workspace Constitution (`AGENTS.md` / `REALM.md` / `CLAUDE.md` / `.realm/rules.md`):** Auto-discovers project rules for every workspace (inspectable in the Right Sidebar **Inspector** tab, with an explicit trust toggle for external Linked Folders), plus **prefix-stable multi-turn prompt caching** (Anthropic `cache_control` + `cache_read_tokens` telemetry), automatic threshold **context compaction**, and head/tail tool-output spooling.
  - **Deterministic Lifecycle Hooks & Dual-Speed Utility Model:** Configure `PreToolUse`, `PostToolUse`, and `OnStop` hard rules outside the LLM inside **Programming Studio → Lifecycle Hooks** (or via the **Hooks** button in Copilot Agent Mode), optionally assign a fast local **Dual-Speed Utility Model** in **Settings → AI & Voice** for compaction & read-only research subagents, and toggle **Enable Global Keyboard Shortcuts** ON/OFF in **Settings → Workspace** to avoid shortcut collisions.
- **Everyday Offline Power & Private Mobile Companion:**
  - **100% Offline Voice & Multimodal Ingestion:** Auto-detected local Whisper STT (`whisper-cpp` / `mlx_whisper` / `whisper` CLI) lets the prompt microphone and uploaded audio notes (`.m4a`, `.mp3`, `.wav`, `.ogg`, `.webm`) transcribe cleanly even while **Strict Local-Only Lock** is ON; local **Image OCR** (macOS Apple Vision / `tesseract`) + optional local Ollama vision + **Scanned PDF OCR Rescue** turn photos, screenshots, and scanned receipts into searchable Codex Markdown.
  - **Desktop Menu Bar / System Tray & Launch at Login:** Opt-in background presence in Settings → Workspace keeps Scheduled Routines, Briefings, and local webhooks alive quietly when closing the window.
  - **Opt-In Private LAN / Tailscale Mobile Companion PWA (`/companion`):** OFF by default (strict `127.0.0.1`). When enabled in Settings → Workspace, pairs your phone via an offline-rendered local **QR code** and `HttpOnly; SameSite=Strict` HMAC cookie restricted strictly to RFC 1918 LAN and Tailscale (`100.64.0.0/10`) peers (Briefings, Quick Capture, Vault Search, Social Drafts).
- **Authentic REALM Framework v2.0 — 5 Operating Classes & Platform Autonomy Tiers:**
  - **5 Optional Operating Classes + Classless Mode:** **Warrior**, **Mage**, **Hunter**, **Cleric**, and **Bard** (or **Custom / Classless**) — recognized at a glance via bespoke color-coded 1.65px geometric SVG icons across Chat headers, `@mention` search (supports `@cleric`, `@warrior`, etc.), Sidebar, and Copilot; plus 1-click **Duplicate / Clone-as-Class**, safe in-place reclassification, guided `mode` / `reach` / `owes_back` fields, 8 built-in specialist personas, and 13 structured Answer Formats.
  - **App-Wide Platform Autonomy Tiers & Evidence-Backed Patches (`autonomy.json`):** Enforces REALM v2.0's reversibility-cut **Tier 1 / Tier 2 / Tier 3** boundaries across **Programming Studio**, **Built-In Browser**, **Workflows** (read nodes never gated; Tier 2 pipelines pause with inline *Approve & Run Once*), **MCP Client Hub** (local reads vs. remote/mutating Tier 3 calls), **Copilot** (Tier 1/2 action badges), and **Agents Roster & Editor** (per-agent override pills & 1-click patching) — with an immutable Patch Ledger where raising any ceiling requires documented reliability evidence.
- **Person Card, Living Memory (`USER.md` / `MEMORY.md`) & Calendar Scheduled Routines:** Define yourself once in structured, `0o600` local **Person Card** facets (*Core*, *Work*, *Health*, *Personal*, plus custom facets) with per-agent/per-class visibility controls, a **hard Local-Only cloud guard** (preventing Health/Personal facets from ever entering cloud LLM prompts or backups), and a live transparency preview. Schedule any agent or workflow on a real calendar (*Daily*, *Weekdays*, *Every Monday at 07:00*, *Monthly*) with local-first routing, polite 24-hour missed-run catch-up, **Pre-Flight Action Plans**, and interactive **Briefings** pause/approve handoff cards.
- **Built-in Private AI + Ollama + Custom Gateways + 7 Cloud Providers:** Run offline out of the box with REALM's managed **`llama-server` sidecar** (5-tier hardware-matched Apache 2.0 catalog), connect local [Ollama](https://ollama.com/download), configure any **Custom OpenAI-Compatible Endpoint** (LM Studio, local vLLM, LiteLLM, Azure OpenAI EU), or optionally unlock OpenAI, Gemini, Anthropic, Kimi, DeepSeek, xAI, and Mistral behind a daily spend guard.
- **Invisible Enterprise Trust Layer (Zero Clutter for Everyday Users):** Complete full-workspace ZIP backups (covering all studio stores, agents, skills, living memory, and autonomy rules while strictly excluding secrets and private health data), append-only `0o600` structured Activity Audit Logs (`logs/audit.jsonl`, exportable as JSONL/CSV), and an optional file-based IT **Admin Policy Lock (`policy.json`)** that stays 100% invisible unless deployed.
- **4-Zone IDE Workbench, Copilot (`⌘J`) & Hybrid RAG Inspector (`⌘I`):**
  - Left Activity Rail + VS Code-style Files Explorer (live filter, `Expand/Collapse All`, `Auto-reveal`, `Always open in new tab`, `+ New File`/`+ New Note`, Rename/Duplicate/Move/Delete, GDPR Anonymize), Center tabbed Markdown & Code Editor (line numbers, `Ln/Col`, `⌘S`, tab Pin/Unpin, Working/Unread/Modified indicators, app-wide Unsaved Guard), `⌘P` Quick Open, `⌘K` Command Palette, Highlight-to-Copilot, `#file` multi-doc chips, inline diff previews + universal 1-click Undo, and BM25 + Vector Cosine RRF with Retrieval X-Ray (Pin/Mute) and lossless Compress Context.
- **Accessibility, Themes & Multilingual UI:** **English**, **Deutsch**, and **Español**; **15 WCAG 2.1 AA Dark/Light palettes** with **Fix Global Theme** and **Sync Terminal Theme** toggles; Hyperlegible & Dyslexia fonts, S–XL text scaling, High-Contrast Focus, Reduce Motion, and **Eco Mode**.
- **Developer & Headless Integrations:** Opt-in loopback-only **OpenAI-compatible `/v1` API**, terminal CLI (`realm-engine ask`), **stdio MCP server** (`realm-engine mcp`), outbound **MCP Client Hub**, **A2A Agent Cards** (`/.well-known/agent.json`), and **Headless Read-Only Public API** (`REALM_MODE=public`).

---

## Quickstart

### Download Desktop App (macOS & Windows)

Download signed/packaged releases from [**GitHub → Releases**](https://github.com/realmframework/realm-engine/releases):

| Platform | Download | Install & Notes |
|---|---|---|
| **macOS — Apple Silicon (M1–M4, 2020+)** | `REALM-Engine-<ver>-macos-apple-silicon.dmg` | Open the `.dmg`, drag **REALM Engine** to **Applications**, and launch. Native WebKit desktop window with clean `⌘Q` shutdown. |
| **macOS — Intel** | `REALM-Engine-<ver>-macos-intel.dmg` | Open the `.dmg`, drag **REALM Engine** to **Applications**, and launch. |
| **Windows 10 / 11 (64-bit)** | `REALM-Engine-<ver>-windows-x64-setup.exe` *(or `-portable.zip`)* | Run the per-user installer (no Admin needed, EN/DE/ES wizard) or extract the portable folder. Uses Edge WebView2 automatically and falls back cleanly to your default browser if WebView2 is absent. |

- **Private desktop storage:** Vaults, chats, module stores, logs (`logs/realm-engine.log`, `0600`), isolated browser profile (`.browser_profile`), and saved API keys live in `~/Library/Application Support/REALM Engine/` (macOS), `%APPDATA%\REALM Engine\` (Windows), or `~/.local/share/realm-engine/` (Linux).
- **Verify downloads:** Every release ships a `SHA256SUMS.txt` checksum manifest. Maintainer build, signing, and Apple notarization instructions live in [packaging/RELEASING.md](packaging/RELEASING.md).

### Run From Source (macOS, Windows & Linux)

Install [uv](https://docs.astral.sh/uv/), then launch directly:

- **macOS:** Double-click `start.command` (or `./start.command`)
- **Windows:** Double-click `start.bat` (or `start.bat`)
- **Linux:** Run `./start.sh`

All launchers run `uv run python main.py --desktop` on `http://127.0.0.1:8000`. To launch the native WebView window from source, run `uv run --group desktop python desktop_app.py`.

### CLI, Python Package & MCP Server

```bash
# Local web server (open http://127.0.0.1:8000)
uv run python main.py

# Or via the installed console script (pip / uv tool install)
realm-engine --port 8080 --data-dir /path/to/my-vaults

# One-shot grounded CLI query (optional --json, --area, --model)
realm-engine ask "Summarize our deployment checklist"

# Start stdio Model Context Protocol (MCP) server for Claude Desktop / Cursor / VS Code
realm-engine mcp

# Pre-build index.json embeddings offline (ollama | openai | mistral | gemini)
uv run python main.py --build-index --embed-provider ollama

# Print application version
realm-engine --version
```

### Docker / Docker Compose

```bash
docker compose up
```

Open `http://127.0.0.1:8000` (override host port with `REALM_PORT`). Runs as an unprivileged user (`uid 1000`, `HOME=/data`) and persists vaults and settings in the `realm-data` volume.

---

## Documentation

| Guide | What It Covers |
|---|---|
| [User Guide](docs/USER_GUIDE.md) | Workspaces, 45+ doc/code/OCR/audio formats, Linked Folders, Modules Hub & all 13 opt-in studios (Work OS, Workflows, Terminal, Study, AI Forge, Health & Vitality, Requirements, SEO/AEO/GEO, Programming, Built-In Browser, Messaging Channels Bridge, Social Studio, Solo Finance), Living Memory & Heartbeat, Desktop Tray, Private Mobile Companion PWA, Copilot (`⌘J` / `#file`), `⌘P` Quick Open, `⌘K` Command Palette, Inspector (`⌘I`), and Backups. |
| [Agents, REALM Classes & Answer Formats](docs/AGENTS_AND_FORMATS.md) | Authentic REALM Framework v2.0 5 Classes (Warrior, Mage, Hunter, Cleric, Bard), Character Files (`secondary_classes`, `mode`, `reach`, `owes_back`), Platform Autonomy Tiers 1–3 & Patches, `@mention` summons, per-agent model pinning & RAM safety, Second Opinion, and 13 structured Answer Formats. |
| [Integrations, Protocols & Public API](docs/INTEGRATIONS.md) | `SKILL.md` Skills, outbound MCP Client Hub, A2A Agent Cards (`/.well-known/agent.json`) & party delegation, `.realm-pack.zip` Blueprint Packs, isolated CDP Built-In Browser, Messaging Channels Bridge (Apple Shortcuts/Webhook & Telegram), local OpenAI-compatible `/v1` API, `realm-engine ask` CLI, `realm-engine mcp` server, and Headless Read-Only Public API (`REALM_MODE=public`). |
| [Privacy, Security & Compliance](docs/PRIVACY_AND_COMPLIANCE.md) | Threat model, Strict Local-Only Lock, optional IT `policy.json` lock, append-only `audit.jsonl` export, localhost CSRF/SSRF/CSP perimeter, REALM Autonomy Tiers & Reach boundaries, isolated browser profile & CDP security, local-only Health guarantee, MCP/Pack safety, Copilot prompt-injection defense, secret-file ignores, GDPR/DSGVO redaction, and EU AI Act audit reports. |
| [Building Custom Modules](docs/BUILDING_MODULES.md) | 6-step developer guide for authoring private or open-source vertical-slice REALM modules and deploying read-only `policy.json` organization policies. |
| [Packaging & Releasing](packaging/RELEASING.md) | Building macOS `.dmg` (signed & notarized), Windows `.exe`/`.zip`, Linux launchers, Python wheels, and Docker images. |
| [Security Policy](SECURITY.md) | Responsible vulnerability disclosure and supported versions. |
| [Contributing](CONTRIBUTING.md) | Architectural rules, local verification gate, and pull request workflow. |
| [Changelog](CHANGELOG.md) | Release history and notable changes. |

---

## Architecture & Development

Every run enforces strict architectural boundaries in [core/test_architecture.py](core/test_architecture.py):

- **Strict Vertical Slices:** Feature slices live under `features/` (`a2a`, `browser_pilot`, `channels`, `copilot`, `creator_packs`, `finance`, `focus`, `health`, `impact_ledger`, `ingestion`, `local_ai`, `mcp_hub`, `memory`, `modules`, `programming`, `requirements`, `routines`, `search`, `seo`, `skills`, `slides`, `social`, `terminal`, `tutor_agent`, `ui`, `work_board`, `workflows`) with zero cross-slice imports (`features/ui/app.py` is the composition root).
- **Contract-First:** Shared Pydantic v2 models live in `core/` with `ConfigDict(strict=True)`.
- **Line Ceilings:** Backend Python files stay `<= 150` lines; frontend template/script modules in `features/ui/` and static `.js`/`.css` assets stay `<= 350` lines.

### Verification Gate

```bash
uv run ruff check . && uv run pyright && uv run pyright --pythonplatform Windows && uv run pytest
```

---

## License, Attribution & Disclaimers

- **Code License:** [MIT License](LICENSE).
- **Framework Attribution:** Workflow concepts, operating class roles, Autonomy Tiers, and `DECISIONS/` conventions are inspired by [REALM Framework v2.0](https://realmframework.org/) (**CC BY-SA 4.0**). See [NOTICE](NOTICE) for full attribution details.
- **Disclaimers:** Health & Vitality is a local personal wellness log only (not medical advice or a regulated medical device). Solo Finance Studio is a local personal bookkeeping helper only (not certified tax, legal, or accounting software). Privacy & GDPR/EU AI Act audit exports are technical engineering aids, not formal legal certification.
