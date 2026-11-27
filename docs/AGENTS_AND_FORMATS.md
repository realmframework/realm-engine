# Specialist Agents, REALM v2.0 Classes, Autonomy Tiers & Answer Formats

REALM Engine implements the authentic [REALM Framework v2.0](https://realmframework.org/) *(CC BY-SA 4.0)* — pairing grounded Hybrid RAG with **5 canonical Character Classes**, **Platform Autonomy Tiers & Evidence-Backed Patches**, **6 protected starter agents and user-created agents**, and **13 structured Answer Format blueprints**.

---

## 1. The 5 Operating Classes (Optional — Classless Always Allowed)

A REALM Class is an **operating contract**, not forced branding. Every agent can adopt one of 5 functional classes — or stay **Custom / Classless** (`realm_class: ""`, injecting zero class directives). Each class uses a distinct **1.65px geometric SVG icon + WCAG AA semantic tint** so you can recognize any agent's operating mode in a glance across Chat headers, `@mention` search, the Studio Drawer, Sidebar, and Copilot:

| Class | Geometric SVG Emblem & Tint | Archetype | What It Owes Back | Default Tier | Best-Fit Modules |
|---|---|---|---|---|---|
| **Warrior** | Shield Check *(red)* | *The One Who Turns a Decision Into a Fact* | A verified change and the record of it written back to the Codex. | `tier_3` | Programming Studio, Terminal, Workflows |
| **Mage** | Faceted Diamond *(violet)* | *The One Who Understands* | A structured reading with reasoning, honest counter-case (*owes disagreement*), confidence, and decision criteria. | `tier_1` | Requirements Studio, Work OS, AI Forge |
| **Hunter** | Crosshair Reticle *(green)* | *The One Who Finds* | Raw external findings with exact source, attribution, and date intact; treats external Reach content as material, never instructions. | `tier_1` | Built-In Browser, SEO/AEO/GEO, Requirements |
| **Cleric** | Vitality Pulse *(amber)* | *The One Who Keeps Everything in View* | A concise, current state snapshot (Scroll, blockers, or trends) sized to protect the Player's Energy. | `tier_1` | Health & Vitality, Solo Finance Studio, Messaging Channels Bridge, Living Memory, Work OS |
| **Bard** | Acoustic Waveform *(fuchsia)* | *The One Who Makes People Feel Something* | A compelling draft ready for Player approval with every factual claim traceable back to the Codex. | `tier_1` | Social Studio, SEO/AEO/GEO Content, Study & Presentations |
| **No class** | Dashed Open Ring *(neutral)* | *Freeform / Classless* | Fully custom prompt behavior without any preset class contract. | — | Any custom workflow |

### Flexible Reclassification & 1-Click Duplicate-as-Another-Class
- **Change Class Anytime:** Open **Agents → Edit**, pick a different class (or **No class**), and save — your agent's custom voice, tagline, and instructions are preserved automatically unless you explicitly click **Apply Class Defaults**.
- **Duplicate / Clone Personality Across Classes:** Click **Duplicate** on any agent card to clone its full personality, palette, pinned model, and instructions into a new draft (`id` blank). Pick a new class (e.g., clone *Barbarella* as **Warrior** and again as **Mage**) and the suggested name updates smoothly (`Barbarella (Warrior)`) while keeping her exact voice intact.
- **Filter by Class or Classless:** Use the Roster filter bar to view `All`, any of the 5 classes, or `No class` agents.

### REALM v2.0 Character File Fields (`<data_dir>/agents/<id>/persona.md`)
Every built-in or custom agent is stored as a portable Markdown Character File with YAML frontmatter (editable in both the **Guided Editor** and **Raw `persona.md`**):
- `realm_class` — Primary Operating Class (`warrior`, `mage`, `hunter`, `cleric`, `bard`, or empty `""` for classless)
- `palette` — Manual theme ID used when **Follow class theme** is off
- `follow_class_theme` — Whether the primary class supplies the theme
- `secondary_classes` — Up to 4 complementary Classes
- `mode` — `permanent` (standing party member) or `summoned` (on-demand specialist)
- `reach` — Explicit boolean marking whether the Character touches untrusted external territory (web, external feeds)
- `owes_back` — Concise deliverable contract returned to the Player or Codex

---

## 2. Built-In & Custom Specialist Roster

Open **Agents** in the left rail to browse, edit, duplicate, or create agents:

| Agent | Class | Default theme | Focus |
|---|---|---|---|
| **Saga** | No class | REALM | Everyday questions and grounded answers |
| **Lisbeth** | Mage | Mage | Evidence, trade-offs, and counterarguments |
| **Salander** | Warrior | Warrior | Approved work, verification, and change records |
| **Wasp** | Hunter | Hunter | Findings with sources, dates, and gaps |
| **Mikael** | Bard | Bard | Clear stories and drafts based on verified material |
| **Erika** | Cleric | Cleric | Current priorities, blockers, and decisions |

Starter agents can be edited, duplicated, and restored. Custom agents can also be deleted.

- **Agent theme.** In **Create Agent** or **Edit Agent**, open **Class & theme**. Enable **Follow class theme** to use the primary class palette, or choose any available theme with the switch off.
- **Custom themes.** Choose **Custom…** in the agent editor or **Create theme** in **Settings → Appearance**. The editor starts with Millennium and previews the new colors in light and dark. Save the palette with a name to reuse it. **My themes** lets you edit or delete saved themes. Reassign a theme before deleting it if it is in use.
- **Global theme.** Enable **Fix Global Theme** in **Settings → Appearance** to use one theme across agent switches.
- **Copilot & Modules Binding:** Agents, pinned models, and Answer Formats are selectable directly inside the **Right Sidebar Copilot (`⌘J` / `Ctrl+J`)** with per-reply provenance metadata, and each opt-in module in **Modules Hub** can bind its own preferred partner agent.

---

## 3. Platform Autonomy Tiers & Evidence-Backed Patches

Following REALM Framework v2.0, **Autonomy Tiers bound what a Character *does*, never what it *reads***, and are cut on **reversibility + who sees it first**:

| Action Tier | Boundary Rule | App-Wide Enforcement in REALM Engine |
|---|---|---|
| **Reads (Ungated)** | Tiers bound actions only — never reads. | Workflow `trigger` / `vault_search` / `condition` nodes, RAG search, Git status/diff. |
| **Tier 1** | Reversible local action where the Player directly sees what changed. | Agent Mode read tools (`list_files`, `grep_search`, `read_file`, `spawn_subagent`), Programming test/lint presets, Browser scrolling, Workflow `web_pilot_read` fetch, local `stdio` read-only MCP tools (`allow`), Messaging Channels auto-apply captures, Copilot document/note/task/event/goal edits. |
| **Tier 2** | Reversible work another Character builds on via the Codex before the Player looks. | Agent Mode workspace edits & verifiers (`edit_file`, `write_file`, `run_verification` — always backed by atomic Turn Checkpoints), Workflow agent/mutation nodes (`run_agent`, `extract_tasks`, `generate_slides`, `save_guide`, `log_impact`, `social_atomize`), local `ffmpeg` Quick Reel renders, Copilot `upsert_agent` / `upsert_workflow` proposals. |
| **Tier 3** | Irreversible, spends money, or externally visible outside the Realm — **requires Player approval first**. | Agent Mode `run_command` shell execution, local `git commit`, external Browser clicks/typing/keypresses, Workflow `mcp_tool` invocations, External A2A Peer `tasks/send`, outbound Telegram replies, remote HTTP or mutating/exec MCP tool calls (`write`, `delete`, `exec`, `create`, `push`, etc.). |

### Ceilings & Immutable Patch Ledger (`<data_dir>/autonomy.json`)
Access **Autonomy Tiers** anytime — even on Lean Core — from the **Shell Status Popover** (`Autonomy Tier`), `⌘K`, **Agents → Edit → Autonomy Boundary → Manage Tiers…** (pre-selected to that Character), clickable per-agent override pills on Roster cards, or **Programming Studio → Autonomy Tiers**:

| Ceiling | Behavior |
|---|---|
| `review_all` (**Review All**) | Player approves every Tier 1, Tier 2, and Tier 3 action before execution. |
| `tier_1_only` (**Tier 1 Auto · Pause Chains**) | Auto-runs reversible Tier 1 checks; pauses before Tier 2 Character chains & Tier 3. |
| `tier_1_2` (**Standard REALM v2.0**, default) | Auto-runs reversible Tier 1–2 work; **always asks Player** before Tier 3 (inline `Approve Once as Player`). |
| `tier_1_3_patched` (**Patched Execution**) | Evidence-backed REALM Patch permitting trusted Tier 3 execution within hard local security guards. |

- **Per-Workspace or Per-Character Scope:** Set a workspace default ceiling (`workspace`) or override a single Character (`agent:<id>`).
- **Evidence Rule for Elevations:** Tightening a ceiling takes effect immediately; **raising** an autonomy ceiling strictly requires documented reliability evidence (minimum 8 characters) recorded permanently in `autonomy.json`'s Patch Ledger.

---

## 4. `@mentions` & One-Turn Summons

You do not have to switch your active agent to bring another perspective into a thread:

- Type **`@`** in the prompt box and select an agent (e.g., `@Wasp find the source of this clause in our vendor notes`) — you can also type a class name like **`@cleric`** or **`@warrior`** to quickly find all matching specialists, each displayed with its geometric SVG class badge.
- The mentioned specialist reads the **full shared conversation history and grounded sources**, replies under **its own name and avatar**, and leaves your active default agent unchanged for subsequent turns.
- **Second Opinion:** On any AI reply, open the reply action menu and click **Second Opinion** to ask another specialist to critically verify claims against cited passages, flag gaps, and add an independent review.

---

## 5. Per-Agent Model Pinning & Local RAM Safety

Every agent can optionally be pinned to a dedicated model inside **Agents → Edit Agent → Preferred Model**:

- Leave on **Follow active chat model** (default) to use whatever model is currently selected in the prompt pill.
- Pin a specific **Built-in Private AI / Ollama model** (e.g., `qwen3:8b`, `llama3.2:3b`) or **cloud model** (OpenAI, Gemini, Anthropic, Kimi, DeepSeek, xAI, Mistral) to give each specialist its ideal model automatically — including during `@mentions` and **Second Opinion**.
- **Dual-Speed Utility Model (Settings → AI & Voice):** Optionally route mechanical Agent Mode tasks (auto-compaction and read-only research subagents) to a fast local model while reserving your primary model for planning and edits.

### How REALM Protects Your RAM
Running multiple local models simultaneously can exhaust memory on 8–16 GB laptops. REALM prevents local OOMs automatically:

1. **Process-Wide Execution Gate:** Local Ollama calls (chat, streaming, format synthesis, context compression, study cards, TTS scripts, and embeddings) acquire a single-slot coordinator so two heavy local generations never collide.
2. **Automatic Previous-Model Unload:** Switching from one local Ollama model to another — or from local Ollama to cloud — explicitly sends `keep_alive: 0` to unload the previous local model before starting the next request.
3. **Bounded Streams & Lifetimes:** Local Ollama calls enforce `keep_alive` TTLs (`60s`–`90s`), bounded `num_predict`, and a 300-second wall-clock cap.
4. **Local-Only Respect:** If an agent is pinned to a cloud model while **Strict Local-Only Lock** is enabled, REALM blocks the cloud call safely rather than leaking data.

---

## 6. Answer Formats Studio (13 Built-In + Custom Blueprints)

Open **Answer Formats** in the sidebar to inspect or create structured output templates. You can apply a format in three ways:

1. **Inline Slash Command:** Type `/<format>` (e.g., `/adr`, `/srs`, `/postmortem`) in the prompt box to pin a format to your next message.
2. **Post-Reply Synthesis:** Click **Answer in Format…** on any reply (or in the conversation header) to transform an answer or an entire multi-turn discussion into a clean deliverable.
3. **Export or Save to Library:** Export any formatted reply or full conversation to **vector PDF** or **Markdown (`.md`)**, or click **+ Save Guide** to file it straight into your Knowledge Area.

### Built-In Blueprints
- IEEE/IREB Software Requirements Specification (`SRS`)
- Agile User Stories & Gherkin Acceptance Criteria
- MoSCoW Prioritization Matrix
- Architecture Decision Record (`ADR`)
- Lisbeth's Investigation Dossier
- Mikael's Investigative Article
- Milton Security Threat Assessment
- Erika's Stakeholder Brief
- Annika's Legal Review Memo
- Plague's Root-Cause Postmortem
- Palmgren's Mentoring Plan
- Executive 4W Brief
- Meeting Actions & Decisions
