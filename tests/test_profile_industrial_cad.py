"""Exercise IC01 diagnostics without external geometry or installed Gmsh."""

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from tools.profile_industrial_cad import replay, samples

TRACE = """Timeout (0:00:01)!
Thread 0x11 (most recent call first):
  File "/private/runner/gmsh.py", line 100 in getClosestPoint
  File "/private/runner/cad_verification.py", line 95 in _surface
"""


def test_sample_paths():
    assert samples("no trace") == {}
    assert samples(TRACE * 2 + "Timeout (") == {"gmsh.py:100 getClosestPoint <- cad_verification.py:95 _surface": 2}


def test_reject_changed_geometry(tmp_path):
    path = tmp_path / "input.step"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="differs"):
        replay(path, {"sha256": "bad"}, 20, 1)


@pytest.mark.parametrize("event", ["timeout", "crash", "passed", "incomplete"])
def test_worker_outcomes(tmp_path, monkeypatch, event):
    path = tmp_path / "part.brep"
    path.write_bytes(b"fixture")
    record = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "stage": "timeout"}

    def simulate(command, **kwargs):
        i = command.index("--worker")
        assert command[i + 1] == str(path.resolve())
        assert kwargs["timeout"] == 20
        stage = "passed" if event == "passed" else "mesh"
        Path(command[i + 2]).write_text(json.dumps({"stage": stage}), encoding="utf-8")
        Path(command[i + 3]).write_text(TRACE, encoding="utf-8")
        if event == "timeout":
            raise subprocess.TimeoutExpired(command, 20)
        return subprocess.CompletedProcess(command, 1 if event == "crash" else 0)

    monkeypatch.setattr(subprocess, "run", simulate)
    result = replay(path, record, 20, 1)
    assert result["stage"] == ("worker_failure" if event == "crash" else event)
    assert result["original_stage"] == "timeout"
    assert result["stacks"] == samples(TRACE)
    if event != "passed":
        assert result["stopped_at"] == "mesh"
