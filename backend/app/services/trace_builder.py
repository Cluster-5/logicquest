"""Turns the tracer's raw events into the public execution trace.

Responsibilities:
* merge a ``return x`` line step into the return step that follows it,
* compute per-step variable changes (created / updated / removed),
* decide if/while condition results and loop iterations from where
  execution went next,
* attach explanations and convert output offsets to UTF-16 units so a
  JavaScript client can do ``output.slice(0, step.output_length)``.
"""

from __future__ import annotations

from app.schemas.trace import (
    CallInfo, Change, ConditionInfo, ExceptionInfo, Frame, Limits, LoopInfo, RawResult,
    RawStep, Step, StepDetail, TraceError, TraceResponse, Value, Variable,
)
from app.services import explanations
from app.services.source_analysis import LineInfo, SourceAnalysis

LIMIT_STATUSES = {"timeout", "step_limit", "output_limit", "memory_limit", "trace_limit"}


def clean_text(text: str) -> str:
    """Drop lone surrogates so the JSON response is valid UTF-8."""
    try:
        text.encode("utf-8")
        return text
    except UnicodeEncodeError:
        return text.encode("utf-8", "replace").decode("utf-8")


class _Utf16Offsets:
    """Maps Python character offsets in ``text`` to UTF-16 code-unit offsets."""

    def __init__(self, text: str):
        self.text = text
        self.last_chars = 0
        self.last_units = 0

    def units(self, chars: int) -> int:
        chars = max(0, min(chars, len(self.text)))
        if chars < self.last_chars:  # offsets only grow, but stay correct anyway
            self.last_chars = self.last_units = 0
        chunk = self.text[self.last_chars:chars]
        self.last_units += len(chunk) + sum(1 for ch in chunk if ord(ch) > 0xFFFF)
        self.last_chars = chars
        return self.last_units


def _comparable(value: Value):
    """Value without per-step ``ref`` numbers (they are not stable across steps)."""
    data = value.model_dump(by_alias=True, exclude_none=True)

    def strip(node):
        if isinstance(node, dict):
            return {k: strip(v) for k, v in node.items() if k != "ref"}
        if isinstance(node, list):
            return [strip(v) for v in node]
        return node

    return strip(data)


def _same(a: Value, b: Value) -> bool:
    if a.type != b.type or a.repr != b.repr:
        return False
    if not (a.truncated or b.truncated or len(a.repr) >= 190):
        return True
    return _comparable(a) == _comparable(b)


def _diff(previous: list[Frame] | None, current: list[Frame]) -> list[Change]:
    before_frames = {f.frame_id: {v.name: v.value for v in f.variables} for f in (previous or [])}
    changes: list[Change] = []
    for frame in current:
        before = before_frames.get(frame.frame_id)
        now = {v.name: v.value for v in frame.variables}
        if before is None:
            changes += [Change(frame_id=frame.frame_id, name=n, kind="created", after=v) for n, v in now.items()]
            continue
        for name, value in now.items():
            old = before.get(name)
            if old is None:
                changes.append(Change(frame_id=frame.frame_id, name=name, kind="created", after=value))
            elif not _same(old, value):
                changes.append(Change(frame_id=frame.frame_id, name=name, kind="updated", before=old, after=value))
        for name, old in before.items():
            if name not in now:
                changes.append(Change(frame_id=frame.frame_id, name=name, kind="removed", before=old))
    return changes


def _merge_return_lines(steps: list[RawStep], analysis: SourceAnalysis | None) -> list[RawStep]:
    """``return x`` would otherwise show as two steps (line, then return)."""
    merged = []
    for index, step in enumerate(steps):
        nxt = steps[index + 1] if index + 1 < len(steps) else None
        if (
            step.event == "line" and nxt is not None and nxt.event == "return"
            and nxt.frame_id == step.frame_id and nxt.line == step.line and not nxt.unwinding
            and analysis is not None
        ):
            info = analysis.get(step.line)
            if info is not None and (info.kind == "return" or info.contains_yield):
                continue
        merged.append(step)
    return merged


def _in(span: tuple[int, int] | None, line: int | None) -> bool:
    return span is not None and line is not None and span[0] <= line <= span[1]


class _LoopTracker:
    """Counts loop iterations per frame; forgets a loop once execution leaves it."""

    def __init__(self, analysis: SourceAnalysis | None):
        self.analysis = analysis
        self.counts: dict[int, dict[int, int]] = {}

    def visit(self, frame_id: int, line: int) -> None:
        loops = self.counts.get(frame_id)
        if not loops or self.analysis is None:
            return
        for header in list(loops):
            info = self.analysis.get(header)
            end = info.end_line if info and info.end_line else header
            if not header <= line <= end:
                del loops[header]

    def enter(self, frame_id: int, header: int) -> int:
        loops = self.counts.setdefault(frame_id, {})
        loops[header] = loops.get(header, 0) + 1
        return loops[header]

    def leave(self, frame_id: int, header: int) -> None:
        self.counts.get(frame_id, {}).pop(header, None)


def _line_detail(step: RawStep, info: LineInfo | None, loops: _LoopTracker) -> StepDetail:
    detail = StepDetail(statement=info.kind if info else None)
    if info is None or info.body is None:
        return detail
    one_liner = info.body[0] == info.line  # e.g. "while x: x -= 1" - can't tell from line events
    if one_liner:
        return detail
    nxt = step.next_line
    entered = _in(info.body, nxt)
    if info.kind in ("if", "while") and info.test:
        detail.condition = ConditionInfo(source=info.test, result=entered)
    if info.kind in ("while", "for"):
        if entered:
            detail.loop = LoopInfo(kind=info.kind, iteration=loops.enter(step.frame_id, info.line), continues=True)
        else:
            loops.leave(step.frame_id, info.line)
            detail.loop = LoopInfo(kind=info.kind, iteration=None, continues=False)
    return detail


def _frame_of(step: RawStep) -> Frame | None:
    for frame in reversed(step.stack):
        if frame.frame_id == step.frame_id:
            return frame
    return None


def build_steps(raw: RawResult, analysis: SourceAnalysis | None) -> list[Step]:
    output = clean_text(raw.output)
    offsets = _Utf16Offsets(output)
    loops = _LoopTracker(analysis)
    steps: list[Step] = []
    previous_stack: list[Frame] | None = None
    previous_out = 0
    last_exception: dict[int, str] = {}
    unwound_from: str | None = None

    for raw_step in _merge_return_lines(raw.steps, analysis):
        stack = raw_step.stack
        frame = _frame_of(raw_step)
        function = frame.function if frame else "<module>"
        info = analysis.get(raw_step.line) if analysis else None
        changes = _diff(previous_stack, stack)
        printed = output[previous_out:raw_step.out]
        loops.visit(raw_step.frame_id, raw_step.line)

        if raw_step.event == "line":
            detail = _line_detail(raw_step, info, loops)
            loop_values = ""
            if detail.loop and detail.loop.continues and info and info.target_names and frame:
                values = {v.name: v.value for v in frame.variables}
                loop_values = ", ".join(
                    "%s = %s" % (n, explanations.short(values[n])) for n in info.target_names if n in values
                )
            explanation = explanations.explain_line(raw_step.line, info, detail, changes, printed, loop_values)
            unwound_from = None
        elif raw_step.event == "call":
            params = set(frame.parameters or []) if frame else set()
            arguments = [Variable(name=v.name, value=v.value) for v in (frame.variables if frame else []) if v.name in params]
            detail = StepDetail(statement=info.kind if info else None,
                                call=CallInfo(function=function, arguments=arguments, resumed=bool(raw_step.resumed)))
            explanation = explanations.explain_call(function, detail, info)
            changes = [c for c in changes if c.frame_id != raw_step.frame_id] if raw_step.resumed else changes
            unwound_from = None
        elif raw_step.event == "return":
            detail = StepDetail(statement=info.kind if info else None, return_value=raw_step.return_value,
                                unwinding=raw_step.unwinding, generator=raw_step.generator)
            explanation = explanations.explain_return(function, detail, info, last_exception.get(raw_step.frame_id))
            unwound_from = function if raw_step.unwinding else None
        else:  # exception
            detail = StepDetail(statement=info.kind if info else None, exception=raw_step.exception)
            if raw_step.exception:
                last_exception[raw_step.frame_id] = raw_step.exception.type
            explanation = explanations.explain_exception(detail, raw_step.line, unwound_from)
            unwound_from = None

        steps.append(Step(
            step=len(steps) + 1,
            line=raw_step.line,
            event=raw_step.event,
            frame_id=raw_step.frame_id,
            function=function,
            stack=stack,
            changes=changes,
            output_length=offsets.units(raw_step.out),
            explanation=explanation,
            detail=detail,
        ))
        previous_stack = stack
        previous_out = raw_step.out
    return steps


def _hint(status: str, error_type: str | None, limits: Limits) -> str | None:
    if status in LIMIT_STATUSES:
        return explanations.LIMIT_HINTS[status].format(
            max_steps=limits.max_steps, timeout=limits.timeout_seconds,
            max_output=limits.max_output_chars, memory=limits.memory_mb,
        )
    return explanations.ERROR_HINTS.get(error_type or "")


def build_error(raw: RawResult, steps: list[Step], limits: Limits) -> TraceError | None:
    status = raw.status
    if status == "ok":
        return None
    raw_error = raw.error
    if status == "syntax_error":
        kind = "syntax"
    elif status in LIMIT_STATUSES:
        kind = "limit"
    else:
        kind = "runtime"
    error_type = raw_error.type if raw_error else {
        "timeout": "TimeLimitExceeded", "memory_limit": "MemoryError",
        "step_limit": "StepLimitExceeded", "output_limit": "OutputLimitExceeded",
        "trace_limit": "TraceTooLarge",
    }.get(status, "Error")
    message = clean_text(raw_error.message) if raw_error and raw_error.message else ""
    if not message and status in LIMIT_STATUSES:
        message = {
            "timeout": "The program took too long to run.",
            "memory_limit": "The program used too much memory.",
        }.get(status, "Execution was stopped early.")
    if not message and error_type == "MemoryError":
        message = "The program used too much memory."
    step_index = None
    if kind == "runtime":
        # The trace ends with the exception propagating outwards
        # (exception, unwinding return, exception, ...). Point at the
        # step where it was first raised.
        for step in reversed(steps):
            if step.event == "exception":
                step_index = step.step
            elif not (step.event == "return" and step.detail.unwinding):
                break
    elif kind == "limit" and steps:
        step_index = steps[-1].step
    line = raw_error.line if raw_error else None
    if line is None and step_index is not None:
        line = steps[step_index - 1].line
    return TraceError(
        kind=kind, type=error_type, message=message, line=line,
        column=raw_error.column if raw_error else None, step=step_index,
        hint=_hint(status, error_type, limits),
    )


def build_response(raw: RawResult, analysis: SourceAnalysis | None, limits: Limits) -> TraceResponse:
    steps = build_steps(raw, analysis)
    status = raw.status if raw.status != "tracer_error" else "runtime_error"
    return TraceResponse(
        success=status == "ok",
        status=status,
        python_version=raw.python_version,
        total_steps=len(steps),
        truncated=status in LIMIT_STATUSES,
        output=clean_text(raw.output),
        steps=steps,
        error=build_error(raw, steps, limits),
        limits=limits,
    )


def syntax_error_response(exc: Exception, limits: Limits) -> TraceResponse:
    """Response for code that does not parse (no sandbox run needed)."""
    if isinstance(exc, SyntaxError):
        error = TraceError(
            kind="syntax", type=type(exc).__name__, message=clean_text(str(exc.msg)),
            line=exc.lineno, column=exc.offset,
            hint=explanations.ERROR_HINTS.get(type(exc).__name__),
        )
    else:
        error = TraceError(kind="syntax", type=type(exc).__name__, message=clean_text(str(exc)))
    return TraceResponse(
        success=False, status="syntax_error", total_steps=0, truncated=False,
        output="", steps=[], error=error, limits=limits,
    )


__all__ = ["build_response", "build_steps", "build_error", "syntax_error_response", "clean_text", "ExceptionInfo"]
