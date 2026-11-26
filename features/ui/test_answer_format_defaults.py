"""Exercise saved answer format precedence through the chat and Copilot routes."""

from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_main_chat_and_copilot_resolve_answer_formats(
    area_client: TestClient, monkeypatch: pytest.MonkeyPatch,
) -> None:
    main_instructions: list[str] = []

    async def tutor(*_args: object, format_instruction: str = "", free_chat: bool = False, **_kwargs: object) -> AsyncIterator[str]:
        assert free_chat
        main_instructions.append(format_instruction)
        yield "Sample answer."

    async def copilot(*_args: object, **_kwargs: object) -> AsyncIterator[dict[str, object]]:
        yield {"type": "token", "delta": "Sample answer."}

    monkeypatch.setattr(ui_app, "stream_tutor_events", tutor)
    monkeypatch.setattr(ui_app, "stream_messages_events", copilot)
    appearance = "/api/workspace/appearance"
    assert area_client.post(appearance, json={"default_answer_format": "adr"}).status_code == 200
    assert area_client.post(appearance, json={"default_answer_format": "unavailable"}).status_code == 400
    assert area_client.get("/api/workspace").json()["config"]["default_answer_format"] == "adr"
    client = TestClient(ui_app._build_local_app())
    for agent, override, expected, marker in (
        ("saga", None, "adr", "Architecture Decision Record"),
        ("lisbeth", None, "lisbeth_dossier", "Investigation Dossier"),
        ("lisbeth", "user_stories", "user_stories", "Agile User Stories"),
        ("lisbeth", "", "", ""),
    ):
        profile = {"agent_id": agent, "format_id": override, "provider": "ollama"}
        answer = client.post("/api/chats/format-defaults/turn/stream", json={**profile, "query": "Sample", "free_chat": True})
        assert answer.status_code == 200 and "event: done" in answer.text
        assert marker in main_instructions[-1] if marker else not main_instructions[-1]
        reply = client.post("/api/copilot/chat/stream", json={**profile, "messages": [{"role": "user", "content": "Sample"}]})
        assert reply.status_code == 200
        assert f'"format_id": "{expected}"' in reply.text
