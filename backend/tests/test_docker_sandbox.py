"""Tests against the real Docker sandbox.

Run with:  LOGICQUEST_TEST_DOCKER=1 pytest tests/test_docker_sandbox.py
(needs Docker running and the image built: see README).

The escape tests deliberately get around the tracer's import guard, then
check that the *container* still blocks network, file writes and root.
"""

from __future__ import annotations

import subprocess
import uuid

import pytest

from app.services.sandbox_runner import DockerSandboxRunner, docker_run_command
from app.services.visualizer_service import VisualizerService

pytestmark = pytest.mark.docker

# Reaches the os module without "import", bypassing the tracer's guard.
ESCAPE_PRELUDE = (
    "osmod = [c for c in ().__class__.__base__.__subclasses__() if c.__name__ == '_wrap_close'][0]"
    ".__init__.__globals__\n"
)


@pytest.fixture(scope="module")
def docker_service(docker_settings):
    runner = DockerSandboxRunner(docker_settings)
    ok, detail = runner.check()
    if not ok:
        pytest.skip(detail)
    return VisualizerService(docker_settings, runner)


def _raw_container(settings, script: str) -> subprocess.CompletedProcess:
    cmd = docker_run_command(settings, "lq-test-" + uuid.uuid4().hex[:8])
    image = cmd.pop()
    cmd += ["--entrypoint", "python", image, "-c", script]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60)


def test_trace_runs_in_container(docker_service):
    r = docker_service.trace("def add(a, b):\n    return a + b\nprint(add(2, 3))\n")
    assert r.success and r.output == "5\n" and r.python_version.startswith("3.")


def test_container_has_no_network(docker_settings):
    p = _raw_container(docker_settings, (
        "import socket\n"
        "try:\n"
        "    socket.create_connection(('1.1.1.1', 80), timeout=3); print('CONNECTED')\n"
        "except OSError as e:\n"
        "    print('BLOCKED', e)\n"
    ))
    assert "BLOCKED" in p.stdout and "CONNECTED" not in p.stdout


def test_container_root_fs_is_read_only_and_user_is_nobody(docker_settings):
    p = _raw_container(docker_settings, (
        "import os\n"
        "print('uid', os.getuid())\n"
        "try:\n"
        "    open('/opt/evil', 'w'); print('WROTE')\n"
        "except OSError as e:\n"
        "    print('READONLY', e.errno)\n"
    ))
    assert "uid 65534" in p.stdout and "READONLY" in p.stdout and "WROTE" not in p.stdout


def test_escape_attempt_still_contained(docker_service):
    code = ESCAPE_PRELUDE + (
        "try:\n"
        "    fd = osmod['open']('/opt/pwned', 0o101)\n"
        "    result = 'wrote file'\n"
        "except OSError as e:\n"
        "    result = 'blocked ' + str(e.errno)\n"
        "print(result)\n"
    )
    r = docker_service.trace(code)
    assert r.output.startswith("blocked")


def test_fork_bomb_is_contained(docker_service):
    code = ESCAPE_PRELUDE + (
        "pids = 0\n"
        "try:\n"
        "    for _ in range(200):\n"
        "        if osmod['fork']() == 0:\n"
        "            osmod['_exit'](0)\n"
        "        pids += 1\n"
        "except OSError:\n"
        "    pass\n"
        "print(pids < 200)\n"
    )
    r = docker_service.trace(code)
    assert r.output in ("True\n", "") or r.status != "ok"


def test_cpu_bound_c_call_is_killed(docker_service):
    r = docker_service.trace("x = sum(range(10 ** 12))\n")
    assert r.status == "timeout" and r.truncated


def test_memory_limit(docker_service):
    r = docker_service.trace("x = bytearray(1024 * 1024 * 1024)\n")
    assert r.status == "memory_limit"


def test_no_containers_left_behind(docker_service, docker_settings):
    docker_service.trace("while True:\n    pass\n")
    docker_service.trace("import time\ntime.sleep(60)\n")
    out = subprocess.run(
        [docker_settings.docker_binary, "ps", "-a", "--filter", "label=logicquest.sandbox=1", "-q"],
        capture_output=True, text=True, timeout=30,
    ).stdout.strip()
    assert out == ""
