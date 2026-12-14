"""Request/response models for the execution visualizer.

The full schema is documented in ``docs/EXECUTION_TRACE_SCHEMA.md``.
Bump ``SCHEMA_VERSION`` whenever a field changes meaning or is removed.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = "1.0"

ValueType = Literal[
    "none", "bool", "int", "float", "complex", "str", "bytes", "bytearray", "range",
    "list", "tuple", "set", "frozenset", "dict", "object", "alias",
    "function", "builtin_function", "method", "class", "module", "exception", "other",
]
EventType = Literal["line", "call", "return", "exception"]
Status = Literal[
    "ok", "syntax_error", "runtime_error", "timeout", "step_limit",
    "output_limit", "memory_limit", "trace_limit",
]
ChangeKind = Literal["created", "updated", "removed"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# ---------------------------------------------------------------------------
# Values
# ---------------------------------------------------------------------------
class Value(_Model):
    """A safely serialised Python value.

    ``repr`` is always present and is what the UI should show by default.
    Containers also carry their children so the UI can draw boxes/cells.
    """

    type: ValueType
    repr: str = Field(max_length=2000)
    ref: Optional[int] = Field(default=None, description="Per-step id of a container/object; aliases point to it")
    length: Optional[int] = None
    class_name: Optional[str] = Field(default=None, alias="class", max_length=200)
    items: Optional[list["Value"]] = None
    entries: Optional[list["DictEntry"]] = None
    attributes: Optional[list["Variable"]] = None
    truncated: Optional[bool] = None


class DictEntry(_Model):
    key: Value
    value: Value


class Variable(_Model):
    name: str = Field(max_length=500)
    value: Value


# ---------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------
class Frame(_Model):
    frame_id: int
    function: str = Field(description="'<module>' for the global frame, else the function's qualified name")
    line: int
    is_global: bool
    parameters: Optional[list[str]] = None
    variables: list[Variable]


class Change(_Model):
    frame_id: int
    name: str
    kind: ChangeKind
    before: Optional[Value] = None
    after: Optional[Value] = None


class ConditionInfo(_Model):
    source: str
    result: bool


class LoopInfo(_Model):
    kind: Literal["for", "while"]
    iteration: Optional[int] = Field(default=None, description="1-based iteration that is starting; null when the loop ends")
    continues: bool


class CallInfo(_Model):
    function: str
    arguments: list[Variable]
    resumed: bool = False


class ExceptionInfo(_Model):
    type: str
    message: str


class StepDetail(_Model):
    statement: Optional[str] = Field(default=None, description="AST statement kind of the line, e.g. 'assign', 'if', 'for'")
    condition: Optional[ConditionInfo] = None
    loop: Optional[LoopInfo] = None
    call: Optional[CallInfo] = None
    return_value: Optional[Value] = None
    exception: Optional[ExceptionInfo] = None
    unwinding: Optional[bool] = None
    generator: Optional[bool] = None


class Step(_Model):
    step: int = Field(description="1-based position in the trace")
    line: int = Field(description="Source line this step refers to (already executed for 'line' steps)")
    event: EventType
    frame_id: int
    function: str
    stack: list[Frame] = Field(description="User call stack, outermost (global) frame first")
    changes: list[Change]
    output_length: int = Field(description="Length of `output` produced so far, in UTF-16 code units (JS string length)")
    explanation: str
    detail: StepDetail


class TraceError(_Model):
    kind: Literal["syntax", "runtime", "limit"]
    type: str
    message: str
    line: Optional[int] = None
    column: Optional[int] = None
    step: Optional[int] = Field(default=None, description="Step at which the error happened, if it is in the trace")
    hint: Optional[str] = None


class Limits(_Model):
    max_steps: int
    timeout_seconds: float
    max_output_chars: int
    memory_mb: int


class TraceResponse(_Model):
    schema_version: str = SCHEMA_VERSION
    success: bool = Field(description="True when the program ran to completion (status == 'ok')")
    status: Status
    language: Literal["python"] = "python"
    python_version: Optional[str] = None
    total_steps: int
    truncated: bool = Field(description="True when execution was stopped early by a limit")
    output: str
    steps: list[Step]
    error: Optional[TraceError] = None
    limits: Limits


class TraceRequest(_Model):
    code: str = Field(description="Python source code to run")
    stdin: str = Field(default="", description="Text fed to input(), one value per line")


class ErrorResponse(_Model):
    code: str
    message: str


# ---------------------------------------------------------------------------
# Raw tracer output (untrusted, validated before use)
# ---------------------------------------------------------------------------
class RawStep(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: EventType
    line: int
    frame_id: int
    stack: list[Frame]
    out: int = Field(ge=0)
    next_line: Optional[int] = None
    return_value: Optional[Value] = None
    exception: Optional[ExceptionInfo] = None
    unwinding: Optional[bool] = None
    generator: Optional[bool] = None
    resumed: Optional[bool] = None


class RawError(BaseModel):
    model_config = ConfigDict(extra="ignore")
    type: str = Field(max_length=200)
    message: str = Field(default="", max_length=5000)
    line: Optional[int] = None
    column: Optional[int] = None


class RawResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    protocol: int
    status: Literal[
        "ok", "syntax_error", "runtime_error", "timeout", "step_limit",
        "output_limit", "memory_limit", "trace_limit", "tracer_error",
    ]
    error: Optional[RawError] = None
    output: str = ""
    python_version: Optional[str] = None
    steps: list[RawStep] = []


Value.model_rebuild()
DictEntry.model_rebuild()
Variable.model_rebuild()
