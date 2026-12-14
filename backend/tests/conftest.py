"""Shared fixtures.

Most tests run the real tracer through the *local* runner (fast, no Docker
needed). Tests marked ``docker`` run against the real container sandbox and
need ``LOGICQUEST_TEST_DOCKER=1`` plus the built image.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import Settings  # noqa: E402
from app.services.visualizer_service import VisualizerService  # noqa: E402

DOCKER_ENABLED = os.environ.get("LOGICQUEST_TEST_DOCKER") == "1"


def make_settings(**overrides) -> Settings:
    base = dict(
        sandbox_backend="local",
        allow_unsafe_local_sandbox=True,
        local_python=os.environ.get("LOGICQUEST_TEST_PYTHON", sys.executable),
        timeout_seconds=3.0,
        max_steps=500,
        max_output_chars=2_000,
        max_concurrent_runs=2,
    )
    base.update(overrides)
    return Settings(**base)


@pytest.fixture(scope="session")
def service() -> VisualizerService:
    return VisualizerService(make_settings())


@pytest.fixture(scope="session")
def trace(service):
    def run(code: str, stdin: str = ""):
        return service.trace(code, stdin)
    return run


@pytest.fixture(scope="session")
def docker_settings() -> Settings:
    if not DOCKER_ENABLED:
        pytest.skip("set LOGICQUEST_TEST_DOCKER=1 to run Docker sandbox tests")
    return Settings(sandbox_backend="docker", timeout_seconds=3.0, max_steps=500,
                    sandbox_image=os.environ.get("LOGICQUEST_SANDBOX_IMAGE", "logicquest-python-sandbox:latest"))


def var(step, name, frame_index=-1):
    """repr of a variable in a frame of a step (top frame by default)."""
    for v in step.stack[frame_index].variables:
        if v.name == name:
            return v.value.repr
    raise KeyError(name)


def names(step, frame_index=-1):
    return [v.name for v in step.stack[frame_index].variables]
