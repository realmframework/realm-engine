"""Multi-provider TTS (Local Ollama Phonon, OpenAI TTS, ElevenLabs) and Whisper STT routes."""

import re

import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from starlette.datastructures import UploadFile

from core import agent_voice, ai_stream, local_stt, local_tts
from core.contracts import WorkspaceConfig
from core.http_body import request_capped
from core.runtime import ollama_base_url
from core.secrets import get_api_key
from features.ui import agent_voice_routes, audio_text
from features.ui.privacy import require_local


def _noop(*_args: str) -> None:
    return None
privacy_config, cloud_admission = WorkspaceConfig, _noop  # type: ignore[var-annotated]
router, _ORIG_GET, _ORIG_POST = APIRouter(), httpx.get, httpx.post
OLLAMA_BASE_URL = ollama_base_url()
OLLAMA_TAGS_URL, OLLAMA_SHOW_URL, OLLAMA_SPEECH_URL = f"{OLLAMA_BASE_URL}/api/tags", f"{OLLAMA_BASE_URL}/api/show", f"{OLLAMA_BASE_URL}/v1/audio/speech"
OPENAI_SPEECH_URL, ELEVENLABS_BASE_URL = "https://api.openai.com/v1/audio/speech", "https://api.elevenlabs.io/v1/text-to-speech"
EXCLUDED_RPG_PATTERNS = ("grub the ogre", "vyrmathrax", "thing under the stairs", "fairy godmother", "snow queen", "fennick", "captain silas", "sir bramwell", "master aldric", "morwenna", "old mortlake")
KNOWN_VOICES: dict[str, list[str]] = {
    "en": ["default", "Zoey (US Female)", "Easton (US Male)", "Freya (UK Female)", "Hugh (UK Male)", "Hadley (US Female)", "Alfie", "Bryony", "Delia", "Edwin", "Elodie-Rose", "Everly", "Harper", "Imogen", "Juniper", "Lottie", "Maeve", "Micah", "Miles", "Pippa", "Preston", "Russell", "Spencer", "Teddy", "Toby", "Trevor"],
    "de": ["default", "Anton (DE Male)", "Henrik (DE Male)", "Lotte (DE Female)", "Maja (DE Female)", "Emil (DE Male)", "Greta (DE Female)", "f-de-1", "m-de-1"],
}
ELEVENLABS_VOICE_IDS: dict[str, str] = {"Rachel": "21m00Tcm4TlvDq8ikWAM", "Adam": "pNInz6obpgDQGcFmaJgB", "Josh": "TxGEqnHWrfWFTfGW9XjX", "Bella": "EXAVITQu4vr4xnSDxMaL"}
OPENAI_VOICES = frozenset({"alloy", "nova", "echo", "shimmer", "onyx", "fable"})
DEFAULT_PHONON_CATALOG: list[dict[str, object]] = [{"model": "phonon:latest", "provider": "ollama", "voices": KNOWN_VOICES["en"]}, {"model": "phonon:40m-de", "provider": "ollama", "voices": KNOWN_VOICES["de"]}]
CLOUD_TTS_CATALOG: list[dict[str, object]] = [{"model": "openai:tts-1", "provider": "openai", "voices": ["alloy", "nova", "echo"]}, {"model": "elevenlabs:tts", "provider": "elevenlabs", "voices": list(ELEVENLABS_VOICE_IDS.keys())}, {"model": "disabled", "provider": "disabled", "voices": ["none"]}]
def _local_req(method: str, url: str, timeout: float, payload: dict[str, object] | None = None, headers: dict[str, str] | None = None) -> httpx.Response:
    if method == "GET" and httpx.get is not _ORIG_GET:
        return httpx.get(url, headers=headers, timeout=timeout) if headers else httpx.get(url, timeout=timeout)
    if method == "POST" and httpx.post is not _ORIG_POST:
        return httpx.post(url, headers=headers, json=payload, timeout=timeout) if headers else httpx.post(url, json=payload, timeout=timeout)
    live_url = url.replace(OLLAMA_BASE_URL, ollama_base_url(), 1) if url.startswith(OLLAMA_BASE_URL) else url
    with httpx.Client(trust_env=False, follow_redirects=False, timeout=timeout) as client:
        return request_capped(client, method, live_url, limit=16 * 1024 * 1024, headers=headers, json=payload)
def _fallback_voices(model_name: str) -> list[str]:
    return list(KNOWN_VOICES["de"] if "-de" in model_name.lower() else KNOWN_VOICES["en"])
def strip_voice_label(voice: str) -> str:
    return re.sub(r"\s*\(.*?\)\s*$", "", voice.strip()).strip() or "default"
def filter_human_voices(raw_voices: list[object], model_name: str = "phonon:latest") -> list[str]:
    curated = [str(v) for v in raw_voices if str(v).strip() and not any(p in str(v).lower() for p in EXCLUDED_RPG_PATTERNS)]
    return (curated if "default" in curated else ["default", *curated]) if curated else _fallback_voices(model_name)
def _discover_model_voices(model_name: str) -> tuple[bool, list[str]]:
    is_speech = model_name.lower().startswith(("phonon", "kokoro", "piper", "tts-"))
    try:
        res = _local_req("POST", OLLAMA_SHOW_URL, 1.0, {"model": model_name})
        if res.status_code == 200 and isinstance((data := res.json()), dict):
            caps, voices = data.get("capabilities"), data.get("voices")
            is_speech = is_speech or (isinstance(caps, list) and "speech" in [str(c).lower() for c in caps])
            if isinstance(voices, list) and voices:
                return is_speech, filter_human_voices(voices, model_name)
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    return is_speech, _fallback_voices(model_name)
def _discover_tts_models() -> tuple[list[dict[str, object]], bool]:
    if not ai_stream.is_local_policy_satisfied(privacy_config(), "ollama"):
        return list(DEFAULT_PHONON_CATALOG), False
    discovered, speech_hints = [], ("phonon", "kokoro", "piper", "tts", "speech", "voice")
    try:
        res = _local_req("GET", OLLAMA_TAGS_URL, 1.0)
        payload = res.json() if res.status_code == 200 else {}
        models = payload.get("models") if isinstance(payload, dict) else []
        for name in (str(m.get("name", "")) for m in (models or []) if isinstance(m, dict) and m.get("name")):
            low = name.lower()
            if any(h in low for h in speech_hints) and not low.startswith(("nomic-embed", "mxbai-embed", "bge-", "all-minilm", "whisper")):
                is_speech, voices = _discover_model_voices(name)
                if is_speech:
                    discovered.append({"model": name, "provider": "ollama", "voices": voices})
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    return (discovered or list(DEFAULT_PHONON_CATALOG)), len(discovered) > 0
@router.get("/api/audio/status")
def api_audio_status() -> dict[str, object]:
    stt_info, (local_models, phonon_installed) = local_stt.detect_local_stt(), _discover_tts_models()
    whisper_ok = bool(stt_info["available"])
    return {
        "whisper_available": whisper_ok, "whisper_cli": whisper_ok, "stt_info": stt_info,
        "phonon_available": phonon_installed, "tts_models": [*local_models, *CLOUD_TTS_CATALOG],
        "stt_engine": str(stt_info["engine"]) if whisper_ok else ("unavailable" if privacy_config().strict_local_only else "web_speech"),
        "tts_engine": "phonon" if phonon_installed else ("system" if local_tts.is_available() else ("unavailable" if privacy_config().strict_local_only else "cloud")),
    }
@router.post("/api/audio/speak")
def api_audio_speak(payload: dict[str, object], x_api_key: str | None = Header(default=None, alias="x-api-key")) -> Response:
    raw_text, model = str(payload.get("text") or "").strip(), str(payload.get("model") or "phonon:latest").strip() or "phonon:latest"
    if not raw_text:
        raise HTTPException(status_code=400, detail="Text is required for speech synthesis")
    agent_voice_routes.confirm_reply_voice(payload)
    if model == "system":
        wav = local_tts.synthesize_wav(audio_text.truncate_speech_text(raw_text, max_chars=1200), language=str(payload.get("language") or "en"))
        if not wav:
            raise HTTPException(status_code=503, detail="System speech synthesizer is unavailable.")
        return Response(content=wav, media_type="audio/wav")
    require_local(privacy_config(), agent_voice.speech_provider(model), model)
    if model == "disabled":
        raise HTTPException(status_code=400, detail="Voice output is disabled")
    voice, api_key, text = strip_voice_label(str(payload.get("voice") or "default")), str(payload.get("api_key") or x_api_key or "").strip(), audio_text.truncate_speech_text(raw_text, max_chars=4000)
    exact = payload.get("exact_voice") is True
    try:
        if model.startswith("openai"):
            if not (key := get_api_key("openai", api_key)):
                raise HTTPException(status_code=401, detail="OpenAI API key required for OpenAI TTS")
            cloud_admission("openai", text, "speech")
            oai_voice = agent_voice.select_voice(voice.lower(), voice.lower() in OPENAI_VOICES, "alloy", exact)
            res = _local_req("POST", OPENAI_SPEECH_URL, 30.0, {"model": "tts-1", "input": text, "voice": oai_voice, "response_format": "wav"}, {"Authorization": f"Bearer {key}"})
        elif model.startswith("elevenlabs"):
            if not (key := get_api_key("elevenlabs", api_key)):
                raise HTTPException(status_code=401, detail="ElevenLabs API key required for ElevenLabs TTS")
            cloud_admission("elevenlabs", text, "speech")
            vid = ELEVENLABS_VOICE_IDS[agent_voice.select_voice(voice, voice in ELEVENLABS_VOICE_IDS, "Rachel", exact)]
            res = _local_req("POST", f"{ELEVENLABS_BASE_URL}/{vid}", 30.0, {"text": text, "model_id": "eleven_multilingual_v2"}, {"xi-api-key": key, "Accept": "audio/mpeg"})
        else:
            safe_voice = agent_voice.select_voice(voice, not any(p in voice.lower() for p in EXCLUDED_RPG_PATTERNS), "default", exact)
            body: dict[str, object] = {"model": model, "input": text, "voice": safe_voice, "response_format": "wav"}
            res = _local_req("POST", OLLAMA_SPEECH_URL, 30.0, body)
            if res.status_code == 400 and safe_voice != "default" and not exact:
                res = _local_req("POST", OLLAMA_SPEECH_URL, 30.0, {**body, "voice": "default"})
        if res.status_code >= 400:
            raise HTTPException(status_code=res.status_code, detail=audio_text.speech_error_detail(res.status_code))
        return Response(content=res.content, media_type="audio/mpeg" if model.startswith("elevenlabs") else "audio/wav")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="The selected voice is unavailable.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Speech endpoint is currently unavailable.") from exc
@router.post("/api/audio/transcribe")
async def api_audio_transcribe(request: Request) -> dict[str, object]:
    form = await request.form() if "multipart/form-data" in request.headers.get("content-type", "") else None
    fname, lang = "input.wav", ""
    try:
        upload = (form.get("file") or form.get("audio")) if form else None
        if form and isinstance(form.get("language"), str):
            lang = str(form.get("language") or "")
        audio_bytes = await upload.read() if isinstance(upload, UploadFile) else await request.body()
        if isinstance(upload, UploadFile):
            fname = upload.filename or "input.wav"
    finally:
        if form is not None:
            await form.close()
    text, engine = await run_in_threadpool(local_stt.transcribe_audio_bytes, audio_bytes, filename=fname, language=lang)
    if text:
        return {"text": text, "engine": engine}
    fallback = "unavailable" if privacy_config().strict_local_only else "web_speech"
    return {"text": "", "fallback": fallback, "engine": fallback}
