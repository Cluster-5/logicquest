"""Unit tests for AST analysis, trace building and runner configuration."""

from __future__ import annotations

import sys

import pytest

from conftest import make_settings

from app.core.config import Settings
from app.schemas.trace import Limits, RawResult
from app.services import trace_builder
from app.services.sandbox_runner import (
    LocalSubprocessRunner, SandboxRun, SandboxUnavailableError, _run_process, create_runner, docker_run_command,
)
from app.services.source_analysis import analyze_source
from app.services.visualizer_service import InputTooLargeError, VisualizerService

LIMITS = Limits(max_steps=100, timeout_seconds=1, max_output_chars=100, memory_mb=64)


# --- AST analysis --------------------------------------------------------------
def test_analysis_kinds_and_ranges():
    src = (
        "x = 1\n"                 # 1
        "if x > 0:\n"             # 2
        "    y = 2\n"             # 3
        "elif x < 0:\n"           # 4
        "    y = 3\n"             # 5
        "for i, j in pairs:\n"    # 6
        "    print(i)\n"          # 7
        "def f(a, *b, c, **d):\n"  # 8
        "    return a\n"          # 9
        "while x:\n"              # 10
        "    x -= 1\n"            # 11
    )
    a = analyze_source(src)
    assert a.kind(1) == "assign"
    two = a.get(2)
    assert two.kind == "if" and two.test == "x > 0" and two.body == (3, 3)
    assert two.orelse == (4, 5) and two.orelse_is_elif
    assert a.get(4).is_elif and not two.is_elif
    six = a.get(6)
    assert six.kind == "for" and six.target_names == ("i", "j") and six.iter == "pairs" and six.end_line == 7
    assert a.get(7).call == "print"
    assert a.get(8).params == ("a", "*b", "c", "**d")
    assert a.kind(9) == "return" and a.get(9).value == "a"
    assert a.get(10).test == "x"


def test_analysis_one_line_compound_owns_the_line():
    a = analyze_source("if x: y = 1\n")
    assert a.kind(1) == "if" and a.get(1).statement_count == 2


def test_analysis_yield_detection():
    a = analyze_source("def g():\n    yield 1\n    x = yield\n    return 2\n")
    assert a.get(2).contains_yield and a.get(3).contains_yield and not a.get(4).contains_yield


def test_analysis_raises_on_bad_code():
    with pytest.raises(SyntaxError):
        analyze_source("def (:\n")


# --- trace builder (hand-made raw input) ---------------------------------------
def _frame(fid, variables, line=1, is_global=True, function="<module>"):
    return {"frame_id": fid, "function": function, "line": line, "is_global": is_global,
            "variables": [{"name": n, "value": {"type": "int", "repr": r}} for n, r in variables]}


def test_builder_merges_return_line_and_diffs():
    src = "def f():\n    return 5\nv = f()\n"
    g0 = _frame(0, [("f", "0")])
    raw = RawResult.model_validate({
        "protocol": 1, "status": "ok", "output": "", "steps": [
            {"event": "line", "line": 1, "frame_id": 0, "out": 0, "next_line": 3, "stack": [g0]},
            {"event": "call", "line": 1, "frame_id": 1, "out": 0,
             "stack": [g0, _frame(1, [], is_global=False, function="f") | {"parameters": []}]},
            {"event": "line", "line": 2, "frame_id": 1, "out": 0,
             "stack": [g0, _frame(1, [], line=2, is_global=False, function="f")]},
            {"event": "return", "line": 2, "frame_id": 1, "out": 0, "return_value": {"type": "int", "repr": "5"},
             "stack": [g0, _frame(1, [], line=2, is_global=False, function="f")]},
            {"event": "line", "line": 3, "frame_id": 0, "out": 0, "stack": [_frame(0, [("f", "0"), ("v", "5")], 3)]},
        ],
    })
    resp = trace_builder.build_response(raw, analyze_source(src), LIMITS)
    assert [s.event for s in resp.steps] == ["line", "call", "return", "line"]
    assert [s.step for s in resp.steps] == [1, 2, 3, 4]
    assert resp.steps[2].explanation == "f returns 5."
    last = resp.steps[3]
    assert [(c.name, c.kind) for c in last.changes] == [("v", "created")]


def test_builder_rejects_garbage_from_sandbox():
    with pytest.raises(Exception):
        RawResult.model_validate({"protocol": 1, "status": "ok", "steps": [{"event": "rm -rf"}]})


def test_builder_limit_error_has_hint():
    raw = RawResult(protocol=1, status="step_limit", output="", steps=[])
    resp = trace_builder.build_response(raw, analyze_source("x = 1\n"), LIMITS)
    assert resp.truncated and resp.error.kind == "limit" and "100 steps" in resp.error.hint


def test_clean_text_removes_lone_surrogates():
    assert trace_builder.clean_text("a\ud800b") == "a?b"


# --- runners --------------------------------------------------------------------
def test_docker_command_has_all_isolation_flags():
    settings = Settings(memory_mb=128, container_cpus=0.5, container_pids=16, docker_runtime="runsc")
    cmd = docker_run_command(settings, "box1")
    joined = " ".join(cmd)
    for flag in [
        "--rm", "--init", "--network none", "--read-only", "--memory 128m", "--memory-swap 128m",
        "--cpus 0.5", "--pids-limit 16", "--cap-drop ALL", "--security-opt no-new-privileges",
        "--user 65534:65534", "--runtime runsc", "--name box1",
    ]:
        assert flag in joined, flag
    assert "noexec" in joined and cmd[-1] == settings.sandbox_image
    assert "-v" not in cmd and "--volume" not in cmd and "--privileged" not in cmd


def test_local_runner_requires_explicit_opt_in():
    with pytest.raises(SandboxUnavailableError):
        LocalSubprocessRunner(Settings(sandbox_backend="local"))


def test_unknown_backend():
    with pytest.raises(SandboxUnavailableError):
        create_runner(Settings(sandbox_backend="nope"))


def test_process_output_is_capped():
    killed = []
    result = _run_process(
        [sys.executable, "-c", "import sys\nwhile True: sys.stdout.write('x' * 65536)"],
        b"", 10, 100_000, lambda proc: (killed.append(1), proc.kill()),
    )
    assert result.overflow and killed and len(result.stdout) == 100_000


def test_process_hard_timeout():
    result = _run_process([sys.executable, "-c", "import time; time.sleep(30)"], b"", 1, 1000, lambda p: p.kill())
    assert result.timed_out and result.duration < 10


# --- service ---------------------------------------------------------------------
def test_service_rejects_oversized_code():
    svc = VisualizerService(make_settings(max_code_chars=10))
    with pytest.raises(InputTooLargeError):
        svc.trace("x = 1\n" * 10)


def test_service_maps_killed_sandbox_to_limits():
    svc = VisualizerService(make_settings())
    assert svc._interpret(SandboxRun(None, 152, False, False, 1.0)).status == "timeout"
    assert svc._interpret(SandboxRun(None, None, True, False, 1.0)).status == "timeout"
    assert svc._interpret(SandboxRun(None, 137, False, False, 1.0)).status == "memory_limit"
    assert svc._interpret(SandboxRun(None, 0, False, True, 1.0)).status == "trace_limit"
