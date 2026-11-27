"""Direct conversational replies and authoritative model identification."""

import re
from typing import Literal

from core import local_ai_paths
from core.contracts import WorkspaceConfig
from core.custom_endpoint import resolve_custom_settings
from core.local_ai_catalog import MODEL_BY_ID, preset_meta

DirectIntent = Literal["greeting", "thanks", "agent_identity", "model_identity"]

_GREETINGS = {
    "en": "Hi! How can I help?",
    "de": "Hallo! Wie kann ich dir helfen?",
    "es": "¡Hola! ¿En qué puedo ayudarte?",
}
_THANKS = {"en": "You're welcome!", "de": "Gern geschehen!", "es": "¡De nada!"}
_AGENT_REPLY = {"en": "I'm {name}, {role} in REALM Engine.", "de": "Ich bin {name} ({role} in REALM Engine).", "es": "Soy {name} ({role} en REALM Engine)."}
_MODEL_REPLY = {
    "en": "This chat is set to use {model} ({provider}).",
    "de": "Dieser Chat verwendet {model} ({provider}).",
    "es": "Este chat está configurado para usar {model} ({provider}).",
}
_NO_MODEL = {
    "en": "There’s no model available for {provider} in this chat. Choose one in the model picker.",
    "de": "Für {provider} ist in diesem Chat kein Modell verfügbar. Wähle eines in der Modellauswahl.",
    "es": "No hay ningún modelo de {provider} disponible en este chat. Elige uno en el selector de modelos.",
}
_PROVIDER_LABELS = {
    "builtin": "Built-in Private AI", "ollama": "Ollama", "custom": "Custom / Gateway",
    "openai": "OpenAI", "anthropic": "Anthropic", "gemini": "Gemini", "kimi": "Kimi",
    "deepseek": "DeepSeek", "xai": "xAI", "mistral": "Mistral",
}

_MODEL_QUESTION = re.compile(
    r"(?:(?:which|what) (?:underlying )?(?:(?:ai|language) )?(?:model|llm)"
    r"(?: (?:are you(?: currently| actually)?(?: using| running(?: on)?| on)?(?: right now)?|do you use|powers you|is this(?: chat using)?))?"
    r"|what(?: is|'s) (?:your|the) (?:underlying )?(?:model|llm)(?: name)?"
    r"|welches (?:ki-?)?modell(?: (?:nutzt|verwendest|benutzt) du(?: gerade)?)?"
    r"|qué modelo(?: (?:estás usando|usas|utilizas))?)"
)


def direct_intent(text: str, format_id: str | None = None, *, instructed: bool = False) -> DirectIntent | None:
    """Recognize complete conversational turns with answers the app already knows."""
    if format_id or instructed:
        return None
    normalized = " ".join(text.casefold().replace("’", "'").split()).strip("¡¿.!? ")
    if _MODEL_QUESTION.fullmatch(normalized.removesuffix(", please").removesuffix(" please")):
        return "model_identity"
    if normalized in {"hi", "hello", "hey", "hiya", "hallo", "hola", "moin", "guten morgen", "guten tag", "good morning", "buenos días"}:
        return "greeting"
    if normalized in {"thanks", "thank you", "thanks a lot", "danke", "vielen dank", "gracias", "muchas gracias"}:
        return "thanks"
    if normalized in {"who are you", "what's your name", "what is your name", "wer bist du", "wie heißt du", "quién eres", "cómo te llamas"}:
        return "agent_identity"
    return None


def direct_reply(intent: DirectIntent, cfg: WorkspaceConfig, name: str, role: str, provider: str, model: str) -> str:
    """Answer using application state instead of generated model self-identification."""
    language = cfg.language
    if intent == "greeting":
        return _GREETINGS[language]
    if intent == "thanks":
        return _THANKS[language]
    if intent == "agent_identity":
        return _AGENT_REPLY[language].format(name=name, role=role)
    if provider == "builtin":
        installed = local_ai_paths.list_installed_builtin_models()
        state = local_ai_paths.load_local_ai_state()
        model = local_ai_paths.select_builtin_model(model, state, installed)
        if model:
            model = preset_meta(MODEL_BY_ID[model])[0]
    elif provider == "custom":
        _, model = resolve_custom_settings(explicit_model=model)
    label = _PROVIDER_LABELS.get(provider, provider)
    if not model:
        return _NO_MODEL[language].format(provider=label)
    return _MODEL_REPLY[language].format(model=model, provider=label)
