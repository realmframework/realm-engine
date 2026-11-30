"""Model capability classification and filtering for local Ollama and cloud providers."""

from core.model_catalog_metadata import special_model_kind

EMBEDDING_PREFIXES = (
    "nomic-embed", "mxbai-embed", "bge-", "all-minilm",
    "text-embedding", "mistral-embed", "gemini-embedding",
)
AUDIO_PREFIXES = ("whisper", "phonon", "kokoro", "piper", "tts-", "voxtral", "lyria")
NON_CHAT_TOKENS = (
    "dall-e", "gpt-image", "chatgpt-image", "imagen", "nano-banana", "grok-imagine",
    "veo-", "sora", "genie", "moderation", "transcribe", "realtime", "-tts",
    "turbo-instruct", "babbage", "davinci", "mistral-ocr",
)


def is_embedding_model(model_name: str) -> bool:
    """Return True if ``model_name`` is an embedding model rather than a chat LLM."""
    lower = model_name.strip().lower()
    return special_model_kind(lower) == "embedding" or any(lower.startswith(prefix) for prefix in EMBEDDING_PREFIXES) or "embed" in lower


def is_audio_model(model_name: str) -> bool:
    """Return True if ``model_name`` is an STT or TTS audio model."""
    lower = model_name.strip().lower()
    return special_model_kind(lower) == "audio" or any(lower.startswith(prefix) for prefix in AUDIO_PREFIXES)


def is_non_chat_model(model_name: str) -> bool:
    """Return True if ``model_name`` is an image, video, moderation, audio, or legacy completion model."""
    lower = model_name.strip().lower()
    return special_model_kind(lower) in {"image", "video", "audio", "other"} or any(tok in lower for tok in NON_CHAT_TOKENS)


def discover_models(model_names: list[str]) -> dict[str, list[str]]:
    """Classify deduplicated model names into ``chat_models``, ``embedding_models``, and ``audio_models``."""
    chat_models: list[str] = []
    embedding_models: list[str] = []
    audio_models: list[str] = []
    for name in dict.fromkeys(raw.strip() for raw in model_names if raw and raw.strip()):
        if is_embedding_model(name):
            embedding_models.append(name)
        elif is_audio_model(name):
            audio_models.append(name)
        elif not is_non_chat_model(name):
            chat_models.append(name)
    return {"chat_models": chat_models, "embedding_models": embedding_models, "audio_models": audio_models}


def filter_chat_models(model_names: list[str]) -> list[str]:
    """Return only valid chat LLMs in the live order returned by the provider."""
    return discover_models(model_names)["chat_models"]


def extract_openai_chat_models(raw: object) -> list[str]:
    """Extract and filter chat model IDs from an OpenAI-compatible /models response."""
    data_list = raw.get("data") if isinstance(raw, dict) else None
    return filter_chat_models([str(m.get("id", "")).removeprefix("models/") for m in (data_list or []) if isinstance(m, dict)])


def discover_custom_models(
    base_url: str, fallback_model: str, api_key: str | None, fetch_json: object
) -> list[str]:
    """Discover chat models from a Custom OpenAI-compatible /models endpoint with fallback."""
    fb = [fallback_model] if fallback_model else []
    if not base_url or not callable(fetch_json):
        return fb
    try:
        raw = fetch_json(base_url, api_key)
        return extract_openai_chat_models(raw) or fb
    except Exception:
        return fb


def extract_anthropic_text(payload: object) -> str:
    """Extract the first text block from an Anthropic Messages API response payload."""
    blocks = payload.get("content") if isinstance(payload, dict) else None
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("Empty Anthropic response")
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
            return block["text"]
    for block in blocks:
        if isinstance(block, dict) and isinstance(block.get("text"), str):
            return block["text"]
    raise ValueError("No text block in Anthropic response")
