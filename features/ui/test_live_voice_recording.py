"""Exercise real Live Voice recording callbacks with a synthetic microphone."""

import shutil
import subprocess
from pathlib import Path

import pytest

from features.ui.voice_control_script import VOICE_CONTROL_SCRIPT

VOICE_TEST = r"""
const assert = require("node:assert/strict");
let savedStates = [], submitted = [], tracksStopped = 0, rec, requests = 0;
let liveVoiceOpen = true, liveVoiceTarget = "main", liveVoiceMuted = false, areaVersion = 1, activeRecognition = null;
const prompt = { value: "" };
const window = {};
const document = { getElementById: id => id === "query" ? prompt : null };
const navigator = { mediaDevices: {
  getUserMedia: async () => ({ getTracks: () => [{ stop: () => { tracksStopped++; } }] }),
} };
class MediaRecorder {
  constructor() { this.mimeType = "audio/mp4"; rec = this; }
  start() { this.state = "recording"; }
  async finish() {
    this.state = "inactive";
    this.ondataavailable({data: new Blob([new Uint8Array(512)])});
    await this.onstop();
  }
}
function t(key) { return key; }
let userLine = "";
function setLiveVoiceUserLine(text) { userLine = text; }
function setLiveVoiceState(state, caption) { savedStates.push([state, caption]); }
function safeJson(response) { return response.json(); }
function submitQuery() { submitted.push(prompt.value); prompt.value = ""; }
const timers = new Map();
let timerId = 0, respond;
function setTimeout(callback, delay) { timers.set(++timerId, {callback, delay}); return timerId; }
function clearTimeout(id) { timers.delete(id); }
function areaFetch(path, options) {
  assert.equal(path, "/api/audio/transcribe");
  requests++;
  return respond(options.signal);
}
function result(text, ok = true) { return {ok, json: async () => ({text})}; }

async function run() {
  respond = async () => result("");
  await startLocalVoiceCapture("main");
  await rec.finish();
  assert.deepEqual(savedStates.at(-1), ["idle", "stt_empty"]);

  respond = async () => result("", false);
  await startLocalVoiceCapture("main");
  await rec.finish();
  assert.deepEqual(savedStates.at(-1), ["idle", "vc_stt_failed"]);

  respond = signal => new Promise((_resolve, reject) => signal.addEventListener("abort", reject, {once: true}));
  await startLocalVoiceCapture("main");
  const timedOut = rec.finish();
  const timeout = [...timers.values()].find(timer => timer.delay === 45000);
  timeout.callback();
  await timedOut;
  assert.deepEqual(savedStates.at(-1), ["idle", "vc_stt_timeout"]);

  let finishOld;
  respond = () => new Promise(resolve => { finishOld = resolve; });
  await startLocalVoiceCapture("main");
  const old = rec.finish();
  stopVoiceCapture(true);
  finishOld(result("obsolete"));
  await old;
  assert.deepEqual(submitted, []);

  for (const phrase of ["Hi", "Hello again"]) {
    respond = async () => result(phrase);
    await startLocalVoiceCapture("main");
    await rec.finish();
    assert.deepEqual(savedStates.at(-1), ["thinking", ""]);
    assert.equal(userLine, phrase);
  }
  assert.deepEqual(submitted, ["Hi", "Hello again"]);
  assert.equal(tracksStopped, 6);
  assert.equal(requests, 6);
  assert.equal(timers.size, 0);
}
run().catch(error => { console.error(error); process.exitCode = 1; });
"""


def test_live_voice_recovers_from_empty_failure_timeout_and_cancel(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Requires Node.js for the client callback regression.")
    script = tmp_path / "voice.cjs"
    script.write_text(VOICE_CONTROL_SCRIPT + VOICE_TEST, encoding="utf-8")
    proc = subprocess.run([node, str(script)], text=True, capture_output=True, timeout=10, check=False)
    assert proc.returncode == 0, proc.stderr
