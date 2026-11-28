# Building Custom REALM Modules (Developer Guide)

Every studio in **REALM Engine** (Work OS, Workflows, Terminal, Study, AI Forge, Health & Vitality, Requirements, SEO/AEO/GEO, Programming, Built-In Browser, Messaging Channels Bridge, Social Studio, Solo Finance Studio) is a **strict, self-contained vertical slice**. Teams and companies can build private internal modules (e.g., ISO 9001 QMS, Contract Intake, ERP Lookup, Release Compliance) cleanly by following the exact same 6-step blueprint.

---

## Architecture Contract (Enforced Automatically)

All rules are verified on every commit by [core/test_architecture.py](../core/test_architecture.py):

1. **Zero Cross-Slice Imports:** Code in `features/<my_module>/` may import **only** from `core/` and `features.<my_module>/` — never from sibling feature slices. Only `features/ui/app.py` (the composition root) mounts routers together.
2. **Contract-First Pydantic v2:** Shared schemas live in `core/<my_module>_contracts.py` inheriting from `StrictModel` (`ConfigDict(strict=True)`).
3. **Line Ceilings:** Backend Python modules and tests stay `<= 150` lines; frontend UI script/template modules stay `<= 350` lines.
4. **Local-Only Isolation:** Mount local-only module routers exclusively inside `_build_local_app()` in `features/ui/app.py` — never inside `build_public_app()`, ensuring `REALM_MODE=public` returns `404`.

---

## Build a Module in 6 Steps

### Step 1 — Define Strict Contracts (`core/<slug>_contracts.py`)
```python
from pydantic import Field
from core.contracts import StrictModel

class AuditItem(StrictModel):
    id: str = Field(..., min_length=1, max_length=40)
    title: str = Field(..., min_length=1, max_length=160)
    status: str = Field(default="open", max_length=32)

class MyModuleState(StrictModel):
    schema_version: int = 1
    items: list[AuditItem] = Field(default_factory=list, max_length=500)
```

### Step 2 — Register the Module Manifest (`core/module_registry.py`)
Add one `ModuleManifest` entry to `MODULE_CATALOG` so it appears automatically in **Modules Hub**, respects **Lean Core**, supports agent binding, and can be controlled by IT `policy.json` (`disabled_modules`):

```python
ModuleManifest(
    id="my_module",
    name="My Company Studio",
    category="productivity",
    tagline="Short one-line description shown in Modules Hub.",
    description="Clear operational summary.",
    status="ready",
    recommended_class="mage",        # warrior | mage | hunter | cleric | bard | ""
    privacy_default="local_only",
    rail_sections=["my_module"],
    capabilities=["Feature A", "Feature B"],
)
```

If your module persists a per-area JSON file (`area_store_path(area, "my_module.json", root)`), add `"my_module.json"` to `REALM_INTERNAL_ROOT_FILES` in [core/file_types.py](../core/file_types.py) and `AREA_SIDECAR_MODELS` in [features/ui/backup_archive.py](../features/ui/backup_archive.py) so RAG ignores it while ZIP Backups preserve it cleanly. For sensitive personal stores (like `health.json` or `finance.json`), persist owner-only `0o600` under `<data_dir>/modules/<slug>/`, list the filename in `REALM_INTERNAL_ROOT_FILES`, and omit it from portable backups.

### Step 3 — Implement Pure-Function Service & Autonomy Gates (`features/<slug>/service.py`)
- Use `core.json_store` (`area_store_path`, `store_lock`, `load_model_json`, `save_model_json`) for symlink-safe, `os.fsync()` atomic persistence.
- Gate irreversible or external actions with `core.autonomy_rules.check_action_gate(root, "tier_3", approved=req.approved)` (return `202 Accepted` when `needs_approval: True`).
- Log governance-relevant actions via `core.audit_log.record_audit_event(...)`.
- Validate any external URL via `core.net_security.resolve_pinned_url(...)` and enforce `local_only` (`403`).

### Step 4 — Expose a Local-Only FastAPI Router (`features/<slug>/router.py`)
```python
def build_router(get_root, get_area, is_local_only) -> APIRouter:
    router = APIRouter(prefix="/api/my-module", tags=["my_module"])
    ...
    return router
```
Mount it inside `_build_local_app()` in [features/ui/app.py](../features/ui/app.py).

### Step 5 — Add Native `<dialog>` UI, Rail Icon & EN/DE/ES i18n
- Add a crisp 1.5px monochrome SVG icon in [features/ui/icons.py](../features/ui/icons.py) (zero emojis or Unicode dingbats).
- Gate the rail button with `data-mod-gate="my_module"` in [features/ui/sidebar_template.py](../features/ui/sidebar_template.py) so Lean Core hides it automatically until enabled.
- Create `features/ui/<slug>_template.py`, `<slug>_script.py`, and `i18n_<slug>_script.py` with **100% EN / DE / ES key parity**, and reuse existing `.mem-*` / `.fg-*` / `.wb-btn` classes for automatic Dark & Light WCAG 2.1 AA theming.
- Register a `⌘K` Command Palette action on `window.REALM_MODULE_COMMANDS` with `mod: "my_module"`.

### Step 6 — Write Unit, Isolation & Architecture Tests
Add `features/<slug>/test_<slug>.py` covering business logic, Autonomy/Local-Only Lock enforcement, symlink rejection, and `REALM_MODE=public` `404` isolation, then run the mandatory verification gate:

```bash
uv run ruff check . && uv run pyright && uv run pyright --pythonplatform Windows && uv run pytest
```

---

## Deploying Company Policies (`policy.json`)

IT administrators can deploy a read-only `policy.json` in `<data_dir>/policy.json` (or point `REALM_POLICY_PATH=/etc/realm/policy.json`) without modifying any code:

```json
{
  "organization_name": "Acme Engineering GmbH",
  "enforce_local_only": true,
  "disabled_modules": ["health_vitality", "channels_bridge"],
  "max_autonomy_ceiling": "tier_1_2",
  "allowed_providers": ["builtin", "ollama", "custom"],
  "allow_custom_endpoint_under_local_lock": true,
  "custom_base_url": "https://llm.acme.internal/v1",
  "custom_model": "qwen2.5-coder-32b",
  "disable_scheduled_routines": false
}
```

When `policy.json` is absent, REALM behaves as a standard personal desktop workspace with zero extra UI clutter.
