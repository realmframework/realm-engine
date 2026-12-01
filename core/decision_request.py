"""Build the request payload for each supported Decision Model provider."""

from typing import Any

from core.runtime import ollama_base_url


def build_request(provider: str, model: str, state: str, kind: str, instructions: str, options: list[str], api_key: str) -> tuple[str, dict[str, str], dict[str, Any]]:
    opts = [o.strip() for o in options if o.strip()] or (["low", "medium", "high"] if kind == "score" else ["yes", "no"])
    if provider == "openai":
        q: dict[str, Any] = {"type": "predicate" if kind == "yes_no" else kind, "instructions": instructions}
        if kind == "choice":
            q["choices"] = opts
        elif kind == "score":
            q["levels"] = opts
        return "https://api.openai.com/v1/decisions", {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, {"model": model, "input": state, "questions": {"result": q}}
    if provider == "gemini":
        q = {"type": "noul" if kind == "yes_no" else kind, "instructions": instructions}
        if kind == "choice":
            q["criteria"] = {o: o for o in opts}
        elif kind == "score":
            q["criteria"] = opts
        return "https://generativelanguage.googleapis.com/v1beta/decisions", {"x-goog-api-key": api_key, "Content-Type": "application/json"}, {"model": model, "input": state, "questions": {"result": q}}
    q_type = ("noul" if provider == "typesafe" else "yes_no") if kind == "yes_no" else kind
    q = {"type": q_type, "instructions": instructions}
    if kind == "choice":
        q["criteria"] = {o: o for o in opts}
    elif kind == "score":
        q["criteria"] = opts
    url = "https://api.typesafe.ai/v1/systemone" if provider == "typesafe" else f"{ollama_base_url()}/v1/systemone"
    hdrs = {"Content-Type": "application/json", **({"Authorization": f"Bearer {api_key}"} if provider == "typesafe" else {})}
    return url, hdrs, {"model": model, "state": state, "questions": {"result": q}}
