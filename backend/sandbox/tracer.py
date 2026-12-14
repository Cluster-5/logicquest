"""LogicQuest sandbox tracer.

This script runs INSIDE the sandbox (a locked-down Docker container in
production). It must never be imported by the API server.

Protocol
--------
stdin  : one JSON object
         {"code": str, "stdin": str, "limits": {...}}
stdout : one JSON object (see ``Recorder.finish``), written to a private copy
         of file descriptor 1. The user's program never writes to it: its
         ``print`` output goes to an in-memory buffer, and fds 1/2 are pointed
         at /dev/null before the program starts.

How it works
------------
``sys.settrace`` gives us four events per traced frame: ``call``, ``line``
(fired *before* a line runs), ``return`` and ``exception``. The visualizer
wants "after" semantics (step N shows line L *and* the state produced by L),
so each frame keeps one *pending* line. When the next event arrives in that
frame, line L has finished and we record it together with a snapshot of the
whole user call stack.

Only stdlib is used, so the sandbox image stays a plain Python image.
The sandbox (container isolation) is the security boundary; the import
allow-list and removed builtins below are defence in depth and friendlier
error messages, not a sandbox on their own.
"""

from __future__ import annotations

import builtins
import io
import json
import os
import sys
import types

PROTOCOL_VERSION = 1
USER_FILENAME = "<logicquest>"
MAX_REQUEST_BYTES = 1_000_000

# Modules a student may import. Everything else raises ImportError with a
# clear message. (Defence in depth: the container is the real boundary.)
ALLOWED_MODULES = frozenset(
    {
        "abc", "array", "bisect", "calendar", "cmath", "collections", "copy",
        "dataclasses", "datetime", "decimal", "enum", "fractions", "functools",
        "heapq", "itertools", "json", "math", "numbers", "operator", "pprint",
        "random", "re", "statistics", "string", "textwrap", "time", "typing",
    }
)

# Builtins that are removed or replaced for student code.
BLOCKED_BUILTINS = ("open", "exec", "eval", "compile", "breakpoint", "help", "memoryview")

_CO_VARARGS = 0x04
_CO_VARKEYWORDS = 0x08
_CO_GENERATOR = 0x20
_CO_COROUTINE = 0x80
_CO_ASYNC_GENERATOR = 0x200

DEFAULT_LIMITS = {
    "max_steps": 2000,
    "max_output_chars": 20_000,
    "timeout_seconds": 5.0,
    "cpu_seconds": 5.0,
    "memory_mb": 256,
    "max_trace_chars": 8_000_000,
    "max_depth": 4,
    "max_items": 50,
    "max_str": 200,
    "max_repr": 200,
}

_PRIMITIVES = (int, float, str, bool, type(None))
_STDLIB_VALUE_TYPES = {
    ("decimal", "Decimal"), ("_decimal", "Decimal"), ("_pydecimal", "Decimal"),
    ("fractions", "Fraction"),
    ("datetime", "date"), ("datetime", "datetime"), ("datetime", "time"),
    ("datetime", "timedelta"), ("datetime", "timezone"),
}


def _clean(text: str) -> str:
    """Replace lone surrogates so the text is valid UTF-8."""
    try:
        text.encode("utf-8")
        return text
    except UnicodeEncodeError:
        return text.encode("utf-8", "replace").decode("utf-8")


def _short(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: max(0, limit - 3)] + "..."


# ---------------------------------------------------------------------------
# Value encoding
# ---------------------------------------------------------------------------
class ValueEncoder:
    """Turns live Python objects into small JSON-safe descriptions.

    Never calls user-defined methods (no ``repr``/``str``/``__eq__`` on user
    classes), never pickles, never exposes memory addresses. Containers get a
    per-snapshot ``ref`` number so the frontend can show aliasing
    (``b = a`` -> ``b`` is an ``alias`` of ``a``'s ref).
    """

    def __init__(self, limits: dict):
        self.max_depth = int(limits["max_depth"])
        self.max_items = int(limits["max_items"])
        self.max_str = int(limits["max_str"])
        self.max_repr = int(limits["max_repr"])
        self.refs: dict[int, int] = {}
        self.reprs: dict[int, str] = {}

    # -- scalars -----------------------------------------------------------
    def _int_repr(self, value: int) -> str:
        try:
            text = int.__repr__(value)
        except ValueError:  # > sys.get_int_max_str_digits()
            return "<int with about %d digits>" % int(value.bit_length() * 0.30103)
        return _short(text, self.max_repr)

    def _str(self, value: str) -> dict:
        shown = value[: self.max_str]
        text = repr(shown) + ("..." if len(value) > self.max_str else "")
        return {"type": "str", "repr": text, "length": len(value)}

    # -- main entry --------------------------------------------------------
    def encode(self, value, depth: int = 0) -> dict:
        t = type(value)
        if value is None:
            return {"type": "none", "repr": "None"}
        if t is bool:
            return {"type": "bool", "repr": "True" if value else "False"}
        if t is int:
            return {"type": "int", "repr": self._int_repr(value)}
        if t is float:
            return {"type": "float", "repr": float.__repr__(value)}
        if t is complex:
            return {"type": "complex", "repr": complex.__repr__(value)}
        if t is str:
            return self._str(value)
        if t is bytes or t is bytearray:
            text = repr(t(value[: self.max_str]))
            return {"type": t.__name__, "repr": _short(text, self.max_repr), "length": len(value)}
        if t is range:
            return {"type": "range", "repr": range.__repr__(value)}
        kind = self._container_kind(t)
        if kind is not None:
            return self._container(value, t, kind, depth)
        if t is types.FunctionType:
            return self._function(value)
        if t is types.BuiltinFunctionType:
            return {"type": "builtin_function", "repr": "<built-in function %s>" % value.__name__}
        if t is types.MethodType:
            func = value.__func__
            name = getattr(func, "__qualname__", "method") if type(func) is types.FunctionType else "method"
            return {"type": "method", "repr": "<bound method %s>" % name}
        if t is types.ModuleType:
            return {"type": "module", "repr": "<module %s>" % object.__getattribute__(value, "__name__")}
        if issubclass(t, type):
            return {"type": "class", "repr": "<class %s>" % type.__getattribute__(value, "__qualname__")}
        if issubclass(t, BaseException):
            return self._exception(value)
        if (t.__module__, t.__name__) in _STDLIB_VALUE_TYPES:
            return {"type": "other", "class": t.__name__, "repr": _short(repr(value), self.max_repr)}
        return self._object(value, t, depth)

    # -- containers --------------------------------------------------------
    @staticmethod
    def _container_kind(t):
        if t is list or t is tuple or t is set or t is frozenset or t is dict:
            return t.__name__
        mod = sys.modules.get("collections")
        if mod is not None:
            if t is getattr(mod, "deque", None):
                return "list"
            if t is getattr(mod, "OrderedDict", None) or t is getattr(mod, "Counter", None) \
                    or t is getattr(mod, "defaultdict", None):
                return "dict"
        return None

    def _alias(self, ref: int, kind: str) -> dict:
        placeholder = {"dict": "{...}", "set": "{...}", "frozenset": "frozenset({...})",
                       "tuple": "(...)", "object": "<...>"}.get(kind, "[...]")
        return {"type": "alias", "ref": ref, "repr": self.reprs.get(ref, placeholder)}

    def _new_ref(self, value) -> tuple[int, bool]:
        key = id(value)
        if key in self.refs:
            return self.refs[key], False
        ref = len(self.refs) + 1
        self.refs[key] = ref
        return ref, True

    def _container(self, value, t, kind: str, depth: int) -> dict:
        ref, fresh = self._new_ref(value)
        if not fresh:
            return self._alias(ref, kind)
        if kind == "dict":
            length = dict.__len__(value)
        else:
            length = len(value)  # exact builtin/stdlib types only
        node: dict = {"type": kind, "ref": ref, "length": length}
        if t.__name__ not in ("list", "tuple", "set", "frozenset", "dict"):
            node["class"] = t.__name__
        truncated = False
        parts: list[str] = []
        if depth >= self.max_depth:
            truncated = length > 0
            if kind == "dict":
                node["entries"] = []
            else:
                node["items"] = []
            if truncated:
                parts.append("...")
        elif kind == "dict":
            entries = []
            for index, (k, v) in enumerate(dict.items(value)):
                if index >= self.max_items:
                    truncated = True
                    break
                ek = self.encode(k, depth + 1)
                ev = self.encode(v, depth + 1)
                entries.append({"key": ek, "value": ev})
                parts.append("%s: %s" % (ek["repr"], ev["repr"]))
            node["entries"] = entries
        else:
            iterable = value
            if kind in ("set", "frozenset"):
                iterable = self._ordered_set(value)
            items = []
            for index, item in enumerate(iterable):
                if index >= self.max_items:
                    truncated = True
                    break
                encoded = self.encode(item, depth + 1)
                items.append(encoded)
                parts.append(encoded["repr"])
            node["items"] = items
        if truncated:
            node["truncated"] = True
            if parts and parts[-1] != "...":
                parts.append("...")
        node["repr"] = _short(self._container_repr(kind, node.get("class"), parts, length), self.max_repr)
        self.reprs[ref] = node["repr"]
        return node

    @staticmethod
    def _ordered_set(value):
        items = list(value)
        kinds = {type(x) for x in items}
        if kinds and (kinds <= {int, float, bool} or kinds == {str}):
            try:
                return sorted(items)
            except TypeError:
                pass
        return items

    @staticmethod
    def _container_repr(kind, cls, parts, length) -> str:
        body = ", ".join(parts)
        if kind == "list":
            text = "[%s]" % body
        elif kind == "tuple":
            text = "(%s,)" % body if length == 1 else "(%s)" % body
        elif kind == "set":
            text = "{%s}" % body if length else "set()"
        elif kind == "frozenset":
            text = "frozenset({%s})" % body if length else "frozenset()"
        else:
            text = "{%s}" % body
        if cls:
            text = "%s(%s)" % (cls, text)
        return text

    # -- callables / objects ----------------------------------------------
    def _function(self, func) -> dict:
        code = func.__code__
        count = code.co_argcount + code.co_kwonlyargcount
        names = list(code.co_varnames[:count])
        flags = code.co_flags
        if flags & _CO_VARARGS:
            names.append("*" + code.co_varnames[count])
            count += 1
        if flags & _CO_VARKEYWORDS:
            names.append("**" + code.co_varnames[count])
        name = func.__name__ if type(func.__name__) is str else "function"
        return {"type": "function", "repr": "%s(%s)" % (name, ", ".join(names))}

    def _exception(self, exc) -> dict:
        info = exception_info(exc, self)
        return {"type": "exception", "class": info["type"],
                "repr": _short("%s(%r)" % (info["type"], info["message"]), self.max_repr)}

    def _object(self, value, t, depth: int) -> dict:
        ref, fresh = self._new_ref(value)
        if not fresh:
            return self._alias(ref, "object")
        cls = t.__name__
        node: dict = {"type": "object", "class": cls, "ref": ref}
        try:
            attrs = object.__getattribute__(value, "__dict__")
        except Exception:
            attrs = None
        if type(attrs) is dict and t.__module__ == "__main__":
            encoded = []
            parts = []
            if depth < self.max_depth:
                for index, (name, attr) in enumerate(dict.items(attrs)):
                    if index >= self.max_items:
                        node["truncated"] = True
                        break
                    if type(name) is not str:
                        continue
                    ev = self.encode(attr, depth + 1)
                    encoded.append({"name": name, "value": ev})
                    parts.append("%s=%s" % (name, ev["repr"]))
            elif attrs:
                node["truncated"] = True
                parts.append("...")
            node["attributes"] = encoded
            text = "%s(%s)" % (cls, ", ".join(parts))
        else:
            node["type"] = "other"
            text = "<%s object>" % cls
        node["repr"] = _short(text, self.max_repr)
        self.reprs[ref] = node["repr"]
        return node


def exception_info(exc, encoder: ValueEncoder | None = None) -> dict:
    """Exception type and message without running user-defined __str__."""
    if exc is None:
        return {"type": "Exception", "message": ""}
    t = type(exc)
    name = t.__name__
    try:
        args = BaseException.args.__get__(exc)
    except Exception:
        args = ()
    try:
        if all(type(a) in _PRIMITIVES for a in args):
            if t.__module__ == "builtins":
                message = t.__str__(exc)
            else:
                message = ", ".join(str(a) for a in args)
        else:
            enc = encoder or ValueEncoder(DEFAULT_LIMITS)
            message = ", ".join(enc.encode(a)["repr"] for a in args)
    except Exception:
        message = ""
    return {"type": name, "message": _clean(_short(message, 500))}


# ---------------------------------------------------------------------------
# Program I/O
# ---------------------------------------------------------------------------
class CappedOutput(io.TextIOBase):
    """In-memory stdout/stderr replacement with a size cap."""

    def __init__(self, cap: int, on_overflow):
        super().__init__()
        self._parts: list[str] = []
        self.size = 0
        self._cap = cap
        self._on_overflow = on_overflow

    def writable(self) -> bool:  # noqa: D401
        return True

    def write(self, text):
        if not isinstance(text, str):
            raise TypeError("write() argument must be str, not %s" % type(text).__name__)
        room = self._cap - self.size
        if len(text) > room:
            if room > 0:
                self._parts.append(text[:room])
                self.size += room
            self._on_overflow()
            return len(text)
        self._parts.append(text)
        self.size += len(text)
        return len(text)

    def flush(self):
        return None

    def isatty(self) -> bool:
        return False

    def getvalue(self) -> str:
        return _clean("".join(self._parts))


# ---------------------------------------------------------------------------
# Recorder (the settrace engine)
# ---------------------------------------------------------------------------
class Recorder:
    def __init__(self, limits: dict, result_fd: int):
        self.limits = limits
        self.result_fd = result_fd
        self.max_steps = int(limits["max_steps"])
        self.max_trace_chars = int(limits["max_trace_chars"])
        self.chunks: list[str] = []
        self.trace_chars = 0
        self.fids: dict = {}          # frame object -> frame id
        self.next_fid = 0
        self.pending: dict[int, int] = {}   # frame id -> line waiting to be recorded
        self.unwinding: set[int] = set()    # frame ids an exception is passing through
        self.done = False
        self.out = CappedOutput(int(limits["max_output_chars"]), self._output_overflow)

    # -- result channel ----------------------------------------------------
    def finish(self, status: str, error: dict | None = None) -> None:
        if self.done:
            return
        self.done = True
        sys.settrace(None)
        _cancel_timer()
        head = {
            "protocol": PROTOCOL_VERSION,
            "status": status,
            "error": error,
            "python_version": "%d.%d.%d" % sys.version_info[:3],
        }
        chunks = self.chunks
        payload = None
        while payload is None:
            try:
                head["output"] = self.out.getvalue()
                text = json.dumps(head, ensure_ascii=True, separators=(",", ":"))
                payload = (text[:-1] + ',"steps":[' + ",".join(chunks) + "]}").encode("ascii")
            except MemoryError:
                if not chunks:
                    payload = b'{"protocol":1,"status":"memory_limit","error":null,"output":"","steps":[]}'
                chunks = chunks[: len(chunks) // 2]
        view = memoryview(payload)
        while view:
            written = os.write(self.result_fd, view)
            view = view[written:]
        os._exit(0)

    def _output_overflow(self) -> None:
        self.finish("output_limit", {
            "type": "OutputLimitExceeded",
            "message": "The program printed more than %d characters." % self.limits["max_output_chars"],
        })

    # -- snapshots ---------------------------------------------------------
    def _stack(self, frame, encoder: ValueEncoder, line: int) -> list[dict]:
        frames = []
        f = frame
        while f is not None:
            if f in self.fids:
                frames.append(f)
            f = f.f_back
        frames.reverse()
        stack = []
        for f in frames:
            code = f.f_code
            is_global = code.co_name == "<module>"
            if is_global:
                items = list(f.f_globals.items())
            else:
                items = list(f.f_locals.items())
            variables = []
            for name, value in items:
                if type(name) is not str or (name.startswith("__") and name.endswith("__")):
                    continue
                try:
                    encoded = encoder.encode(value)
                except (RecursionError, MemoryError):
                    raise
                except Exception:
                    encoded = {"type": "other", "repr": "<unavailable>"}
                variables.append({"name": name, "value": encoded})
            entry = {
                "frame_id": self.fids[f],
                "function": "<module>" if is_global else getattr(code, "co_qualname", code.co_name),
                "line": f.f_lineno,
                "is_global": is_global,
                "variables": variables,
            }
            if not is_global:
                entry["parameters"] = _parameter_names(code)
            stack.append(entry)
        if stack:
            stack[-1]["line"] = line
        return stack

    def _emit(self, frame, event: str, line: int, **extra) -> None:
        if self.done:
            return
        if len(self.chunks) >= self.max_steps:
            self.finish("step_limit", {
                "type": "StepLimitExceeded",
                "message": "Stopped after %d steps." % self.max_steps,
                "line": line,
            })
        try:
            encoder = ValueEncoder(self.limits)
            record = {
                "event": event,
                "line": line,
                "frame_id": self.fids[frame],
                "stack": self._stack(frame, encoder, line),
                "out": self.out.size,
            }
            if "return_value" in extra:
                record["return_value"] = encoder.encode(extra.pop("return_value"))
            record.update(extra)
            chunk = json.dumps(record, ensure_ascii=True, separators=(",", ":"))
        except RecursionError:
            self.finish("runtime_error", {
                "type": "RecursionError",
                "message": "maximum recursion depth exceeded",
                "line": line,
            })
            return
        except MemoryError:
            self.finish("memory_limit", {
                "type": "MemoryError",
                "message": "The program used too much memory.",
                "line": line,
            })
            return
        if self.trace_chars + len(chunk) > self.max_trace_chars:
            self.finish("trace_limit", {
                "type": "TraceTooLarge",
                "message": "The execution trace became too large to display.",
                "line": line,
            })
        self.chunks.append(chunk)
        self.trace_chars += len(chunk) + 1

    # -- sys.settrace callbacks -------------------------------------------
    def global_trace(self, frame, event, arg):
        code = frame.f_code
        if code.co_filename != USER_FILENAME:
            return None
        name = code.co_name
        # <genexpr>, <lambda>, <listcomp> (pre-3.12) ... are not stepped into.
        if name[:1] == "<" and name != "<module>":
            return None
        resumed = frame in self.fids
        if not resumed:
            self.fids[frame] = self.next_fid
            self.next_fid += 1
        if name != "<module>":
            extra = {"resumed": True} if resumed else {}
            self._emit(frame, "call", frame.f_lineno, **extra)
        return self.local_trace

    def local_trace(self, frame, event, arg):
        fid = self.fids.get(frame)
        if fid is None or self.done:
            return None
        if event == "line":
            if not frame.f_lineno:  # synthetic line 0 (empty module / RESUME)
                return self.local_trace
            self.unwinding.discard(fid)
            pending = self.pending.get(fid)
            if pending is not None:
                self._emit(frame, "line", pending, next_line=frame.f_lineno)
            self.pending[fid] = frame.f_lineno
        elif event == "return":
            pending = self.pending.pop(fid, None)
            is_module = frame.f_code.co_name == "<module>"
            if fid in self.unwinding:
                self.unwinding.discard(fid)
                if not is_module:
                    self._emit(frame, "return", frame.f_lineno, unwinding=True)
            else:
                if pending is not None:
                    self._emit(frame, "line", pending, next_line=None)
                if not is_module:
                    flags = frame.f_code.co_flags
                    extra = {"generator": True} if flags & (_CO_GENERATOR | _CO_ASYNC_GENERATOR | _CO_COROUTINE) else {}
                    self._emit(frame, "return", frame.f_lineno, return_value=arg, **extra)
        elif event == "exception":
            exc_type, exc, _tb = arg
            self.pending.pop(fid, None)
            self.unwinding.add(fid)
            self._emit(frame, "exception", frame.f_lineno, exception=exception_info(exc))
        return self.local_trace


def _parameter_names(code) -> list[str]:
    count = code.co_argcount + code.co_kwonlyargcount
    flags = code.co_flags
    if flags & _CO_VARARGS:
        count += 1
    if flags & _CO_VARKEYWORDS:
        count += 1
    return list(code.co_varnames[:count])


# ---------------------------------------------------------------------------
# Timer and resource limits
# ---------------------------------------------------------------------------
_timer_cancel = None


def _cancel_timer() -> None:
    global _timer_cancel
    if _timer_cancel is not None:
        try:
            _timer_cancel()
        except Exception:
            pass
        _timer_cancel = None


def _start_timer(seconds: float, on_timeout) -> None:
    """Soft wall-clock limit so we can return the partial trace.

    The host also enforces a hard limit and kills the sandbox, which covers
    code stuck inside a single C call (e.g. ``sum(range(10**12))``).
    """
    global _timer_cancel
    try:
        import signal

        if hasattr(signal, "setitimer"):
            signal.signal(signal.SIGALRM, lambda *_: on_timeout())
            signal.setitimer(signal.ITIMER_REAL, seconds)
            _timer_cancel = lambda: signal.setitimer(signal.ITIMER_REAL, 0)
            return
    except Exception:
        pass
    import threading

    timer = threading.Timer(seconds, on_timeout)
    timer.daemon = True
    timer.start()
    _timer_cancel = timer.cancel


def _apply_resource_limits(limits: dict) -> None:
    try:
        import resource
    except ImportError:  # Windows (local dev mode)
        return

    def setlimit(which, value, hard_value=None):
        hard_value = value if hard_value is None else hard_value
        try:
            _soft, hard = resource.getrlimit(which)
            if hard != resource.RLIM_INFINITY:
                value = min(value, hard)
                hard_value = min(hard_value, hard)
            resource.setrlimit(which, (value, hard_value))
        except (ValueError, OSError):
            pass

    memory = int(limits["memory_mb"]) * 1024 * 1024
    setlimit(resource.RLIMIT_AS, memory)
    # Soft limit -> SIGXCPU (exit 152), hard limit -> SIGKILL. The soft limit
    # makes "stuck in a C call" distinguishable from an out-of-memory kill.
    cpu = max(1, int(float(limits["cpu_seconds"]) + 0.999))
    setlimit(resource.RLIMIT_CPU, cpu, cpu + 1)
    setlimit(resource.RLIMIT_FSIZE, 0)
    setlimit(resource.RLIMIT_NOFILE, 32)
    if hasattr(resource, "RLIMIT_CORE"):
        setlimit(resource.RLIMIT_CORE, 0)


# ---------------------------------------------------------------------------
# Student environment
# ---------------------------------------------------------------------------
def _make_builtins(stdin_text: str, out: CappedOutput) -> dict:
    real_import = builtins.__import__
    lines = io.StringIO(stdin_text)

    def guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level:
            raise ImportError("Relative imports are not supported in LogicQuest.")
        root = name.partition(".")[0]
        if root not in ALLOWED_MODULES:
            raise ImportError("The module '%s' is not available in LogicQuest." % root)
        return real_import(name, globals, locals, fromlist, level)

    def student_input(prompt=""):
        if prompt:
            out.write(str(prompt) if type(prompt) in _PRIMITIVES else "")
        line = lines.readline()
        if line == "":
            raise EOFError(
                "input() was called but there is no more input. "
                "Add values in the input box, one per line."
            )
        return line.rstrip("\r\n")

    def blocked(name):
        def _blocked(*_args, **_kwargs):
            raise PermissionError("%s() is not available in LogicQuest." % name)
        _blocked.__name__ = name
        return _blocked

    def student_exit(code=None):
        raise SystemExit(code)

    table = dict(builtins.__dict__)
    table["__import__"] = guarded_import
    table["input"] = student_input
    for name in BLOCKED_BUILTINS:
        table[name] = blocked(name)
    table["exit"] = student_exit
    table["quit"] = student_exit
    return table


def _traceback_lines(tb) -> list[dict]:
    frames = []
    while tb is not None:
        code = tb.tb_frame.f_code
        if code.co_filename == USER_FILENAME:
            name = code.co_name if code.co_name == "<module>" else getattr(code, "co_qualname", code.co_name)
            frames.append({"line": tb.tb_lineno, "function": name})
        tb = tb.tb_next
    return frames


def run(request: dict, result_fd: int) -> None:
    limits = dict(DEFAULT_LIMITS)
    for key, value in (request.get("limits") or {}).items():
        if key in limits and isinstance(value, (int, float)) and not isinstance(value, bool):
            limits[key] = value
    code = request.get("code")
    stdin_text = request.get("stdin") or ""
    if not isinstance(code, str) or not isinstance(stdin_text, str):
        raise ValueError("bad request")

    recorder = Recorder(limits, result_fd)
    _apply_resource_limits(limits)

    try:
        code_obj = compile(code, USER_FILENAME, "exec", dont_inherit=True)
    except (SyntaxError, ValueError) as exc:
        error = {"type": type(exc).__name__, "message": str(getattr(exc, "msg", exc))}
        if isinstance(exc, SyntaxError):
            error["line"] = exc.lineno
            error["column"] = exc.offset
        recorder.finish("syntax_error", error)
        return

    namespace = {"__name__": "__main__", "__doc__": None,
                 "__builtins__": _make_builtins(stdin_text, recorder.out)}
    sys.stdout = recorder.out
    sys.stderr = recorder.out
    sys.stdin = io.StringIO("")

    _start_timer(float(limits["timeout_seconds"]), lambda: recorder.finish("timeout", {
        "type": "TimeLimitExceeded",
        "message": "The program ran for more than %s seconds." % limits["timeout_seconds"],
    }))

    status, error = "ok", None
    sys.settrace(recorder.global_trace)
    try:
        exec(code_obj, namespace)
    except SystemExit as exc:
        sys.settrace(None)
        code_value = exc.code
        if code_value not in (None, 0) and type(code_value) in _PRIMITIVES:
            error = {"type": "SystemExit", "message": "exit(%s)" % str(code_value)}
    except BaseException as exc:  # noqa: BLE001 - we report every failure
        sys.settrace(None)
        error = exception_info(exc)
        frames = _traceback_lines(exc.__traceback__)
        if frames:
            error["line"] = frames[-1]["line"]
        error["traceback"] = frames
        status = "memory_limit" if isinstance(exc, MemoryError) else "runtime_error"
    finally:
        sys.settrace(None)
    recorder.finish(status, error)


def main() -> None:
    # Keep a private copy of stdout for the result, then point fd 1/2 at
    # /dev/null so nothing else can write into the result channel.
    result_fd = os.dup(1)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 1)
    os.dup2(devnull, 2)
    raw = sys.stdin.buffer.read(MAX_REQUEST_BYTES + 1)
    try:
        if len(raw) > MAX_REQUEST_BYTES:
            raise ValueError("request too large")
        request = json.loads(raw.decode("utf-8"))
        if not isinstance(request, dict):
            raise ValueError("bad request")
    except Exception as exc:  # noqa: BLE001
        message = json.dumps({"protocol": PROTOCOL_VERSION, "status": "tracer_error",
                              "error": {"type": "BadRequest", "message": str(exc)},
                              "output": "", "steps": []})
        os.write(result_fd, message.encode("ascii"))
        os._exit(2)
    run(request, result_fd)


if __name__ == "__main__":
    main()
