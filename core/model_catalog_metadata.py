"""Bound provider-supplied catalog metadata before storing or displaying it."""

import math
import re
from datetime import UTC, datetime
from typing import Literal, NotRequired, TypedDict, cast, get_args

from core.contracts import ProviderName

ModelKind = Literal["chat", "vision", "image", "video", "audio", "embedding", "other"]
_CHAT_KINDS = {"chat", "vision"}
_OUTPUT_KINDS: tuple[ModelKind, ...] = ("image", "video", "audio")
_NON_CHAT_NAMES: tuple[tuple[ModelKind, str], ...] = (
    ("image", r"(?:^|[-_. ])(?:nano[-_ ]?banana|imagen|dall-e|gpt-image|chatgpt-image|grok-imagine-image)(?:$|[-_. ])|^gemini-.*-image(?:$|-)"),
    ("video", r"(?:^|[-_. ])(?:veo|sora|genie|grok-imagine-video)(?:$|[-_. ])|^gemini-omni-"),
    ("audio", r"whisper|phonon|kokoro|piper|voxtral|lyria|transcrib|realtime|(?:^|[-_. ])tts(?:$|[-_. ])|^gemini-.*-live"),
    ("embedding", r"embed|^bge-|^all-minilm"),
    ("other", r"moderation|turbo-instruct|babbage|davinci|^gemini-decision|^mistral-ocr"),
)
_NAME_PATTERNS: tuple[tuple[ModelKind, re.Pattern[str]], ...] = tuple((kind, re.compile(pattern, re.IGNORECASE)) for kind, pattern in _NON_CHAT_NAMES)
_DATE_SUFFIX = re.compile(r"-(\d{4}-\d{2}-\d{2})$")


class ModelDetails(TypedDict, total=False):
    name: str
    kind: ModelKind
    date: str
    rates: tuple[float, float]
    price_basis: str
    reference: bool
    deprecated: bool


class DiscoveredCatalog(TypedDict):
    models: list[str]
    details: NotRequired[dict[str, ModelDetails]]


def special_model_kind(model_id: str) -> ModelKind | None:
    return next((kind for kind, pattern in _NAME_PATTERNS if pattern.search(model_id)), None)


def can_use_for_chat(details: ModelDetails) -> bool:
    return details.get("kind", "chat") in _CHAT_KINDS


def _iso_date(value: object) -> str:
    try:
        if type(value) is int and 946_684_800 <= value < 4_102_444_800:
            return datetime.fromtimestamp(value, UTC).date().isoformat()
        if isinstance(value, str) and 10 <= len(value) <= 40:
            return datetime.fromisoformat(value).date().isoformat()
    except (OSError, OverflowError, ValueError):
        pass
    return ""


def model_id_date(model_id: str) -> str:
    match = _DATE_SUFFIX.search(model_id)
    return _iso_date(match[1]) if match else ""


def _rate(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 10_000 and math.isfinite(value)


def clean_details(raw: object) -> ModelDetails:
    if not isinstance(raw, dict):
        return {}
    out: ModelDetails = {}
    name, kind = raw.get("name"), raw.get("kind")
    if isinstance(name, str) and 0 < len(name) <= 120 and name.isprintable():
        out["name"] = name
    if kind in get_args(ModelKind):
        out["kind"] = cast(ModelKind, kind)
    if raw.get("deprecated") is True:
        out["deprecated"] = True
    if stamp := _iso_date(raw.get("date")):
        out["date"] = stamp
    rates = raw.get("rates")
    if isinstance(rates, (tuple, list)) and len(rates) == 2 and all(_rate(n) for n in rates):
        out["rates"] = (float(rates[0]), float(rates[1]))
    return out


def _kind(provider: ProviderName, model_id: str, item: dict[str, object]) -> ModelKind | None:
    if detected := special_model_kind(model_id):
        return detected
    caps = item.get("capabilities")
    if isinstance(caps, dict) and caps.get("completion_chat") is False:
        return "other"
    methods = item.get("supportedGenerationMethods")
    if isinstance(methods, list) and methods and "generateContent" not in methods:
        return "embedding" if "embedContent" in methods else "other"
    outputs = item.get("output_modalities")
    if isinstance(outputs, list) and outputs and "text" not in outputs:
        for kind in _OUTPUT_KINDS:
            if kind in outputs:
                return kind
        return "other"
    inputs = item.get("input_modalities")
    if isinstance(inputs, list) and "image" in inputs or isinstance(caps, dict) and caps.get("vision") is True:
        return "vision"
    if isinstance(outputs, list) and "text" in outputs or isinstance(caps, dict) and caps.get("completion_chat") is True:
        return "chat"
    return "chat" if provider in {"builtin", "anthropic"} else None


def provider_details(provider: ProviderName, model_id: str, item: dict[str, object]) -> ModelDetails:
    prices: object = None
    if provider == "xai":
        prompt = item.get("prompt_text_token_price")
        completion = item.get("completion_text_token_price")
        if type(prompt) is int and type(completion) is int and 0 < prompt <= 100_000_000 and 0 < completion <= 100_000_000:
            # xAI reports US cents per 100 million tokens.
            prices = [prompt / 10_000, completion / 10_000]
    return clean_details({
        "name": item.get("display_name") or item.get("displayName") or (item.get("name") if provider == "mistral" else None),
        "kind": _kind(provider, model_id, item),
        "date": _iso_date(item.get("created")) or _iso_date(item.get("created_at")),
        "rates": prices,
        "deprecated": provider == "openai" and bool(_iso_date(item.get("shutdown_date"))),
    })
