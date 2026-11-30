"""Automated architecture tests for the AI Engineering Knowledge Engine."""

import ast
import re
from pathlib import Path
from typing import get_args

from core import provider_adapters, provider_caps
from core.contracts import ProviderName

CORE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CORE_DIR.parent
FEATURES_DIR = REPO_ROOT / "features"
SLICES = sorted(path for path in FEATURES_DIR.iterdir() if path.is_dir())
COMPOSITION_ROOT_EXCLUDED = {"app.py", "test_ui.py"}
MAX_LINES = 150
FRONTEND_MAX_LINES = 350
FRONTEND_TEMPLATES = {"template.py", "modals.py", "script.py", "chat_actions.py"}
_CLOUD_CHAT_URL_RE = re.compile(
    r"https://(?:api\.openai\.com/v1/(?:chat|responses)|api\.anthropic\.com/v1/messages|"
    r"api\.moonshot\.ai|api\.deepseek\.com|generativelanguage\.googleapis\.com/v1beta/openai/chat|"
    r"api\.x\.ai/v1/(?:chat|responses)|api\.mistral\.ai/v1/chat)"
)
_WIRE_PARAM_ALLOWED = frozenset({
    "core/provider_caps.py", "core/provider_adapters.py", "core/provider_http.py",
    "core/contracts.py", "core/prefs_contracts.py",
    "features/agent_harness/subagents.py", "features/ui/query_engine.py",
    "features/ui/stream_routes.py", "features/ui/public_config.py", "features/ui/public_routes.py",
})


def line_limit(path: Path) -> int:
    relative = path.relative_to(REPO_ROOT)
    frontend = relative.parts[:2] == ("features", "ui")
    if frontend and (path.name in FRONTEND_TEMPLATES or path.name.endswith("_script.py")):
        return FRONTEND_MAX_LINES
    if relative.parts[:3] == ("features", "ui", "static") and path.suffix in {".js", ".css"}:
        return FRONTEND_MAX_LINES
    return MAX_LINES


def _feature_imports(tree: ast.Module) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("features."):
                    modules.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("features."):
            modules.add(node.module)
    return modules


def test_file_size_ceiling() -> None:
    """Backend sources stay within 150 lines; frontend templates/assets may use 350."""
    excluded = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "build", "dist"}
    sources = sorted(p for p in REPO_ROOT.rglob("*") if p.suffix in {".py", ".js", ".css"} and not excluded.intersection(p.parts))
    oversized = [f"{p}: limit {line_limit(p)}" for p in sources if len(p.read_text(encoding="utf-8").splitlines()) > line_limit(p)]
    assert oversized == []


def test_line_limits_distinguish_routes_from_templates() -> None:
    assert line_limit(REPO_ROOT / "features/ui/graph_script.py") == 350
    assert line_limit(REPO_ROOT / "features/ui/static/graph.js") == 350
    assert line_limit(REPO_ROOT / "features/ui/document_routes.py") == 150
    assert line_limit(REPO_ROOT / "features/ingestion/service.py") == 150


def test_vertical_slice_isolation() -> None:
    """Feature slices must not import from other feature slices."""
    violations: list[str] = []
    for slice_dir in SLICES:
        for py_file in sorted(slice_dir.rglob("*.py")):
            if slice_dir.name == "ui" and py_file.name in COMPOSITION_ROOT_EXCLUDED:
                continue
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            for module in _feature_imports(tree):
                imported_slice = module.removeprefix("features.").split(".")[0]
                if imported_slice != slice_dir.name:
                    violations.append(f"{py_file} imports {module}")
    assert violations == []


def test_all_providers_registered_adapted_and_in_matrix() -> None:
    """Every ProviderName must exist in PROVIDER_REGISTRY, ADAPTERS, and the 10-provider matrix test."""
    all_providers = set(get_args(ProviderName))
    assert set(provider_caps.PROVIDER_REGISTRY) == all_providers
    assert set(provider_adapters.ADAPTERS) == set(get_args(provider_caps.WireProtocol))
    matrix_src = (FEATURES_DIR / "tutor_agent/test_all_providers_matrix.py").read_text(encoding="utf-8")
    matrix_tree = ast.parse(matrix_src)
    tested = {
        node.elts[0].value
        for node in ast.walk(matrix_tree)
        if isinstance(node, ast.Tuple) and len(node.elts) == 6 and isinstance(node.elts[0], ast.Constant) and isinstance(node.elts[0].value, str)
    }
    assert all_providers.issubset(tested), f"Missing from provider matrix: {sorted(all_providers - tested)}"


def _is_raw_assistant_tool_calls_dict(node: ast.Dict) -> bool:
    pairs = {k.value: v for k, v in zip(node.keys, node.values, strict=True) if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    role_val = pairs.get("role")
    return "tool_calls" in pairs and isinstance(role_val, ast.Constant) and role_val.value == "assistant"


def test_single_provider_and_tool_transcript_boundaries() -> None:
    """Forbid scattered cloud chat URLs, hand-built assistant tool_calls dicts, and wire-param leaks."""
    url_violations: list[str] = []
    tool_dict_violations: list[str] = []
    wire_param_violations: list[str] = []
    for root in (CORE_DIR, FEATURES_DIR):
        for py_file in sorted(root.rglob("*.py")):
            if py_file.name.startswith("test_") or py_file.name == "conftest.py":
                continue
            rel = py_file.relative_to(REPO_ROOT).as_posix()
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=rel)
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if rel != "core/provider_caps.py" and _CLOUD_CHAT_URL_RE.search(node.value):
                        url_violations.append(f"{rel}:{node.lineno}")
                    if rel not in _WIRE_PARAM_ALLOWED and node.value in {"max_completion_tokens", "max_output_tokens", "reasoning_effort"}:
                        wire_param_violations.append(f"{rel}:{node.lineno}:{node.value}")
                elif isinstance(node, ast.Dict) and rel != "core/tool_messages.py" and _is_raw_assistant_tool_calls_dict(node):
                    tool_dict_violations.append(f"{rel}:{node.lineno}")
    assert url_violations == [], f"Cloud chat URLs must live only in core/provider_caps.py: {url_violations}"
    assert tool_dict_violations == [], f"Use core.tool_messages.assistant_tool_step() instead of raw assistant tool_calls dicts: {tool_dict_violations}"
    assert wire_param_violations == [], f"Wire parameters belong only in core/provider_caps.py & core/provider_adapters.py: {wire_param_violations}"


def test_no_browser_phrase_regex_routing() -> None:
    """Forbid reintroducing hardcoded phrase-matching browser intent gates."""
    forbidden = ("should_use_browser_tools", "is_explicit_browser_intent", "is_open_browser_intent")
    for rel in ("core/browser_tools.py", "core/browser_tool_page.py"):
        src = (REPO_ROOT / rel).read_text(encoding="utf-8")
        for sym in forbidden:
            assert sym not in src, f"Hardcoded browser phrase router '{sym}' must not exist in {rel}"
