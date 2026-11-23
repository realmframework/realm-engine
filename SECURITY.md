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
- **Localhost Defense-in-Depth (`core/http_guard.py`):** Binds to `127.0.0.1` by default, rejects spoofed `Host` / duplicate security headers, enforces same-origin `Origin` / `Referer` / `Sec-Fetch-Site` checks and Content-Type guards on state-changing routes, blocks cross-site `GET` requests to `/api/*` and `/v1/*`, and attaches strict CSP, `CORP`, `COOP`, and `Cache-Control: no-store`.
- **SSRF, Isolated Browser & File Boundaries (`core/net_security.py`, `core/file_types.py`):** Outbound fetches resolve DNS, reject private/loopback/link-local/multicast/CGNAT/NAT64/cloud-metadata IPs, and pin connections per hop. Built-In Browser runs in an isolated `.browser_profile` (zero personal cookies) over loopback-only CDP. Vault reads/writes enforce canonical path containment (`O_NOFOLLOW`), reserved system directories (`REALM_RESERVED_ROOT_DIRS`), ignored secrets/build folders, and bounded archive/XML/upload limits.
- **Secret Handling:** Saved API keys (`secrets.json`) and channel tokens (`.channels_secrets.json`) live in `0600` owner-only storage, are excluded from ZIP backups, Blueprint Packs, and diagnostics, are never echoed back in plaintext, and are scrubbed from error responses and logs.
- **Supply Chain Integrity:** Releases publish `SHA256SUMS.txt` checksums and a CycloneDX SBOM (`*-sbom.cdx.json`), and CI audits locked dependencies with `pip-audit`.

See [docs/PRIVACY_AND_COMPLIANCE.md](docs/PRIVACY_AND_COMPLIANCE.md) and [NOTICE](NOTICE) for full security architecture, compliance boundaries, and disclaimers.

## Reporting a Vulnerability

**Please do not report security vulnerabilities in public GitHub issues.**

1. Use **GitHub Private Vulnerability Reporting** on this repository (**Security → Advisories → Report a vulnerability**).
2. Include a clear description of the issue, affected component/version, reproduction steps or proof-of-concept, and any suggested mitigation.
3. Expect an acknowledgement within **72 hours** and a remediation timeline once reproduced. Coordinated disclosure will credit reporters unless anonymity is requested.
