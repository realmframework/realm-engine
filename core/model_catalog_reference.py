"""Sourced model facts for providers whose account inventory leaves fields out.

Reference rates are for standard, uncached text tokens in USD per million. They
are for comparison in Settings and are independent of budget enforcement.
"""

from datetime import UTC, datetime

from core.contracts import ProviderName
from core.model_catalog_metadata import ModelDetails

PRICES_CHECKED = "2026-11-27"
PRICING_PAGES: dict[ProviderName, str] = {
    "openai": "https://developers.openai.com/api/docs/pricing",
    "gemini": "https://aistudio.google.com/docs/pricing",
    "anthropic": "https://platform.claude.com/docs/en/about-claude/pricing",
    "kimi": "https://platform.kimi.ai/docs/pricing/chat",
    "deepseek": "https://api-docs.deepseek.com/quick_start/pricing/",
    "xai": "https://docs.x.ai/developers/models",
    "mistral": "https://docs.mistral.ai/inference/pricing?currency=usd",
}

# Exact API identifiers only. Alias pricing can change when providers retarget an ID.
_RATES: dict[ProviderName, dict[str, tuple[float, float]]] = {
    "openai": {
        "gpt-6.2-astra": (8, 40),
        "gpt-6.2-sol": (2, 10),
        "gpt-6-astra": (10, 50),
        "gpt-6.1-sol": (2, 10),
        "gpt-6.1-terra": (1, 5),
        "gpt-5.4-mini": (0.75, 4.50),
        "gpt-5.4-mini-2026-03-17": (0.75, 4.50),
        "chat-latest": (5, 30),
        "gpt-4.1": (2, 8),
        "gpt-4.1-2025-04-14": (2, 8),
        "gpt-4.1-mini": (0.40, 1.60),
        "gpt-4.1-mini-2025-04-14": (0.40, 1.60),
    },
    "anthropic": {
        "claude-fable-5-2": (8, 40),
        "claude-opus-5-5": (4, 20),
        "claude-sonnet-5-5": (2, 10),
        "claude-haiku-5-5": (0.10, 0.50),
        "claude-opus-4-8": (5, 25),
        "claude-opus-4-7": (5, 25),
        "claude-opus-4-6": (5, 25),
        "claude-sonnet-4-6": (3, 15),
        "claude-haiku-4-5-20251001": (1, 5),
    },
    "gemini": {
        "gemini-4-neon": (3, 15),
        "gemini-4-hydrogen": (1.5, 7.5),
        "gemini-3.5-flash-lite": (0.30, 2.50),
        "gemini-3.1-flash-lite": (0.25, 1.50),
        "gemini-3.1-pro-preview": (2, 12),
    },
    "deepseek": {
        "deepseek-flash": (0.30, 1.20),
    },
    "mistral": {
        "mistral-large-4": (0.70, 2.10),
        "mistral-large-4-0": (0.70, 2.10),
        "mistral-small-2603": (0.15, 0.60),
        "mistral-small-4-0-26-03": (0.15, 0.60),
        "ministral-14b-2512": (0.20, 0.20),
        "ministral-8b-2512": (0.15, 0.15),
        "ministral-3b-2512": (0.10, 0.10),
    },
}

# Dates for stable IDs, or for a preview where the preview is the named offering.
# https://aistudio.google.com/docs/changelog
_GEMINI_RELEASES = {
    "gemini-4-neon": ("Gemini 4 Neon", "2026-11-18"),
    "gemini-4-hydrogen": ("Gemini 4 Hydrogen", "2026-11-17"),
    "gemini-4-carbon": ("Gemini 4 Carbon", "2026-11-10"),
    "gemini-nano-banana-2.1": ("Nano Banana 2.1", "2026-10-06"),
    "gemini-3.8-flash": ("Gemini 3.8 Flash", "2026-09-02"),
    "gemini-3.6-flash": ("Gemini 3.6 Flash", "2026-07-21"),
    "gemini-3.5-flash-lite": ("Gemini 3.5 Flash-Lite", "2026-07-21"),
    "gemini-3.1-flash-lite-image": ("Nano Banana 2 Lite", "2026-06-30"),
    "gemini-3.1-flash-image": ("Nano Banana 2", "2026-05-28"),
    "gemini-3-pro-image": ("Nano Banana Pro", "2026-05-28"),
    "gemini-3.1-flash-lite": ("Gemini 3.1 Flash-Lite", "2026-05-07"),
    "gemini-3.1-pro-preview": ("Gemini 3.1 Pro Preview", "2026-02-19"),
    "gemini-2.5-flash-image": ("Nano Banana", ""),
}
_OPENAI_NAMES = {
    "gpt-6.2-astra": "GPT-6.2 Astra",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "gpt-6.1-sol": "GPT-6.1 Sol",
    "gpt-6.1-terra": "GPT-6.1 Terra",
    "gpt-6-astra": "GPT-6 Astra",
    "gpt-5.4-mini": "GPT-5.4 mini",
    "gpt-4.1": "GPT-4.1",
    "gpt-4.1-mini": "GPT-4.1 mini",
}
_BASIS = {
    ("deepseek", "deepseek-flash"): "Peak rate",
    ("openai", "gpt-6.2-astra"): "Up to 272K input",
    ("openai", "gpt-6.2-sol"): "Up to 272K input",
    ("anthropic", "claude-haiku-5-5"): "Up to 100K input",
    ("gemini", "gemini-3.1-pro-preview"): "Up to 200K input",
}


# Provider notices cover aliases whose inventory metadata may omit lifecycle.
# https://developers.openai.com/api/docs/models/all
# https://aistudio.google.com/docs/deprecations
_DEPRECATED: dict[ProviderName, set[str]] = {
    "openai": {"gpt-4.1", "gpt-4.1-2025-04-14", "gpt-4.1-mini", "gpt-4.1-mini-2025-04-14"},
    "gemini": {"gemini-2.5-pro", "gemini-2.5-flash", "gemini-3.5-flash", "gemini-3.7-flash"},
}


def reference_details(provider: ProviderName, model_id: str, today: str) -> ModelDetails:
    result: ModelDetails = {}
    if model_id in _DEPRECATED.get(provider, ()):
        result["deprecated"] = True
    if provider == "openai" and model_id in _OPENAI_NAMES:
        result["name"] = _OPENAI_NAMES[model_id]
        result["kind"] = "vision"
    if provider == "gemini" and model_id in _GEMINI_RELEASES:
        name, released = _GEMINI_RELEASES[model_id]
        result["name"] = name
        if "banana" not in name.lower():
            result["kind"] = "vision"
        if released:
            result["date"] = released
    rates = _RATES.get(provider, {}).get(model_id)
    basis = _BASIS.get((provider, model_id))
    if provider == "gemini" and model_id == "gemini-3.8-flash":
        earlier = today < "2027-01-01"
        rates = (0.75, 3.75) if earlier else (1.50, 7.50)
        basis = "Through Dec 31, 2026" if earlier else None
    if rates is not None:
        result["rates"] = rates
        result["reference"] = True
    if basis:
        result["price_basis"] = basis
    return result


def today_utc() -> str:
    return datetime.now(UTC).date().isoformat()
