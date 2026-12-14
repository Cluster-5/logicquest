"""Runtime configuration, read from environment variables.

All variables use the ``LOGICQUEST_`` prefix, e.g. ``LOGICQUEST_SANDBOX_BACKEND``.
Plain ``os.environ`` is used on purpose so the backend needs no extra
settings library.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_TRACER_PATH = BACKEND_DIR / "sandbox" / "tracer.py"


def _env(name: str, default: str) -> str:
    return os.environ.get("LOGICQUEST_" + name, default)


def _env_int(name: str, default: int) -> int:
    return int(_env(name, str(default)))


def _env_float(name: str, default: float) -> float:
    return float(_env(name, str(default)))


def _env_bool(name: str, default: bool) -> bool:
    return _env(name, "1" if default else "0").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # --- sandbox selection -------------------------------------------------
    # "docker" (default, required for real users) or "local" (development
    # only; runs the tracer as a plain subprocess with NO isolation).
    sandbox_backend: str = "docker"
    allow_unsafe_local_sandbox: bool = False

    # --- docker sandbox ----------------------------------------------------
    docker_binary: str = "docker"
    sandbox_image: str = "logicquest-python-sandbox:latest"
    docker_runtime: str = ""          # e.g. "runsc" for gVisor
    container_cpus: float = 0.5
    container_pids: int = 32
    container_startup_grace_seconds: float = 5.0

    # --- local (dev only) sandbox ------------------------------------------
    local_python: str = sys.executable
    tracer_path: str = str(DEFAULT_TRACER_PATH)

    # --- request limits ----------------------------------------------------
    max_code_chars: int = 20_000
    max_stdin_chars: int = 10_000

    # --- execution limits (sent to the tracer) ------------------------------
    max_steps: int = 2_000
    timeout_seconds: float = 5.0
    memory_mb: int = 256
    max_output_chars: int = 20_000
    max_trace_chars: int = 8_000_000
    max_value_depth: int = 4
    max_collection_items: int = 50
    max_string_chars: int = 200

    # --- server --------------------------------------------------------------
    max_concurrent_runs: int = 4
    queue_wait_seconds: float = 10.0
    cors_origins: tuple[str, ...] = field(default=("http://localhost:3000",))

    @property
    def max_sandbox_output_bytes(self) -> int:
        # The tracer emits ASCII JSON; leave headroom for the envelope.
        return self.max_trace_chars + 6 * self.max_output_chars + 1_000_000

    def tracer_limits(self) -> dict:
        return {
            "max_steps": self.max_steps,
            "timeout_seconds": self.timeout_seconds,
            # A CPU-bound program cannot use more CPU than this; with a CPU
            # share below 1 the wall-clock time is longer, so scale down.
            "cpu_seconds": max(1.0, self.timeout_seconds * min(1.0, self.container_cpus)),
            "memory_mb": self.memory_mb,
            "max_output_chars": self.max_output_chars,
            "max_trace_chars": self.max_trace_chars,
            "max_depth": self.max_value_depth,
            "max_items": self.max_collection_items,
            "max_str": self.max_string_chars,
            "max_repr": 200,
        }

    @classmethod
    def from_env(cls) -> "Settings":
        origins = tuple(
            o.strip() for o in _env("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()
        )
        return cls(
            sandbox_backend=_env("SANDBOX_BACKEND", "docker").strip().lower(),
            allow_unsafe_local_sandbox=_env_bool("ALLOW_UNSAFE_LOCAL_SANDBOX", False),
            docker_binary=_env("DOCKER_BINARY", "docker"),
            sandbox_image=_env("SANDBOX_IMAGE", "logicquest-python-sandbox:latest"),
            docker_runtime=_env("DOCKER_RUNTIME", ""),
            container_cpus=_env_float("CONTAINER_CPUS", 0.5),
            container_pids=_env_int("CONTAINER_PIDS", 32),
            container_startup_grace_seconds=_env_float("CONTAINER_STARTUP_GRACE_SECONDS", 5.0),
            local_python=_env("LOCAL_PYTHON", sys.executable),
            tracer_path=_env("TRACER_PATH", str(DEFAULT_TRACER_PATH)),
            max_code_chars=_env_int("MAX_CODE_CHARS", 20_000),
            max_stdin_chars=_env_int("MAX_STDIN_CHARS", 10_000),
            max_steps=_env_int("MAX_STEPS", 2_000),
            timeout_seconds=_env_float("TIMEOUT_SECONDS", 5.0),
            memory_mb=_env_int("MEMORY_MB", 256),
            max_output_chars=_env_int("MAX_OUTPUT_CHARS", 20_000),
            max_trace_chars=_env_int("MAX_TRACE_CHARS", 8_000_000),
            max_concurrent_runs=_env_int("MAX_CONCURRENT_RUNS", 4),
            queue_wait_seconds=_env_float("QUEUE_WAIT_SECONDS", 10.0),
            cors_origins=origins,
        )
