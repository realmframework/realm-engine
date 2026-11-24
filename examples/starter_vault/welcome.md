---
title: Welcome to REALM Knowledge Engine
description: Starter handbook covering Knowledge Areas, 45+ doc/code/OCR/audio formats, Lean Core & 13 opt-in studios, Agents, Person Card, Scheduled Routines, Offline Whisper, Mobile Companion, and Privacy.
tags: [getting-started, rag, local-first, shortcuts, studios]
---

# Welcome to REALM Knowledge Engine

## How Knowledge Areas & 45+ Formats Work
Each Knowledge Area lives cleanly inside `./data/<area_name>/` (or your desktop application data folder / `REALM_DATA_DIR`). Click **+ Add Documents** (or drag and drop files and nested folders) to import **45+ formats**: Markdown, PDF (including automatic **Scanned PDF OCR Rescue**), Word, Excel, PowerPoint, CSV/TSV, HTML, 35+ source-code & config types (`.py`, `.ts`, `.js`, `.json`, `.yaml`, `.rs`, `.go`, `.swift`, etc.), **receipt & whiteboard photos** (`.png`, `.jpg`, `.webp` via local Apple Vision / Tesseract OCR), and **audio voice memos** (`.m4a`, `.mp3`, `.wav`, `.ogg`, `.webm` via local Whisper).

Prefer not to copy files? Choose **Link Local Folder…** to index an existing folder in place with live background sync. Open any Markdown or code file directly in a center editor tab, click the **Right Sidebar** button in the top-right corner to open **Copilot** (with **Chat** mode for `#file` chips and 1-click Apply/Undo, or **Agent** mode for bounded multi-step tool runs, Auto-Verify, Lifecycle Hooks, Turn Rewind, and Git Worktrees), or explore topic clusters visually in **Graph View**.

## Lean Core & 13 Opt-In Studios
REALM starts calm on a **Lean Core** (Chat, Files & Code Editor, Library, Graph, Copilot, Living Memory, Built-in Private AI & Privacy Shield). Open **Modules Hub** (or finish Step 4 of the **Setup Wizard**) to apply a 1-click **Role Starter Pack** — *Everyday & Study*, *Solo Creator*, or *Builder & Dev* — or toggle any of **13 self-contained studios** individually:

- **Work OS & Project Management** (Kanban, Local Calendar + read-only external `.ics`/`webcal://` feeds, Focus Seasons, Time & Impact ROI)
- **Workflows & Automation** (visual node-graph pipelines with calendar triggers & cross-studio nodes)
- **Developer & Integrated Terminal** (`` Ctrl+` ``) and **Programming Studio** (Git diff/commit, test presets, `DECISIONS/` ADRs)
- **Study & Presentations** (Study Cards, Socratic Quiz, Anki `.tsv`, Slide Decks, offline Solo/Duo Audio Briefings)
- **AI Engineering & Creator Forge** (`SKILL.md` Skills, outbound MCP Client Hub + Creator Presets, A2A Agent Cards, `.realm-pack.zip` Blueprints)
- **Health & Vitality** and **Solo Finance, Receipts & Invoices** (both strict local-only `0o600`, excluded from cloud & RAG)
- **Social, Media & Reels Studio** (Atomizer, Hunter Hook Linter, workspace-branded 4:5 PDF Carousels, PNG cards, `.srt`, optional local `ffmpeg` Quick Reels)
- **Built-In Browser & Autonomous Web Pilot**, **SEO / AEO / GEO Studio**, **Requirements Studio**, and **Messaging Channels Bridge** (Apple Shortcuts Webhook + allowlisted Telegram Bot)

Turning any studio off hides its UI cleanly without ever deleting your files on disk.

## Agents, Person Card & Scheduled Routines
- **Specialist Agents & REALM v2.0 Classes (`@mention`):** Type `@` (e.g., `@Lisbeth`, `@Erika`, `@cleric`, `@warrior`) to bring another specialist into the current thread without changing your default agent. Pin a dedicated local or cloud model per agent inside **Agents**.
- **Person Card & Living Memory:** Open **Living Memory & Briefings** to define your structured **Person Card** (`0o600`) with per-agent visibility and a hard Local-Only cloud guard for *Health* and *Personal* facets.
- **Calendar Scheduled Routines:** Schedule any agent or workflow on real wall-clock times (for example, *Every Monday at 07:00*) with local-first routing and calm **Approve & Run** cards in **Briefings**.
- **Workspace Constitution (`AGENTS.md`), Lifecycle Hooks & Controls:** Drop an `AGENTS.md` or `REALM.md` file into any area to guide agents automatically (check status in the Right Sidebar **Inspector** tab), configure deterministic **Lifecycle Hooks** from Copilot Agent Mode or Programming Studio, and optionally assign a fast **Dual-Speed Utility Model** in **Settings → AI & Voice**.
- **Mouse-First Controls & Optional Shortcuts:** Every action is clickable from the sidebar, toolbar, and `?` **Quick Guide** footer icon. Prefer zero global shortcut collisions? Switch **Enable Global Keyboard Shortcuts** OFF in **Settings → Workspace** (Copy, Paste, and Esc always stay active). You can also type **`/`** in chat for `/explain`, `/summarize`, `/quiz`, `/compare`, `/factcheck`, `/translate`, and Answer Formats (`/<format>`).

## Hybrid Retrieval, Offline Voice & Privacy
By default, **Strict Local-Only Lock** keeps every document, search query, and AI prompt on your device. Run 100% offline with **Built-in Private AI** (zero setup) or local [Ollama](https://ollama.com/download) (`nomic-embed-text:v1.5` enables **Hybrid BM25 + Vector RRF** search). When local `whisper-cpp`, `mlx_whisper`, or `whisper` CLI is installed, the prompt microphone and audio uploads work 100% offline even while locked.

REALM **Autonomy Tiers (1–3)** pause for your explicit approval before irreversible or external actions (commits, browser clicks, outbound messages). Open **Settings → Privacy & GDPR Audit** to scan/redact PII, inspect sanitized diagnostics, export your structured Activity Audit Log (`.jsonl` / `.csv`), or back up workspaces as portable `.zip` archives.

## CLI, MCP, Mobile Companion & Public API
- **Desktop Menu Bar & Private Mobile Companion (`/companion`):** Under **Settings → Workspace**, keep REALM running quietly in your Menu Bar / System Tray, or opt into the **Private LAN / Tailscale Mobile Companion PWA** (OFF by default; pairs via local QR code & `HttpOnly` cookie on private networks only).
- **Local Developer Bridges:** Enable the loopback-only OpenAI-compatible `/v1` API in **Settings → AI & Voice** for VS Code, Cursor, Raycast, or Apple Shortcuts, or run `realm-engine ask "..."` and `realm-engine mcp` from your terminal.
- **Read-Only Public API:** Publish selected vaults as a stateless read-only JSON API for static docs sites with:
  `REALM_MODE=public REALM_PUBLIC_AREAS=my_docs uv run python main.py --public`
