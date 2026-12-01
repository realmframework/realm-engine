"""Verify that a failed Windows process identity check closes the pipe and child."""

import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="Requires the Windows named-pipe API.")
def test_named_pipe_rejects_mismatched_client_and_cleans_up(monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform != "win32":
        return
    from features.browser_pilot import win_control_pipe

    children: dict[str, subprocess.Popen[bytes]] = {}

    def spawn(name: str) -> subprocess.Popen[bytes]:
        proc = subprocess.Popen([
            sys.executable, "-c", "import sys, time\nwith open(sys.argv[1], 'r+b', buffering=0):\n    time.sleep(15)", name,
        ])
        children[name] = proc
        return proc

    monkeypatch.setattr(win_control_pipe, "_client_pid", lambda _handle: 0)
    with pytest.raises(ConnectionError, match="pipe client is unexpected"):
        win_control_pipe.start(spawn)

    [(name, child)] = children.items()
    assert child.poll() is not None
    with pytest.raises(FileNotFoundError), open(name, "r+b", buffering=0):
        pytest.fail("The rejected Browser Pilot pipe still exists.")
