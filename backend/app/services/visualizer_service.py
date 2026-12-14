"""Orchestrates one visualizer run: validate -> analyse -> sandbox -> build trace."""

from __future__ import annotations

import logging
import threading

from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.trace import Limits, RawResult, TraceResponse
from app.services import trace_builder
from app.services.sandbox_runner import (
    SandboxFailureError, SandboxRun, SandboxRunner, SandboxUnavailableError, create_runner,
)
from app.services.source_analysis import analyze_source

log = logging.getLogger(__name__)

# Exit codes that mean "killed for using too much CPU time".
_CPU_KILL_CODES = {152, -24, -9}   # docker+init SIGXCPU, POSIX SIGXCPU, POSIX SIGKILL (hard rlimit)
_OOM_KILL_CODES = {137}            # docker OOM killer


class InputTooLargeError(ValueError):
    pass


class ServerBusyError(RuntimeError):
    pass


class VisualizerService:
    def __init__(self, settings: Settings, runner: SandboxRunner | None = None):
        self.settings = settings
        self._runner = runner
        self._runner_lock = threading.Lock()
        self._slots = threading.BoundedSemaphore(settings.max_concurrent_runs)

    # Created lazily so the API still starts (and /health can report the
    # problem) when the sandbox is misconfigured.
    @property
    def runner(self) -> SandboxRunner:
        with self._runner_lock:
            if self._runner is None:
                self._runner = create_runner(self.settings)
            return self._runner

    @property
    def limits(self) -> Limits:
        s = self.settings
        return Limits(max_steps=s.max_steps, timeout_seconds=s.timeout_seconds,
                      max_output_chars=s.max_output_chars, memory_mb=s.memory_mb)

    def trace(self, code: str, stdin: str = "") -> TraceResponse:
        code = code.replace("\r\n", "\n").replace("\r", "\n")
        stdin = stdin.replace("\r\n", "\n").replace("\r", "\n")
        if len(code) > self.settings.max_code_chars:
            raise InputTooLargeError(f"Code is longer than {self.settings.max_code_chars} characters.")
        if len(stdin) > self.settings.max_stdin_chars:
            raise InputTooLargeError(f"Input is longer than {self.settings.max_stdin_chars} characters.")

        try:
            analysis = analyze_source(code)
        except (SyntaxError, ValueError) as exc:
            return trace_builder.syntax_error_response(exc, self.limits)
        except (RecursionError, MemoryError):
            raise InputTooLargeError("The code is nested too deeply to analyse.")

        if not code.strip():
            # Nothing to run; no need to start a sandbox.
            raw = RawResult(protocol=1, status="ok", output="", steps=[])
            return trace_builder.build_response(raw, analysis, self.limits)

        if not self._slots.acquire(timeout=self.settings.queue_wait_seconds):
            raise ServerBusyError("Too many programs are running right now. Please try again in a moment.")
        try:
            run = self.runner.run(code, stdin)
        finally:
            self._slots.release()

        raw = self._interpret(run)
        return trace_builder.build_response(raw, analysis, self.limits)

    def _interpret(self, run: SandboxRun) -> RawResult:
        if run.payload is None:
            if run.output_overflow:
                return RawResult(protocol=1, status="trace_limit", steps=[])
            if run.timed_out or run.exit_code in _CPU_KILL_CODES:
                return RawResult(protocol=1, status="timeout", steps=[])
            if run.exit_code in _OOM_KILL_CODES:
                return RawResult(protocol=1, status="memory_limit", steps=[])
            log.error("sandbox returned no result (exit=%s): %s", run.exit_code, run.stderr_tail)
            raise SandboxFailureError("The code sandbox stopped without returning a result.")
        try:
            raw = RawResult.model_validate(run.payload)
        except ValidationError as exc:
            log.error("sandbox returned an invalid trace: %s", exc)
            raise SandboxFailureError("The code sandbox returned an invalid trace.") from exc
        if raw.protocol != 1:
            raise SandboxFailureError("Sandbox protocol mismatch; rebuild the sandbox image.")
        if raw.status == "tracer_error":
            log.error("tracer error: %s", raw.error)
            raise SandboxFailureError("The code sandbox could not process the request.")
        return raw

    def health(self) -> dict:
        try:
            ok, message = self.runner.check()
        except SandboxUnavailableError as exc:
            ok, message = False, str(exc)
        return {"sandbox_backend": self.settings.sandbox_backend, "sandbox_ready": ok, "detail": message}
