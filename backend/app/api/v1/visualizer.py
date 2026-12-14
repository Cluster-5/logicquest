"""Visualizer endpoints.

POST /api/v1/visualizer/trace   run code in the sandbox, return the full trace
GET  /api/v1/visualizer/limits  limits and importable modules (for the UI)
"""

from __future__ import annotations

import ast
import functools
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.schemas.trace import ErrorResponse, TraceRequest, TraceResponse
from app.services.sandbox_runner import SandboxFailureError, SandboxUnavailableError
from app.services.visualizer_service import InputTooLargeError, ServerBusyError, VisualizerService

router = APIRouter(prefix="/visualizer", tags=["visualizer"])


def _service(request: Request) -> VisualizerService:
    return request.app.state.visualizer_service


def _error(status_code: int, code: str, message: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": code, "message": message}, headers=headers)


@router.post(
    "/trace",
    response_model=TraceResponse,
    summary="Run Python code and return its step-by-step execution trace",
    responses={
        413: {"model": ErrorResponse, "description": "Code or input too long"},
        502: {"model": ErrorResponse, "description": "Sandbox returned an unusable result"},
        503: {"model": ErrorResponse, "description": "Sandbox unavailable or server busy"},
    },
)
async def trace_code(body: TraceRequest, request: Request):
    """Program errors (syntax errors, exceptions, infinite loops) are normal
    results with HTTP 200 and a ``status`` field. Non-200 responses mean the
    request itself could not be processed.

    Fields whose value would be ``null`` are left out of the response, except
    the top-level ``error``.
    """
    service = _service(request)
    try:
        result = await run_in_threadpool(service.trace, body.code, body.stdin)
    except InputTooLargeError as exc:
        return _error(413, "input_too_large", str(exc))
    except ServerBusyError as exc:
        return _error(503, "server_busy", str(exc), headers={"Retry-After": "5"})
    except SandboxUnavailableError as exc:
        return _error(503, "sandbox_unavailable", str(exc))
    except SandboxFailureError as exc:
        return _error(502, "sandbox_failure", str(exc))
    content = result.model_dump(mode="json", by_alias=True, exclude_none=True)
    content.setdefault("error", None)
    return JSONResponse(content=content)


@functools.lru_cache(maxsize=4)
def allowed_modules(tracer_path: str) -> list[str]:
    """Read ALLOWED_MODULES from the tracer source without executing it."""
    tree = ast.parse(Path(tracer_path).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "ALLOWED_MODULES" for t in node.targets):
            call = node.value
            if isinstance(call, ast.Call) and call.args:
                return sorted(ast.literal_eval(call.args[0]))
    return []


@router.get("/limits", summary="Execution limits and importable modules")
async def limits(request: Request) -> dict:
    service = _service(request)
    settings = service.settings
    return {
        **service.limits.model_dump(),
        "max_code_chars": settings.max_code_chars,
        "max_stdin_chars": settings.max_stdin_chars,
        "allowed_modules": allowed_modules(settings.tracer_path),
        "interactive_input": False,
        "input_note": "input() reads from the 'stdin' text sent with the request, one value per line.",
    }
