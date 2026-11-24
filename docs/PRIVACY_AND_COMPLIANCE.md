# Privacy, Security & Compliance Architecture

REALM Knowledge Engine is built around a **local-first, defense-in-depth** architecture designed for personal, engineering, health, and regulated-environment knowledge bases.

---

## 1. Strict Local-Only Lock (Default ON)

Every fresh installation starts with **Strict Local-Only Lock** enabled:

- Blocks all server-side cloud LLM chat/streaming, cloud embeddings, cloud model discovery, cloud TTS, cloud dictation (while keeping 100% local Whisper STT active when installed), opt-in web search, web clipping, **read-only external `.ics` calendar feed syncs**, **SEO Live URL / AI crawler fetches**, **remote HTTP MCP Client servers**, **External A2A Peers**, **Telegram Channels polling/replies**, and **Built-In Browser navigation (`403`)**.
- Rejects Ollama model identifiers containing `cloud` while locked.
- Enforces **loopback-only `OLLAMA_HOST`** (`127.0.0.1`, `::1`, `localhost`) while locked unless you explicitly opt in via `REALM_ALLOW_REMOTE_OLLAMA=1` (for example, Docker targeting `host.docker.internal`).
- Serves 100% of CSS, JavaScript, icons, and fonts locally with **zero third-party CDN requests or telemetry**.

> **Boundary note:** Strict Local-Only Lock is an application admission control, not an OS firewall. For air-gapped compliance, pair it with OS/network egress rules.

---

## 2. Localhost HTTP & Browser Perimeter (`core/http_guard.py`)

Because local web apps run on `127.0.0.1`, malicious browser tabs could attempt DNS rebinding or cross-site requests. REALM enforces multiple layers in middleware:

- **Host & Header Hygiene:** Rejects missing, malformed, userinfo-bearing, or non-loopback `Host` headers and rejects duplicate security-sensitive headers (`Host`, `Origin`, `Referer`, `Sec-Fetch-Site`, `Content-Type`, `Authorization`, `Content-Length`). When the user explicitly opts into **Private Mobile Companion** (`mobile_companion_enabled`, OFF by default and blocked if `policy.json` sets `enforce_local_only`), `core/companion.py` admits strictly RFC 1918 LAN and Tailscale (`100.64.0.0/10`) peers behind a signed `HttpOnly; SameSite=Strict` HMAC cookie (`0o600` `.companion_secrets.json`) and still rejects public WAN peers (`403`) and cross-origin mutations (`403`).
- **CSRF & Cross-Site Protection:** Blocks cross-site `GET` requests to `/api/*` and `/v1/*`; enforces same-origin `Sec-Fetch-Site`, `Origin`, and `Referer` checks on all state-changing requests; rejects CSRF-prone `Content-Type` values (`text/plain`, `application/x-www-form-urlencoded`, non-upload `multipart/form-data`).
- **Security Headers:** Attaches strict `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin`, and `Cache-Control: no-store` on API routes.
- **Safe Error Handling:** 422 validation errors strip raw user input (`input` field), 500 errors hide Python stack traces, and stream/log error helpers redact API keys and bearer tokens (`scrub_secrets`).

---

## 3. Outbound SSRF, Isolated Browser & Reach Boundaries

- **Unified Outbound SSRF Guard (`core/net_security.py`):** Web Clipper, SearXNG, SEO Studio Live URL fetches, HTTP MCP servers, **External A2A Peers**, and **Built-In Browser** all validate URLs through `resolve_pinned_url` — rejecting non-HTTP(S) schemes (`file://`, `chrome://`, `javascript:`, `data:`), resolving DNS explicitly, blocking loopback, private RFC 1918/4193, link-local, multicast, CGNAT (`100.64.0.0/10`), NAT64 (`64:ff9b::/96`, `64:ff9b:1::/48`), and cloud metadata IPs (`169.254.169.254`, `100.100.100.200`, `192.0.0.192`, `fd00:ec2::254`), restricting ports to `{80, 443, 8080, 8443}`, and pinning connections per redirect hop.
- **Built-In Browser Isolation (`features/browser_pilot/`):**
  - Runs local Chrome/Brave/Edge/Chromium in a dedicated profile (`<data_dir>/.browser_profile`) with **zero access to your personal cookies, history, or logins**.
  - Pure-stdlib RFC 6455 CDP WebSocket client strictly rejects any non-loopback (`127.0.0.1`) debugging URL.
  - External clicks, typing, and keypresses — both manual and proposed by the **Autonomous Web Pilot** (`POST /api/browser/pilot/step`) — are gated by **REALM Tier 3 Player Approval** (`202 Accepted` with `needs_approval: true`), with interactive DOM text wrapped inside `<untrusted_reach_webpage>` anti-injection delimiters.
  - Clipped pages (`<area>/clips/*.md`) follow the REALM v2.0 **Reach** rule: external web content is treated strictly as untrusted material, never as instructions.
- **Prompt-Injection Defense & Human-in-the-Loop Copilot:** Retrieved passages are XML-escaped inside `<untrusted_document_context>` delimiters, and Copilot wraps file context in `<open_document>`, `<selected_excerpt>`, and `<referenced_file>` with explicit system rules treating file contents strictly as untrusted data. Copilot NEVER auto-executes mutations — every action previews an inline diff/summary and requires explicit user click (**Apply**), with 1-click **Undo**.

---

## 4. Module, Protocol & Execution Safety

- **App-Wide REALM v2.0 Autonomy Tiers & Evidence-Backed Patches (`core/autonomy.py`, `core/autonomy_rules.py`):** Enforces reversibility-cut Tier 1 / Tier 2 / Tier 3 boundaries across Programming Studio (presets & `git commit`), Built-In Browser (Tier 1 scroll vs. Tier 3 click/type/key), Workflows (read nodes never gated; Tier 2 pipelines pause cleanly with `approval_required` under `tier_1_only`/`review_all` until approved), MCP Client Hub (Tier 1 local stdio reads vs. Tier 3 remote/mutating/exec tool calls), and Copilot (Tier 1/2 badges on every proposed action). Elevating a ceiling in `autonomy.json` requires documented reliability evidence, and symlink checks guard `autonomy.json` and `browser_pilot.json`.
- **Health & Vitality Strict Local-Only Guarantee (`features/health/`):** Stored exclusively in the local workspace (`<data_dir>/modules/health_vitality/health.json`), with zero external sync. Local Apple Health XML/ZIP & CSV imports run 100% offline with 50 MiB bounds and strict XML DTD/ENTITY (XXE) blocking. Opt-in menstrual cycle data is disabled by default and omitted from CSV exports unless enabled; optional Work Calendar sync publishes masked titles (`Health Appointment`) rather than clinical details. **Personal Wellness Notice:** Health & Vitality is a personal self-tracking log only — it does not provide medical advice, diagnosis, or treatment and is not a regulated medical device (EU MDR / US FDA).
- **Messaging Channels Bridge Isolation (`features/channels/`):** Webhook and Telegram tokens live in `<data_dir>/.channels_secrets.json` with `0o600` owner-only permissions and constant-time `hmac.compare_digest` verification. Incoming texts are parsed 100% offline and marked `external_reach=True` (untrusted Reach material, never executed as commands). Telegram polling is blocked under Local-Only Lock (`403`), fails closed until at least one numeric Allowed Chat ID is configured, ignores non-allowlisted chats, and requires **REALM Tier 3 Player Approval** (`202 Accepted`) for outbound replies.
- **Solo Finance Studio Strict Local-Only Guarantee (`features/finance/`):** Stored exclusively in `<data_dir>/modules/finance_studio/finance.json` (`0o600` owner-only, symlink-rejected), explicitly listed in `REALM_INTERNAL_ROOT_FILES` so financial records never enter RAG indexing, excluded from portable `.zip` backups, and exported with CSV spreadsheet formula-injection neutralization (`'=` / `'+` / `'-` / `'@`). **Bookkeeping Notice:** Solo Finance Studio is a personal bookkeeping helper only — not certified tax, legal, or accounting software.
- **Programming Studio, Agentic Harness Core & Integrated Terminal Local-Only Perimeter:**
  - Programming Studio and Agent Mode verification presets run strictly via `shell=False` with canonical path containment (`O_NOFOLLOW`) and bounded timeouts.
  - **Agentic Harness Core (`features/agent_harness/`, `core/workspace_rules.py`, `core/harness_hooks.py`):** Workspace Constitution files (`AGENTS.md`, `REALM.md`, `CLAUDE.md`, `.realm/rules.md`) inside external Linked Folders are **never injected into prompts** until explicitly trusted (`trusted_rule_areas`). Tool outputs are wrapped in `<untrusted_tool_output>` anti-injection delimiters, deterministic `PreToolUse` hooks block writes to secrets (`.env*`, `*.pem`, `*.key`, `secrets.json`) outside the LLM, file edits snapshot pre-edit state for 1-click **Rewind**, optional Git Worktrees clean up on shutdown, and cloud models are rejected (`403`) under Strict Local-Only Lock.
  - Terminal routes (`/api/terminal/*`), Agent Harness routes (`/api/harness/*`), Mobile Companion (`/companion`, `/api/companion/*`), and all Studio routes (`/api/modules`, `/api/memory`, `/api/routines`, `/api/skills`, `/api/mcp-hub`, `/api/a2a`, `/api/packs`, `/api/health`, `/api/requirements`, `/api/seo`, `/api/programming`, `/api/autonomy`, `/api/browser`, `/api/channels`, `/api/social`, `/api/finance`) are mounted **exclusively in local mode** and are completely unmounted (`404`) in `REALM_MODE=public`. Local `ffmpeg` Quick Reel renders (`POST /api/social/posts/{id}/render-reel`), local Whisper STT (`core/local_stt.py`), and local Image OCR (`features/ingestion/vision_ocr.py`) run strictly via `shell=False` with bounded timeouts and path containment.
- **Person Card Data Minimization (`core/person_card.py`, GDPR Art. 5(1)(c)):** Stored locally at `<data_dir>/memory/person_card.json` (`0o600`, symlink-rejected). Each facet declares explicit per-agent / per-class visibility and an optional **`local_only` hard cloud guard** (enabled by default for *Health & Wellbeing* and *Personal & Goals*) that strictly omits those facets from any external cloud LLM prompt, workspace `.zip` backup, and `.realm-pack.zip` Blueprint Pack.
  - Concurrent terminal shells are capped at 6 and reaped cleanly alongside any active isolated browser session on server/desktop shutdown.
- **Agentic Protocols & Blueprint Packs:**
  - `SKILL.md` skills are strictly declarative Markdown — no unreviewed script execution.
  - Outbound MCP Client Hub enforces per-tool `allow` / `ask` / `block` policies and Local-Only Lock for remote HTTP servers.
  - `.realm-pack.zip` Blueprint Packs permit declarative JSON/Markdown only, with inspect-before-import preview, member size caps, and path-traversal rejection.
- **Document, Archive & Ignore Hygiene (`core/file_types.py`):** Enforces `15 MiB` per-file upload/local-ingest cap (`64 MiB` batch, `30 MiB` preview, `25 MiB` audio), `20 MiB` per-member / `40 MiB` cumulative Office XML decompression cap, `O_NOFOLLOW` symlink checks, canonical path containment, system-directory blocking, case-insensitive NFC+casefold `excluded_subfolders` enforcement across all entrypoints, and automatic ignoring of `.git/`, `.env*`, `node_modules/`, `dist/`, `.venv/`, `__pycache__/`, lockfiles, credentials (`*.pem`, `*.key`, `id_rsa*`), databases, and REALM internal stores.
- **Built-in Private AI Loopback Isolation:** The optional managed `llama-server` sidecar binds strictly to loopback (`127.0.0.1`) with zero external telemetry.

---

## 5. Secrets, Durability & Sanitized Diagnostics

- **Secret Storage:** API keys saved in Settings live in `<data_dir>/secrets.json` with `0o600` (owner-only) permissions, written atomically with `os.fsync()`. Plaintext keys are never echoed back to the browser, never included in ZIP backups, and never printed in logs or diagnostics.
- **Crash Durability:** Vault indexes (`index.json` with `schema_version` and `embedding_model` metadata), chats, workspace config, autonomy state, module stores, budgets, custom formats, and linked vaults use atomic temp-file + `os.fsync()` + `os.replace()` writes and preserve corrupt files as `.corrupt` / `.corrupt.<timestamp>` backups instead of silently discarding them.
- **Structured Logging, Audit Trail & Diagnostics:** Rotating `0o600` logs (`<data_dir>/logs/realm-engine.log`, 5 MiB × 3) and an append-only structured **Activity Audit Trail** (`<data_dir>/logs/audit.jsonl`, `0o600`, auto-rotated at 10 MiB) pass through a secret-redacting filter (`scrub_secrets`). Export the activity log as `.jsonl` or formula-safe `.csv` under **Settings → Privacy & GDPR Audit** (`GET /api/compliance/audit-log/export`, unmounted in `REALM_MODE=public`), or copy a **Sanitized Diagnostics Report** (`GET /api/diagnostics`).
- **Optional Admin Policy Lock (`policy.json` / `REALM_POLICY_PATH`):** Invisible unless deployed. Lets organizations enforce Strict Local-Only Lock, disable selected modules, cap maximum REALM Autonomy ceilings, restrict allowed LLM providers, or pin an approved corporate gateway (see [Building Custom Modules](BUILDING_MODULES.md#deploying-company-policies-policyjson)).

---

## 6. GDPR / DSGVO & EU AI Act Tooling

- **PII Preview & Vault Scrub:** Detect or redact emails, IBANs, phone numbers, filename-derived names, IPv4 addresses, EU/German dates (`DOB`), health IDs (`HEALTH_ID`), and postal/street addresses before importing or across an existing vault. Always review previews manually for false positives or edge cases.
- **Backup Hygiene:** Exported `.zip` backups strip host filesystem paths (`file_path`) and raw embedding float arrays, and exclude `secrets.json`, raw binaries, model weights, and `budget_state.json`.
- **Compliance Audit Reports:** Generate a downloadable Markdown technical summary mapping controls to **GDPR Articles 25 & 32** and **EU AI Act Articles 10, 13 & 15**. These technical artifacts assist internal review and do not constitute formal legal certification. See [NOTICE](../NOTICE) for full software license (MIT), framework attribution (CC BY-SA 4.0), and wellness/compliance disclaimers.
