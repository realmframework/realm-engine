# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| `0.10.x` / `main` | Yes |
| `< 0.10.0` | No (please upgrade) |

## Security Model & Trust Boundaries

REALM Knowledge Engine is designed as a **local-first desktop / single-node application** with an optional **stateless read-only Public API (`REALM_MODE=public`)**:

- **Strict Local-Only Lock (Default ON):** Blocks server-side cloud LLM, cloud embeddings, cloud model discovery, cloud TTS, browser dictation, opt-in web search, web clipping, SEO live fetches, Built-In Browser navigation, External A2A peer calls, remote HTTP MCP Client calls, and Telegram Channels polling/replies (`403`). Enforces loopback-only `OLLAMA_HOST` (unless `REALM_ALLOW_REMOTE_OLLAMA=1`) and allows loopback Custom OpenAI-Compatible Endpoints (`127.0.0.1` / `localhost`, e.g., LM Studio / local vLLM) while blocking remote custom gateways unless unlocked or explicitly allowed by IT policy.
- **Optional Admin Policy Lock (`policy.json` / `REALM_POLICY_PATH`):** Invisible unless deployed. Lets organizations enforce Strict Local-Only Lock, disable selected opt-in modules (e.g., `health_vitality`, `channels_bridge`), cap maximum REALM Autonomy ceilings, restrict allowed LLM providers, or pin an approved corporate OpenAI-compatible gateway.
- **Append-Only Structured Audit Trail (`<data_dir>/logs/audit.jsonl`, `0600`):** Records secret-scrubbed UTC JSONL events for AI queries (with `external_egress` flag), Autonomy Tier patches, Tier 3 outbound actions, policy blocks, PII scrubs, and backups, exportable as JSONL or formula-safe CSV.
- **Localhost Defense-in-Depth & Scoped HTTPS Companion (`core/http_guard.py`, `core/companion.py`):** Desktop and CLI local admin listeners bind strictly to `127.0.0.1` (non-loopback CLI binds require explicit `REALM_ALLOW_NON_LOOPBACK=1`), verify the peer socket address authoritatively (non-loopback peers can never spoof a loopback `Host`, and local admin routes reject forwarded proxy headers), reject duplicate security/forwarding headers (`400`), enforce same-origin `Origin` / `Referer` / `Sec-Fetch-Site` and Content-Type guards on mutations, block cross-site `GET` requests to `/api/*` and `/v1/*`, and attach strict CSP, `CORP`, `COOP`, `Cache-Control: no-store`, and `HSTS` over HTTPS. Opt-in Mobile Companion requires HTTPS (`REALM_COMPANION_PUBLIC_URL=https://...` or `REALM_COMPANION_TLS_CERT` + `REALM_COMPANION_TLS_KEY`), enforces a strict 4-endpoint default-deny allowlist (`GET /api/memory`, `POST /api/channels/capture`, read-only `GET /api/search`, `GET /api/social`), and uses server-enforced expiring signed `v2` `Secure; HttpOnly; SameSite=Strict` cookies with per-session logout revocation.
- **SSRF, Isolated Browser, Vault Autofill & File Boundaries (`core/net_security.py`, `core/vault_origin.py`, `features/programming/api_lab_net.py`, `core/file_types.py`):** Outbound fetches and API Lab requests disable implicit redirects and proxy env leaks (`follow_redirects=False`, `trust_env=False`), resolve DNS per hop, reject cloud-metadata/link-local/multicast/CGNAT/NAT64/unspecified (`0.0.0.0`) targets, and pin connections per hop. Built-In Browser runs through an isolated Chromium profile and a DNS-pinning TCP relay for each web connection, including redirects and subresources. The browser checks that the relay is in effect before opening user pages. Development previews use a separate ephemeral context, restricted to the exact loopback destination chosen during a manual action. Session restore grants public browsing only. The macOS desktop window still uses WebKit for REALM itself. Autofill enforces exact canonical `(scheme, host, port)` origin checks both server-side and inside the live page before autofilling saved logins (HTTPS required outside loopback). Vault reads/writes enforce canonical path containment (`O_NOFOLLOW`), reserved system directories (`REALM_RESERVED_ROOT_DIRS`), ignored secrets/build folders, and bounded archive/XML/upload limits. Windows containment walks local-drive paths one component at a time and checks each opened handle before enumeration or reading. Junctions, cloud placeholder reparse points, and remote drives are excluded.
- **Public Mode Proxy Trust & Shared Quota Store (`features/ui/public_proxy.py`, `core/public_quota_store.py`):** Under `REALM_MODE=public`, `X-Forwarded-For` is honored ONLY from exact loopback or explicitly allowlisted `REALM_PUBLIC_TRUSTED_PROXIES` IPs/CIDRs (never blanket RFC 1918), and per-IP/global daily request and USD caps are enforced atomically across restarts and local workers via `0600` SQLite (`REALM_PUBLIC_QUOTA_DB`, or `<data_dir>/.public_quota.sqlite3`). If the SQLite quota store is unavailable, paid AI/embedding calls fail closed to `$0` search-only (`quota_scope: "fail_closed_search_only"`) unless single-worker ephemeral in-memory limits are explicitly opted in via `REALM_PUBLIC_ALLOW_MEMORY_QUOTA=1`. Workers independently limit anonymous request admission before catalog or retrieval work. Published lexical statistics are prepared once per snapshot. Multi-host deployments should also use provider-side spend caps and a shared ingress rate limit.
- **Secret Handling:** Saved API keys (`secrets.json`) and channel tokens (`.channels_secrets.json`) live in `0600` owner-only storage, are excluded from ZIP backups, Blueprint Packs, and diagnostics, are never echoed back in plaintext, and are scrubbed from error responses and logs. Import and snapshot creation reject recognizable credential documents, including legacy Markdown conversions that preserve credential filenames or provider stores. Previously published data requires separate incident review.
- **Supply Chain Integrity:** Releases publish `SHA256SUMS.txt` checksums and a CycloneDX SBOM (`*-sbom.cdx.json`), and CI audits locked dependencies with `pip-audit`.

See [docs/PRIVACY_AND_COMPLIANCE.md](docs/PRIVACY_AND_COMPLIANCE.md) and [NOTICE](NOTICE) for full security architecture, compliance boundaries, and disclaimers.

## Required Security Properties

- A local listener must authenticate access to administrative actions and verify ownership of the server before opening the desktop UI. A loopback address is shared by local accounts. Mobile Companion and the Public API have separate, narrower authority.
- Opening or importing a document, project, backup, skill, or workflow grants no new permissions. Treat their contents as untrusted data. Enforce current user consent and administrative restrictions where processes, tools, scheduled jobs, file changes, and external calls execute.
- External reads and writes require permitted destinations. Keep credentials bound to the destination they were supplied for. Preserve Local-Only Lock across startup, fallback, redirects, and background work.
- Public responses may contain only explicitly published content that passes the current exclusions. Apply secret and path checks before reading and publishing. Preserve exclusions on errors and prevent stale indexes from restoring access.
- Bound network responses, imports, queues, and parser work before buffering or expansion. Keep revocation, quotas, and authorization effective across retries, restarts, and concurrent operations.

Changes at these boundaries require tests for denied and legitimate use. A passing suite, a signed build, and a review of the exact candidate establish different parts of release readiness. See the repository's [security change and release gates](AGENTS.md).

## Reporting a Vulnerability

**Please do not report security vulnerabilities in public GitHub issues.**

1. Use **GitHub Private Vulnerability Reporting** on this repository (**Security → Advisories → Report a vulnerability**).
2. Include a clear description of the issue, affected component/version, reproduction steps or proof-of-concept, and any suggested mitigation.
3. Expect an acknowledgement within **72 hours** and a remediation timeline once reproduced. Coordinated disclosure will credit reporters unless anonymity is requested.
