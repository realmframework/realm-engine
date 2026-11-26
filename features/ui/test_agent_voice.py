"""Regression tests for local, owner-controlled agent speech settings."""

import json
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from features.ui import audio_routes
from features.ui.agent_voice_script import AGENT_VOICE_SCRIPT
from features.ui.power_script import POWER_SCRIPT
from features.ui.voice_control_script import VOICE_CONTROL_SCRIPT

_SAGA = {"model": "phonon:latest", "voice": "Zoey (US Female)"}
_LISBETH = {"model": "phonon:40m-de", "voice": "Lotte (DE Female)"}


def test_agent_voices_persist_and_can_return_to_global(area_client: TestClient, tmp_path: Path) -> None:
    assert area_client.get("/api/agents").json()["speech_profiles"] == {}
    original = area_client.get("/api/workspace").json()["config"]
    for agent, profile in (("saga", _SAGA), ("lisbeth", _LISBETH)):
        response = area_client.put(f"/api/agents/{agent}/speech", json=profile)
        assert response.status_code == 200
        assert response.json() == {"profile": profile}
    saved = {"saga": _SAGA, "lisbeth": _LISBETH}
    assert area_client.get("/api/agents").json()["speech_profiles"] == saved
    assert json.loads((tmp_path / "agent_voice.json").read_text(encoding="utf-8")) == saved
    assert area_client.put("/api/agents/missing/speech", json=_SAGA).status_code == 404
    assert area_client.put("/api/agents/saga/speech", json={**_SAGA, "api_key": "synthetic"}).status_code == 422
    assert area_client.delete("/api/agents/saga/speech").json() == {"profile": None}
    assert area_client.get("/api/agents").json()["speech_profiles"] == {"lisbeth": _LISBETH}
    assert area_client.get("/api/workspace").json()["config"] == original


def test_voice_preferences_are_independent_of_persona_imports_and_deleted_agents(area_client: TestClient) -> None:
    raw = "---\nid: tester\nname: Tester\ntts_model: openai:tts-1\ntts_voice: nova\n---\nTest profile"
    addon = area_client.post("/api/agents", json={"name": "Tester", "raw_markdown": raw})
    assert addon.status_code == 200 and addon.json()["speech_profiles"] == {}
    assert area_client.put("/api/agents/tester/speech", json=_SAGA).status_code == 200
    removed = area_client.delete("/api/agents/tester")
    assert removed.status_code == 200 and removed.json()["speech_profiles"] == {}


def test_agent_cloud_voice_follows_strict_local_lock(area_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    cloud = {"model": "openai:tts-1", "voice": "nova"}
    route = "/api/agents/saga/speech"

    def forbidden(*_args: object, **_kwargs: object) -> None:
        pytest.fail("Locked voice must not dispatch an external request")

    assert area_client.put(route, json=cloud).status_code == 403
    assert area_client.post("/api/workspace", json={"strict_local_only": False}).status_code == 200
    assert area_client.put(route, json=cloud).status_code == 200
    assert area_client.post("/api/workspace", json={"strict_local_only": True}).status_code == 200
    monkeypatch.setattr(audio_routes.httpx, "post", forbidden)
    payload = {**cloud, "text": "Test reply", "exact_voice": True, "api_key": "synthetic"}
    assert area_client.post("/api/audio/speak", json=payload).status_code == 403
    assert area_client.get("/api/agents").json()["speech_profiles"]["saga"] == cloud
    assert area_client.delete(route).status_code == 200


def test_exact_voice_never_substitutes_a_default(area_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    voices = []

    def local_speech(_method: str, _url: str, _timeout: float, payload: dict[str, object]) -> httpx.Response:
        voices.append(payload["voice"])
        return httpx.Response(200, content=b"wave") if payload["voice"] == "default" else httpx.Response(400)

    monkeypatch.setattr(audio_routes, "_local_req", local_speech)
    payload = {**_SAGA, "text": "Test reply"}
    assert area_client.post("/api/audio/speak", json={**payload, "exact_voice": True}).status_code == 400
    assert voices == ["Zoey"]
    assert area_client.post("/api/audio/speak", json=payload).content == b"wave"
    assert voices == ["Zoey", "Zoey", "default"]

    route = "/api/agents/saga/speech"
    assert area_client.put(route, json=_SAGA).status_code == 200
    reply = {**payload, "reply_agent_id": "saga"}
    assert area_client.post("/api/audio/speak", json=reply).status_code == 409
    assert area_client.post("/api/audio/speak", json={**reply, "exact_voice": True}).status_code == 400
    assert area_client.delete(route).status_code == 200
    assert area_client.post("/api/audio/speak", json={**reply, "exact_voice": True}).status_code == 409
    assert voices == ["Zoey", "Zoey", "default", "Zoey"]


def test_voice_loop_resolves_the_reply_author(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Requires Node.js for the voice playback callbacks.")
    callbacks = r"""
const assert = require("node:assert/strict");
const choices = { "tts-model": "phonon:latest", "tts-voice": "default" };
const document = { getElementById: id => ({ value: choices[id] }) };
let liveVoiceOpen = true, liveVoiceTarget = "main", liveVoiceSpeakerMuted = false;
let areaVersion = 0, speechOp = 0, activeAudio, activeAudioUrl, phononAvailable = true;
let currentTurns = [], played = 0, locked = false, requests = [], pending;
const localOnly = () => locked, cloudSpeech = model => model.startsWith("openai");
const hasSavedKey = () => true, getTtsApiKey = () => "global-key";
const stopActiveAudio = () => ++speechOp, setLiveVoiceState = () => {};
const t = key => key;
class Audio {
  async play() { played++; }
}
const audio = { ok: true, blob: async () => new Blob(["sample"]) };
async function areaFetch(_path, options) {
  requests.push(JSON.parse(options.body));
  return pending || audio;
}
async function run() {
  agentSpeechProfiles = new Map([
    ["saga", { model: "phonon:latest", voice: "Zoey" }],
    ["lisbeth", { model: "openai:tts-1", voice: "nova" }],
  ]);
  currentTurns = [{ agent_id: "saga", tutor: { answer: "Main reply" } }];
  handleVoiceLoopAfterAnswer();
  assert.deepEqual(requests.at(-1), {
    text: "Main reply", model: "phonon:latest", voice: "Zoey",
    exact_voice: true, language: "en", reply_agent_id: "saga",
  });
  liveVoiceTarget = "copilot";
  handleCopilotVoiceLoopAfterAnswer("Copilot reply", "lisbeth");
  assert.equal(requests.at(-1).voice, "nova");
  assert.equal(requests.at(-1).api_key, undefined);
  await speakVoiceReply("Inherited reply", null, "blomkvist");
  assert.equal(requests.at(-1).api_key, "global-key");

  locked = true;
  let finished = false;
  await speakVoiceReply("Locked reply", () => { finished = true; }, "lisbeth");
  assert.equal(requests.length, 3);
  assert.equal(finished, true);
  let resume;
  pending = new Promise(resolve => { resume = resolve; });
  const oldReply = speakVoiceReply("Cancelled reply", null, "saga");
  const beforeCancel = played;
  stopActiveAudio();
  resume(audio);
  await oldReply;
  assert.equal(played, beforeCancel);
}
run().catch(error => { console.error(error); process.exitCode = 1; });
"""
    script = tmp_path / "agent-voice.cjs"
    script.write_text(AGENT_VOICE_SCRIPT + POWER_SCRIPT + VOICE_CONTROL_SCRIPT + callbacks, encoding="utf-8")
    result = subprocess.run([node, str(script)], text=True, capture_output=True, timeout=10, check=False)
    assert result.returncode == 0, result.stderr
