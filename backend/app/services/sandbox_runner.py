"""Runs the tracer in an isolated sandbox and returns its raw JSON result.

Two runners exist:

* ``DockerSandboxRunner`` (default, the only one fit for untrusted code):
  a fresh, throw-away container per run with no network, a read-only root
  file system, no Linux capabilities, a non-root user, and memory/CPU/PID
  limits. The host kills the container if it outlives its time budget.

* ``LocalSubprocessRunner`` (development only): runs the tracer as a plain
  child process. It has a timeout and, on Linux/macOS, rlimits, but it is
  NOT a security boundary. It refuses to start unless
  ``LOGICQUEST_ALLOW_UNSAFE_LOCAL_SANDBOX=1`` is set.

The tracer's output is treated as untrusted: it is read with a byte cap and
validated by ``trace_builder`` before anything reaches the client.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.config import Settings

log = logging.getLogger(__name__)


class SandboxError(Exception):
    """Base class for infrastructure problems (not the student's fault)."""


class SandboxUnavailableError(SandboxError):
    """The sandbox cannot be started (Docker missing, image missing, ...)."""


class SandboxFailureError(SandboxError):
    """The sandbox started but returned something unusable."""


@dataclass
class SandboxRun:
    payload: dict | None
    exit_code: int | None
    timed_out: bool
    output_overflow: bool
    duration_seconds: float
    stderr_tail: str = ""


@dataclass
class _ProcessResult:
    stdout: bytes
    stderr: bytes
    exit_code: int | None
    timed_out: bool
    overflow: bool
    duration: float


def _run_process(
    argv: list[str],
    input_bytes: bytes,
    hard_timeout: float,
    max_stdout_bytes: int,
    kill,
    *,
    env: dict | None = None,
    cwd: str | None = None,
) -> _ProcessResult:
    """Run ``argv`` with capped output and a hard wall-clock timeout."""
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    started = time.monotonic()
    proc = subprocess.Popen(  # noqa: S603 - argv is built by us, never a shell string
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        cwd=cwd,
        creationflags=creationflags,
    )
    stdout = bytearray()
    stderr = bytearray()
    overflow = threading.Event()

    def feed() -> None:
        try:
            proc.stdin.write(input_bytes)
        except OSError:
            pass
        finally:
            try:
                proc.stdin.close()
            except OSError:
                pass

    def drain(stream, sink: bytearray, cap: int, flag_overflow: bool) -> None:
        while True:
            chunk = stream.read(65536)
            if not chunk:
                return
            room = cap - len(sink)
            if room > 0:
                sink.extend(chunk[:room])
            if len(chunk) > room:
                if flag_overflow and not overflow.is_set():
                    overflow.set()
                    kill(proc)
                # keep reading (and discarding) so the child never blocks

    threads = [
        threading.Thread(target=feed, daemon=True),
        threading.Thread(target=drain, args=(proc.stdout, stdout, max_stdout_bytes, True), daemon=True),
        threading.Thread(target=drain, args=(proc.stderr, stderr, 16_384, False), daemon=True),
    ]
    for t in threads:
        t.start()
    timed_out = False
    try:
        proc.wait(timeout=hard_timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        kill(proc)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    for t in threads:
        t.join(timeout=5)
    return _ProcessResult(
        stdout=bytes(stdout),
        stderr=bytes(stderr),
        exit_code=proc.returncode,
        timed_out=timed_out,
        overflow=overflow.is_set(),
        duration=time.monotonic() - started,
    )


def _parse(stdout: bytes) -> dict | None:
    if not stdout:
        return None
    try:
        data = json.loads(stdout.decode("ascii"))
    except (UnicodeDecodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


class SandboxRunner(ABC):
    name = "abstract"

    def __init__(self, settings: Settings):
        self.settings = settings

    def build_request(self, code: str, stdin: str) -> bytes:
        body = {"code": code, "stdin": stdin, "limits": self.settings.tracer_limits()}
        return json.dumps(body, ensure_ascii=True).encode("ascii")

    @abstractmethod
    def run(self, code: str, stdin: str) -> SandboxRun: ...

    def check(self) -> tuple[bool, str]:
        """Cheap availability probe for /health."""
        return True, "ok"


# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------
def docker_run_command(settings: Settings, container_name: str) -> list[str]:
    """The exact ``docker run`` command used for every execution."""
    memory = f"{int(settings.memory_mb)}m"
    argv = [
        settings.docker_binary, "run",
        "--rm",                          # delete the container afterwards
        "-i",                            # request JSON arrives on stdin
        "--init",                        # tiny init as PID 1, so signals and rlimits behave normally
        "--name", container_name,
        "--network", "none",             # no network at all
        "--read-only",                   # read-only root file system
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m",
        "--memory", memory,
        "--memory-swap", memory,         # no swap on top of the memory limit
        "--cpus", str(settings.container_cpus),
        "--pids-limit", str(int(settings.container_pids)),
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "65534:65534",         # nobody:nogroup
        "--ulimit", "nofile=64:64",
        "--ulimit", "fsize=1048576:1048576",
        "--log-driver", "none",
        "--label", "logicquest.sandbox=1",
        "--env", "PYTHONDONTWRITEBYTECODE=1",
        "--env", "PYTHONIOENCODING=utf-8",
    ]
    if settings.docker_runtime:
        argv += ["--runtime", settings.docker_runtime]
    argv.append(settings.sandbox_image)
    return argv


class DockerSandboxRunner(SandboxRunner):
    name = "docker"

    def _kill(self, container_name: str):
        def kill(proc) -> None:
            try:
                subprocess.run(  # noqa: S603
                    [self.settings.docker_binary, "kill", container_name],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
            try:
                proc.kill()
            except OSError:
                pass
        return kill

    def run(self, code: str, stdin: str) -> SandboxRun:
        name = "logicquest-run-" + uuid.uuid4().hex[:16]
        argv = docker_run_command(self.settings, name)
        hard_timeout = self.settings.timeout_seconds + self.settings.container_startup_grace_seconds
        try:
            result = _run_process(
                argv, self.build_request(code, stdin), hard_timeout,
                self.settings.max_sandbox_output_bytes, self._kill(name),
            )
        except FileNotFoundError as exc:
            raise SandboxUnavailableError(
                "Docker is not installed or not on PATH; the code sandbox cannot start."
            ) from exc
        stderr_tail = result.stderr.decode("utf-8", "replace")[-2000:]
        # 125: docker itself failed (daemon down, image missing, bad flag)
        # 126/127: the container command could not be run.
        if not result.timed_out and result.exit_code in (125, 126, 127) and not result.stdout:
            log.error("docker sandbox failed to start: %s", stderr_tail)
            raise SandboxUnavailableError("The code sandbox could not be started. " + stderr_tail.strip()[:300])
        return SandboxRun(
            payload=_parse(result.stdout),
            exit_code=result.exit_code,
            timed_out=result.timed_out,
            output_overflow=result.overflow,
            duration_seconds=result.duration,
            stderr_tail=stderr_tail,
        )

    def check(self) -> tuple[bool, str]:
        try:
            proc = subprocess.run(  # noqa: S603
                [self.settings.docker_binary, "image", "inspect", "--format", "{{.Id}}", self.settings.sandbox_image],
                capture_output=True, timeout=15,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, f"docker not reachable: {exc}"
        if proc.returncode != 0:
            return False, f"sandbox image '{self.settings.sandbox_image}' not found; build it first"
        return True, "ok"


# ---------------------------------------------------------------------------
# Local subprocess (development only)
# ---------------------------------------------------------------------------
class LocalSubprocessRunner(SandboxRunner):
    name = "local"

    def __init__(self, settings: Settings):
        super().__init__(settings)
        if not settings.allow_unsafe_local_sandbox:
            raise SandboxUnavailableError(
                "The local sandbox runs student code WITHOUT isolation. "
                "Set LOGICQUEST_ALLOW_UNSAFE_LOCAL_SANDBOX=1 to use it for development."
            )
        log.warning(
            "LOGICQUEST: using the LOCAL subprocess sandbox. Student code runs without "
            "isolation. Never use this mode for real users."
        )

    def _env(self) -> dict:
        env = {"PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        if os.name == "nt":  # Python needs these to start on Windows
            for key in ("SYSTEMROOT", "SystemRoot", "WINDIR"):
                if key in os.environ:
                    env[key] = os.environ[key]
        return env

    def run(self, code: str, stdin: str) -> SandboxRun:
        argv = [self.settings.local_python, "-I", "-S", "-B", self.settings.tracer_path]

        def kill(proc) -> None:
            try:
                proc.kill()
            except OSError:
                pass

        with tempfile.TemporaryDirectory(prefix="logicquest-") as workdir:
            try:
                result = _run_process(
                    argv, self.build_request(code, stdin), self.settings.timeout_seconds + 2.0,
                    self.settings.max_sandbox_output_bytes, kill, env=self._env(), cwd=workdir,
                )
            except FileNotFoundError as exc:
                raise SandboxUnavailableError(f"Python not found at {self.settings.local_python}") from exc
        return SandboxRun(
            payload=_parse(result.stdout),
            exit_code=result.exit_code,
            timed_out=result.timed_out,
            output_overflow=result.overflow,
            duration_seconds=result.duration,
            stderr_tail=result.stderr.decode("utf-8", "replace")[-2000:],
        )


def create_runner(settings: Settings) -> SandboxRunner:
    if settings.sandbox_backend == "docker":
        return DockerSandboxRunner(settings)
    if settings.sandbox_backend == "local":
        return LocalSubprocessRunner(settings)
    raise SandboxUnavailableError(f"Unknown sandbox backend '{settings.sandbox_backend}'")


__all__ = [
    "SandboxError", "SandboxUnavailableError", "SandboxFailureError", "SandboxRun",
    "SandboxRunner", "DockerSandboxRunner", "LocalSubprocessRunner",
    "create_runner", "docker_run_command",
]

if sys.version_info < (3, 10):  # pragma: no cover
    raise RuntimeError("LogicQuest backend requires Python 3.10+")
