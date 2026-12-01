# AI Engineering Knowledge Engine - AI Agent Constitution

## Verification Gate (MANDATORY)
After ANY code change, you MUST run this exact command:
`uv run ruff check . && uv run pyright && uv run pytest`
You are forbidden from finishing your turn until all three tools return 0 errors.

## Security Change Gate

Read `SECURITY.md` before editing access control, file handling, subprocesses, agent tools, publication, outbound connections, resource limits, dependencies, or packaging. Describe who controls the input, what it can reach, which data or device resources are at stake, and where the trusted check runs. Treat files, skills, model output, and tool responses as untrusted input. Imports must preserve existing consent and administrative policy.

When changing a security boundary, add a focused regression test through its normal entry point for both the denied case and the legitimate case. Include restart, stale state, or concurrent access where it affects the rule. Use synthetic data, do not weaken a check to pass a test, and do not run an unfamiliar project's scripts as part of verification.

For work that can materially change CPU, GPU, RAM, disk, or network use, review idle, ordinary, and limit-hit behavior. Record before and after evidence for affected workloads on representative hardware. Include cancellation or shutdown and cleanup, especially for child processes and partial files. Keep conservative defaults and preserve OS protections. A change to a budget or permission needs evidence for the new scope.

Keep security finding details private. Record affected versions, the exact tested revision, tests, and unresolved exposure. Hold the affected release while a confirmed high-impact issue remains unresolved. For a change to a major trust boundary, obtain an independent review of the exact release candidate before recommending release.

## Architectural Constraints
1. **Strict Vertical Slices:** All features live inside `features/<slice_name>/` containing only `service.py`, `router.py`, and `test_<slice_name>.py`.
2. **Contract-First:** All shared Pydantic models MUST live in `core/contracts.py`. Use Pydantic v2 syntax (`model_config = ConfigDict(strict=True)`).
3. **No Cross-Slice Imports:** Files inside `features/<slice_name>/` may ONLY import from `core/`. Never import from another feature slice.
4. **Pure Functions:** Prefer stateless functions over classes. Only use classes for Pydantic `BaseModel` schemas.
5. **Line Ceilings:** Backend Python logic and FastAPI routes stay at or below 150 lines. Frontend HTML/JS template modules in `features/ui/` and `.js`/`.css` assets in `features/ui/static/` may use up to 350 lines. Keep frontend code readable; do not compress or remove interactions to satisfy the backend limit. `core/test_architecture.py` owns the executable classification.
6. **Single Provider & Wire-Protocol Boundary:** All provider endpoints and model capability rules (Responses API routing, `temperature`, token-limit keys, `reasoning_effort` clamping) live ONLY in `core/provider_caps.py`; wire request encoding and response/SSE parsing live ONLY in the 4 polymorphic adapters (`core/provider_adapters.py` + `core/provider_parsers.py`); multi-step tool transcripts MUST use `core.tool_messages.assistant_tool_step(...)`. Enforced automatically by `core/test_architecture.py`.


## Immutable Gemini UI & Minimalism Guardrails
1. **Sacred Hero & Prompt Canvas:** NEVER place dropdowns, toolbars, banners or extra controls between “Where should we start?” and the single prompt pill, or floating above the docked chat pill.
2. **Fixed Prompt Pill Anatomy:** The pill may ONLY contain the circular `+` on the left; the text input in the center, plus a compact removable `[Folder/File SVG] <Name> ✕` chip ONLY for an actively selected non-default scope; and `Model ⌄`, microphone and submit-arrow controls on the right. The scope chip MUST be completely hidden (`display: none`) in default `Entire Area` mode.
3. **Progressive Disclosure Over Clutter:** Configuration, folder scoping, voice settings and diagnostics MUST live in the left sidebar, Library or native `<dialog>` modals—NEVER on the primary chat canvas.
4. **Zero Raw Tokens or Emojis:** NEVER expose raw `[REDACTED_*]` tokens or generic `Page N` labels in hero starter prompts. Use crisp 1.5px stroke monochrome SVG icons, NEVER cartoon emojis.

## Release, Packaging & DRY Discipline
1. **Manual-Test-First Release Gate:** Local `git commit` checkpoints are welcome to keep history clean and reversible, but NEVER run `git tag`, `git push`, bump versions (`pyproject.toml`, `core/version.py`, `packaging/realm-engine.iss`), or create GitHub Releases until the user has manually tested the rebuilt local app and explicitly approved releasing.
2. **Clean Local Build After Desktop/UI Changes:** Rebuild ONLY the signed local macOS bundle via `./packaging/build_macos.sh --auto-sign --require-signed --skip-dmg` and keep `dist/` spotless (zero stale `.dmg` installers and zero duplicate `dist/REALM Engine/` folder).
3. **Release Integrity:** Follow `packaging/RELEASING.md` for evidence tied to the exact release revision and installer hashes. Keep Apple signing on a trusted local Mac. GitHub workflows use read-only repository access and commit-pinned actions. Windows workflow outputs are unsigned test candidates.
4. **True DRY Reuse:** Always reuse real shared views, APIs, SSE readers, and modal/popover helpers rather than creating parallel custom mini-widgets or duplicated boilerplate.
