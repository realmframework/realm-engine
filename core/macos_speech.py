"""Fast native macOS on-device speech recognition via Apple Speech.framework (PyObjC)."""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Any

_SPEECH_FW = Path("/System/Library/Frameworks/Speech.framework")
_LOCALE_MAP = {"en": "en-US", "de": "de-DE", "es": "es-ES"}
_SPEECH_NS: dict[str, Any] | None = None
_LOAD_LOCK = threading.Lock()


def _has_usage_description() -> bool:
    if sys.platform != "darwin":
        return False
    try:
        import Foundation  # type: ignore[import-not-found]

        fnd: Any = Foundation
        bundle = fnd.NSBundle.mainBundle()
        info = bundle.infoDictionary() if bundle is not None else None
        return bool(info and info.get("NSSpeechRecognitionUsageDescription"))
    except Exception:
        return False


def is_available() -> bool:
    """Return True only inside a macOS app bundle declaring NSSpeechRecognitionUsageDescription."""
    return sys.platform == "darwin" and _SPEECH_FW.is_dir() and _has_usage_description()


def _load_speech() -> dict[str, Any] | None:
    global _SPEECH_NS
    if not is_available():
        return None
    if _SPEECH_NS is not None:
        return _SPEECH_NS
    with _LOAD_LOCK:
        if _SPEECH_NS is not None:
            return _SPEECH_NS
        try:
            import Foundation  # type: ignore[import-not-found]
            import objc  # type: ignore[import-not-found]

            fnd: Any = Foundation
            objc_mod: Any = objc
            ns: dict[str, Any] = {}
            objc_mod.loadBundle("Speech", bundle_path=str(_SPEECH_FW), module_globals=ns)
            objc_mod.registerMetaDataForSelector(
                b"SFSpeechRecognizer",
                b"requestAuthorization:",
                {"arguments": {2: {"callable_retained": True, "callable": {"retval": {"type": b"v"}, "arguments": {0: {"type": b"^v"}, 1: {"type": b"q"}}}}}},
            )
            objc_mod.registerMetaDataForSelector(
                b"SFSpeechRecognizer",
                b"recognitionTaskWithRequest:resultHandler:",
                {"arguments": {3: {"callable_retained": True, "callable": {"retval": {"type": b"v"}, "arguments": {0: {"type": b"^v"}, 1: {"type": b"@"}, 2: {"type": b"@"}}}}}},
            )
            ns["NSURL"] = fnd.NSURL
            ns["NSLocale"] = fnd.NSLocale
            _SPEECH_NS = ns
            return _SPEECH_NS
        except Exception:
            return None


def _ensure_authorized(recognizer_cls: Any, wait_seconds: float = 25.0) -> bool:
    status = int(recognizer_cls.authorizationStatus())
    if status == 3:
        return True
    if status != 0:
        return False
    ev, holder = threading.Event(), [0]

    def _on_auth(next_status: int) -> None:
        holder[0] = int(next_status)
        ev.set()

    recognizer_cls.requestAuthorization_(_on_auth)
    ev.wait(wait_seconds)
    return holder[0] == 3


def transcribe_file(audio_path: Path, language: str = "en", timeout: float = 14.0) -> str:
    """Transcribe a short audio file on-device via SFSpeechRecognizer; returns '' on any failure."""
    if not audio_path.is_file():
        return ""
    ns = _load_speech()
    if not ns:
        return ""
    try:
        rec_cls, req_cls = ns["SFSpeechRecognizer"], ns["SFSpeechURLRecognitionRequest"]
        if not _ensure_authorized(rec_cls):
            return ""
        lang_key = language.strip().lower()[:2]
        locale_id = _LOCALE_MAP.get(lang_key, language.strip() if "-" in language else "en-US")
        locale = ns["NSLocale"].alloc().initWithLocaleIdentifier_(locale_id)
        recognizer = rec_cls.alloc().initWithLocale_(locale)
        if recognizer is None or not recognizer.isAvailable():
            recognizer = rec_cls.alloc().init()
        if recognizer is None or not recognizer.isAvailable():
            return ""
        url = ns["NSURL"].fileURLWithPath_(str(audio_path.resolve()))
        req = req_cls.alloc().initWithURL_(url)
        req.setShouldReportPartialResults_(True)
        if not recognizer.supportsOnDeviceRecognition():
            return ""
        req.setRequiresOnDeviceRecognition_(True)
        done, best = threading.Event(), [""]

        def _on_result(result: Any, error: Any) -> None:
            if result is not None:
                bt = result.bestTranscription()
                if bt is not None:
                    txt = str(bt.formattedString() or "").strip()
                    if txt:
                        best[0] = txt
                if result.isFinal():
                    done.set()
            if error is not None:
                done.set()

        task = recognizer.recognitionTaskWithRequest_resultHandler_(req, _on_result)
        if not done.wait(max(2.0, float(timeout))) and task is not None:
            task.cancel()
        return best[0]
    except Exception:
        return ""
