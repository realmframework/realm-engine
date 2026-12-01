# Integrations, Agentic Protocols, CLI, MCP, A2A & Public API

REALM Engine works as a standalone Company-of-One desktop/web workspace, an **Agentic Protocol Hub** (`SKILL.md`, outbound MCP Client, A2A Agent Cards, declarative `.realm-pack.zip` Blueprint Packs, isolated CDP Browser), and a local knowledge backend for editors, terminals, AI clients, and static documentation sites.

---

## 1. AI Engineering & Creator Forge (`ai_engineering` Module)

Enable **AI Engineering & Forge** in **Modules Hub** to unlock REALM's interoperable protocol stack:

### A. Declarative Skills (`SKILL.md`, `/api/skills`)
- **File-First Storage:** Skills live under `<data_dir>/skills/<slug>/SKILL.md` with YAML frontmatter (`name`, `description`, `triggers`, `realm_classes`, `required_modules`, `allowed_tools`, `enabled`).
- **Progressive Disclosure:** Only enabled skill names and short descriptions enter the system prompt; full instructions load on demand when a trigger matches — keeping context small for local models.
- **Visual Skill Creator & Converter:** Author skills manually, test trigger matching live (`POST /api/skills/test-match`), or convert an existing Chat thread or Workflow into a reusable `SKILL.md` via **Convert into Skill** (`POST /api/skills/synthesize`).
- **Security:** Strictly declarative Markdown instructions — zero unreviewed auto-executed scripts.

### B. Outbound MCP Client Hub (`/api/mcp-hub`)
Connect REALM agents and workflows outward to external **Model Context Protocol (MCP)** tool servers:
- **Transports:** Local `stdio` subprocess servers and Streamable HTTP JSON-RPC 2.0 endpoints.
- **Import, Creator Presets & Schema Inspector:** Paste standard `mcpServers` JSON (`POST /api/mcp-hub/import-json`), add 1-click **Creator & Local App MCP Presets** (`GET /api/mcp-hub/presets`, `POST /api/mcp-hub/presets/{id}`) for **OpenCut**, **Concat**, **Remotion**, **ComfyUI Local**, and **Local OS Notes** (all pre-configured fail-closed with `ask` / Tier 3 policy), run **Test Connection** (`POST /api/mcp-hub/servers/{id}/test`), and inspect every tool's input JSON schema visually.
- **Per-Tool Permission Matrix & REALM Autonomy Tiers:** Assign `allow`, `ask`, or `block` per tool (`PATCH /api/mcp-hub/servers/{id}/policy`). Explicit `block` always denies (`403`); local `stdio` read-only `allow` calls run at **Tier 1** (pausing under `review_all`), while remote HTTP calls, `ask` tools, and mutating/exec tool names (`write`, `delete`, `exec`, `create`, `push`, etc.) enforce **Tier 3 Player Approval**.
- **Local-Only Respect & Destination-Bound Secrets:** Remote HTTP MCP servers are blocked whenever **Strict Local-Only Lock** is enabled; secrets stay in `core/secrets.py` or `0o600` Destination-Bound Secrets (`{{secret:<slug>}}`, managed via **Programming Studio → API Lab → Bound Secrets** or `/api/secrets/bound`), never in Markdown. Bound placeholders resolve only for HTTP MCP servers whose canonical `(scheme, host, port)` matches the bound origin, are rejected on `stdio` subprocesses, and are scrubbed from tool results and errors.

### C. A2A Protocol — Agent Cards, Party Delegation & External Peers (`/api/a2a`)
- **Standard Agent Cards:** Serves `GET /.well-known/agent.json` and `GET /api/a2a/cards` synthesized directly from each Character's `persona.md`, REALM v2.0 Class, and bound Skills.
- **Visual Party Delegation:** Configure *"Who may delegate to whom"* (`PATCH /api/a2a/rules`), invoke structured internal party handoffs (`POST /api/a2a/delegate`, e.g., Mage delegating evidence collection to Hunter), and inspect full handoff traces.
- **Opt-In External A2A Peers (`/api/a2a/peers`):** Discover remote peer Agent Cards (`POST /api/a2a/peers`) and dispatch JSON-RPC `tasks/send` calls (`POST /api/a2a/peers/{id}/send`) when Local-Only Lock is off — strictly SSRF-pinned (`core/net_security.py`), gated behind **REALM Tier 3 Player Approval** (`202 Accepted`), secret-scrubbed, and tagged as untrusted **Reach** material.

### D. Declarative Blueprint Packs (`.realm-pack.zip`, `/api/packs`)
- **Export & Share:** Package a curated bundle of module presets, custom Character personas, `SKILL.md` files, and workflow templates into a portable `.realm-pack.zip` (`POST /api/packs/export`).
- **Inspect Before Import:** Preview every included item (`POST /api/packs/inspect`) before importing (`POST /api/packs/import`). Strictly declarative (JSON + Markdown only) with zip-bomb and path-traversal guards.

---

## 2. Isolated Built-In Browser & Messaging Channels Bridge

### A. Isolated Built-In Browser

Enable **Built-In Browser & Web Pilot** (`browser_pilot`) in Modules Hub, then open the globe in the top bar. REALM uses its own Electron runtime. The signed desktop bundle includes that runtime. When running from source, use the browser runtime setup in the [packaging guide](../packaging/RELEASING.md).

- **Isolated Profile & Autonomous Web Pilot:** Launches REALM's isolated Electron companion and controls it over private process pipes. Each browsing session is assigned a fixed relay before its first page, with separate ephemeral contexts for private tabs and development previews. The goal-driven **Autonomous Web Pilot** (`POST /api/browser/pilot/plan`, `POST /api/browser/pilot/step`) inspects a compact interactive DOM map wrapped in `<untrusted_reach_webpage>`, runs bounded Tier 1 navigation/scrolling (`max_steps <= 8`), and pauses with `202 Accepted` for Tier 3 Step-In approval before any click, typing, or keypress.
- **SEO SPA DOM Handoff:** Extracts live JavaScript-rendered DOM (`GET /api/browser/dom`) and hands it directly into **SEO, AEO & GEO Studio** (`Audit in SEO Studio`) for accurate scoring of Next.js, React, and SPA pages.
- **Clip to Codex:** Archives cleaned Markdown directly into `<area>/clips/<slug>.md` via `POST /api/browser/clip`.
- **Clean Shutdown:** Automatically terminates the isolated browser process on Stop (`POST /api/browser/close`) or app shutdown.

#### Browser requests from Chat and Copilot

REALM runs browser actions through the built-in browser and sends the results to the model selected for that turn. The same browser module, Local-Only Lock, approved provider, and tool permission checks apply across providers.

| Provider | Tool protocol |
| --- | --- |
| OpenAI | Responses for the supported GPT-6 family and GPT-5.6 models, plus Responses-only Pro models. Chat Completions for older tool-capable models. |
| xAI | Responses for Grok 4.3, 4.5, 4.6, and 4.7. Chat Completions for supported older models. |
| Gemini | Compatible Chat Completions with Gemini's tool-call thought signatures returned unchanged. |
| Kimi and DeepSeek | Chat Completions with the model's reasoning and tool calls carried forward within the browser turn. |
| Anthropic | Messages with all results from the tool batch grouped together. |
| Mistral | Chat Completions with matching tool IDs and support for structured reasoning chunks. |
| Built-in Private AI, Ollama, and Custom / Gateway | Native tool calls when accepted. If the endpoint explicitly rejects native tools, REALM requests a text-form tool call from the same model. Text fallback depends on the model’s ability to produce valid tool instructions. |

Responses requests use `store: false`. REALM keeps the continuation items in memory during the browser turn and returns them only to the selected provider.

### B. Messaging Channels Bridge (`/api/channels`, Partner: Cleric)

Enable **Messaging Channels Bridge** (`channels_bridge`) to capture mobile notes, Health signals, and Work OS tasks without exposing public webhooks or risking prompt injection:

- **Authenticated Local Webhook (`POST /api/channels/webhook`):** Connect **Apple Shortcuts**, local scripts, or self-hosted Signal bridges over loopback/LAN using `Authorization: Bearer <token>` (generated and stored owner-only `0o600` in `<data_dir>/.channels_secrets.json`, or overridden via `REALM_CHANNELS_WEBHOOK_TOKEN`; verified in constant time via `hmac.compare_digest`).
- **100% Offline Parser & Review Queue:** Routes natural-language messages into `modules/health_vitality/health.json` (weight, water, sleep, posture, steps, workouts, symptoms), `work_board.json` (`task:`/`todo:`/`aufgabe:`/`tarea:` with optional `due YYYY-MM-DD` and `#priority`), or `<area>/<subfolder>/mobile-inbox.md`. Queues captures as `pending` by default (or auto-applies Tier 1 captures when enabled and permitted by REALM Autonomy).
- **Opt-In Telegram Bot Connector (`POST /api/channels/telegram/poll`, `POST /api/channels/telegram/reply`):** Uses SSRF-pinned HTTPS to `https://api.telegram.org` (never listens publicly). Blocked (`403`) whenever **Local-Only Lock** is ON, refuses to poll until at least one numeric **Allowed Chat ID** is configured, silently drops unknown chats, and gates outbound replies behind **REALM Tier 3 Player Approval** (`202 Accepted`).
- **Public Mode Isolation:** Completely unmounted (`404`) under `REALM_MODE=public`.

### C. Private LAN / Tailscale Mobile Companion PWA (`/companion`)

Access Briefings, Quick Mobile Capture, Local Vault Search, and Social Studio Drafts from your phone over private home Wi-Fi or Tailscale with zero cloud relay:

- **100% Opt-In & Loopback-Isolated Admin (OFF by Default):** The desktop admin server ALWAYS binds strictly to `127.0.0.1`. Enabling **Mobile Companion** only exposes a remote Companion listener or QR code when HTTPS is configured — either via Tailscale Serve / trusted HTTPS reverse proxy (`REALM_COMPANION_PUBLIC_URL=https://...`, optional `REALM_COMPANION_TRUSTED_PROXIES`) or a dedicated TLS listener (`REALM_COMPANION_TLS_CERT` + `REALM_COMPANION_TLS_KEY`, optional `REALM_COMPANION_PORT`). Disabled automatically if IT `policy.json` sets `enforce_local_only: true`.
- **Strict Route Allowlist, HTTPS Transport & Server-Enforced Session Expiry (`core/companion.py`, `core/companion_tokens.py`):** Cleartext HTTP outside loopback is rejected (`403`), non-loopback peers cannot spoof loopback `Host` headers (`403`), and paired sessions are restricted to a default-deny 4-endpoint allowlist (`GET /api/memory`, `POST /api/channels/capture`, read-only local `GET /api/search`, `GET /api/social`) — terminal, vault, keys, API Lab, workspace, and backup routes always return `403`. Pairing (`POST /api/companion/pair`) issues a signed expiring `v2` `Secure; HttpOnly; SameSite=Strict` HMAC cookie (default 7d, capped at 14d, server-verified `iat`/`exp` and logout revocation) backed by `0o600` `.companion_secrets.json`; clicking **Rotate & Revoke Devices** (`POST /api/companion/rotate`) invalidates all paired phones immediately.
- **Public Mode Isolation:** `/companion`, `/companion/manifest.webmanifest`, and `/api/companion/*` are completely unmounted (`404`) in `REALM_MODE=public`.

### D. Read-Only External `.ics` / `webcal://` Calendar Feeds (`/api/work/feeds`)

Subscribe to read-only Apple iCloud, Google Calendar, or Outlook `.ics` URLs inside **Work OS → Calendar** without sharing OAuth tokens:

- **SSRF & Local-Only Guards:** Validated via `core/net_security.py` (supports `webcal://` normalized to `https://`), strictly blocked (`403`) whenever **Strict Local-Only Lock** is enabled, cached locally as `read_only=True` events inside `work_board.json`, and automatically surfaced in Cleric Morning Briefings.

---

## 3. Custom OpenAI-Compatible Gateways & Local `/v1` API

### A. Outbound Custom OpenAI-Compatible Endpoint (`custom` provider)

Connect REALM Engine outward to **LM Studio**, **Jan**, **local vLLM / llama.cpp**, **LiteLLM**, **OpenRouter**, or DPA-covered **Azure OpenAI (EU)** without touching code:

1. Open **Settings → AI & Voice** and choose **Custom / Gateway (OpenAI-Compatible)**.
2. Enter your **Base URL** (e.g. `http://127.0.0.1:1234/v1` or `https://gateway.company.com/v1`) and **Default Model ID**, then click **Save Endpoint**.
3. Save an optional API key (stored `0o600` in `secrets.json`, or `REALM_CUSTOM_API_KEY` env var — omitted cleanly for keyless local servers).

- **Local-Only Lock Behavior:** Loopback URLs (`127.0.0.1`, `localhost`, `::1`) work even while Strict Local-Only Lock is ON. Non-loopback remote gateways require disabling Local-Only Lock (or IT setting `"allow_custom_endpoint_under_local_lock": true` in `policy.json`).

### B. Inbound Local OpenAI-Compatible API (`/v1`)

Connect **VS Code**, **Cursor**, **Raycast**, **Apple Shortcuts**, or custom scripts directly to your grounded local vaults:

1. Enable **Local OpenAI-Compatible API (`/v1`)** in **Settings → AI & Voice** (or start with `REALM_ENABLE_LOCAL_API=1`).
2. Optionally set `REALM_LOCAL_API_TOKEN` in `.env` / environment to require a `Bearer` token on `/v1/*` requests.
3. Point your client to the Base URL displayed in Settings (default `http://127.0.0.1:8000/v1`).

**Security notes:**
- Strictly **loopback-only** (`127.0.0.1` / `::1`) — requests from non-loopback peers or missing client metadata fail closed with `403`.
- Cross-site browser requests are blocked by the `Sec-Fetch-Site` / `Origin` middleware.
- Supported endpoints: `GET /v1/models` and `POST /v1/chat/completions` (non-streaming and SSE streaming).

```bash
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"realm-local","messages":[{"role":"user","content":"Summarize our onboarding guide"}]}'
```

---

## 4. Terminal CLI (`realm-engine ask`)

Query your vaults directly from any shell or script without opening the browser:

```bash
# Grounded answer using the active area
realm-engine ask "How does Hybrid RRF scoring work?"

# Target a specific area and output machine-readable JSON
realm-engine ask --area engineering --json "List our ADR conventions"

# Print version
realm-engine --version
```

`realm-engine ask` respects `excluded_subfolders` and works identically from source (`uv run python main.py ask ...`), installed Python wheels, and packaged desktop binaries.

---

## 5. Inbound Model Context Protocol Server (`realm-engine mcp`)

Expose your local REALM vaults to **Claude Desktop**, **Cursor**, **VS Code**, or any MCP-compatible host over `stdio`:

```json
{
  "mcpServers": {
    "realm-engine": {
      "command": "realm-engine",
      "args": ["mcp"],
      "env": {
        "REALM_DATA_DIR": "/path/to/your/realm/data",
        "REALM_MCP_AREAS": "knowledge_base,engineering"
      }
    }
  }
}
```

If running directly from a source checkout, replace `"command": "realm-engine", "args": ["mcp"]` with `"command": "uv", "args": ["run", "--directory", "/path/to/realm-engine", "python", "main.py", "mcp"]`.

**MCP Safety Guarantees:**
- Read-only vault tools respecting case-insensitive `excluded_subfolders` and optional `REALM_MCP_AREAS` allowlist.
- Bounded 256 KiB JSON-RPC stdin line reads, `O_NOFOLLOW` symlink protection, and sanitized error messages.

---

## 6. Headless Read-Only Public API (`REALM_MODE=public`)

Publish selected vaults as a stateless, read-only JSON API for static websites, Next.js docs, or internal portals:

```bash
REALM_MODE=public \
REALM_PUBLIC_AREAS=my_docs,guides \
REALM_PUBLIC_PROVIDER=kimi \
REALM_PUBLIC_MODEL=kimi-k3.1-pro \
REALM_PUBLIC_URL_TEMPLATE="/docs/{area}/{doc_id}" \
REALM_PUBLIC_ORIGINS="https://docs.example.com" \
REALM_PUBLIC_TRUSTED_PROXIES="127.0.0.1,::1" \
uv run python main.py --public --host 0.0.0.0 --port 8000
```

### Mounted Endpoints
| Endpoint | Purpose |
|---|---|
| `GET /healthz` | Liveness probe returning app version and mode (used by Docker `HEALTHCHECK`). |
| `GET /api/public/health` | Loaded areas, document/chunk counts, embedding status, and server-locked model name. |
| `GET /api/public/meta` | Published areas, topic counts, starter prompts, and guide metadata with canonical URLs. |
| `GET /api/public/search` | Stateless BM25 / Hybrid RRF search + Auto-Router with `#section` anchors. |
| `POST /api/public/ask` | Stateless grounded Tutor using the server-locked provider/model (visitors cannot override keys/models). |
| `GET /api/public/graph` | 2D constellation nodes & links with sanitized canonical URLs. |

### Public Mode Hardening
- **Fail-Closed Area Selection:** Refuses to expose vaults if `REALM_PUBLIC_AREAS` is unset or empty, and filters out `excluded_subfolders` configured in `workspace.json`.
- **Unmounted Local Surface:** Every local write, upload, settings, secret, backup, GDPR scrub, Terminal, Modules, Living Memory, Skills, MCP Hub, A2A, Blueprint Packs, Health, Requirements, SEO, Programming, Autonomy, Built-In Browser, Messaging Channels Bridge, Social Studio, Solo Finance Studio, and Mobile Companion route is completely unmounted (`404`).
- **Complete Atomic Quota Accounting & Fail-Closed Degradation:** Tracks combined embedding + LLM + conversation history cost per IP (`REALM_PUBLIC_IP_RPM`, `REALM_PUBLIC_IP_DAILY`) and globally (`REALM_PUBLIC_DAILY_LIMIT`, `REALM_PUBLIC_DAILY_USD`) with a persistent `0o600` atomic SQLite store (`REALM_PUBLIC_QUOTA_DB`, or `<data_dir>/.public_quota.sqlite3`), reserves an estimated provider cost and the full answer allowance before dispatch, never touches local `budget_state.json`, and falls back cleanly to `$0` search results (`fallback_mode: "search_only"`, header `X-Realm-Fallback: quota_limit`). If the SQLite quota store is unavailable (e.g., read-only filesystem without a writable `REALM_PUBLIC_QUOTA_DB`), paid AI answers fail closed to `$0` search-only (`quota_scope: "fail_closed_search_only"`) — single-worker ephemeral in-memory limits are never enabled silently and require explicit `REALM_PUBLIC_ALLOW_MEMORY_QUOTA=1`. For multi-host clusters that do not share a disk volume, also configure provider-side hard spend limits.
- **Strict Trusted Proxy Verification:** Only honors `X-Forwarded-For` from exact loopback or IPs/CIDRs explicitly listed in `REALM_PUBLIC_TRUSTED_PROXIES` (never blanket RFC 1918 private peers), rejects duplicate forwarding headers (`400`), and validates extracted client IP hops before rate-limiting.
