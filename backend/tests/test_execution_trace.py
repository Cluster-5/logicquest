"""End-to-end tests: real tracer (local runner) + trace builder."""

from __future__ import annotations

import json

from conftest import names, var


def lines(result):
    return [s.line for s in result.steps]


# --- basic execution ---------------------------------------------------------
def test_basic_assignments(trace):
    r = trace("x = 10\ny = 20\nz = x + y\nprint(z)\n")
    assert r.success and r.status == "ok"
    assert r.output == "30\n"
    assert lines(r) == [1, 2, 3, 4]
    assert r.total_steps == len(r.steps) == 4
    assert [s.step for s in r.steps] == [1, 2, 3, 4]
    assert var(r.steps[2], "z") == "30"
    assert r.steps[0].explanation == "x is created with value 10."
    assert r.steps[3].explanation == 'Prints "30".'


def test_snapshot_is_state_after_the_line(trace):
    r = trace("x = 1\nx = 2\nx = 3\n")
    assert [var(s, "x") for s in r.steps] == ["1", "2", "3"]
    change = r.steps[1].changes[0]
    assert (change.name, change.kind, change.before.repr, change.after.repr) == ("x", "updated", "1", "2")
    assert r.steps[1].explanation == "x changes from 1 to 2."


def test_empty_program(trace):
    r = trace("")
    assert r.success and r.total_steps == 0 and r.steps == [] and r.output == ""


def test_comment_only_program(trace):
    r = trace("# nothing here\n\n")
    assert r.success and r.total_steps == 0


# --- conditionals --------------------------------------------------------------
def test_if_else(trace):
    r = trace('x = 10\n\nif x > 5:\n    print("Greater")\nelse:\n    print("Smaller")\n')
    assert lines(r) == [1, 3, 4]
    cond = r.steps[1].detail.condition
    assert cond.source == "x > 5" and cond.result is True
    assert "it is True, so the if block runs" in r.steps[1].explanation
    assert r.output == "Greater\n"


def test_if_false_goes_to_else(trace):
    r = trace('x = 1\nif x > 5:\n    print("Greater")\nelse:\n    print("Smaller")\n')
    assert r.steps[1].detail.condition.result is False
    assert "else part" in r.steps[1].explanation
    assert lines(r) == [1, 2, 5]


def test_elif_chain(trace):
    r = trace("x = 3\nif x > 5:\n    a = 1\nelif x > 2:\n    a = 2\nelse:\n    a = 3\n")
    assert lines(r) == [1, 2, 4, 5]
    assert "next elif" in r.steps[1].explanation
    assert r.steps[2].detail.condition.result is True
    assert "elif condition" in r.steps[2].explanation
    assert var(r.steps[-1], "a") == "2"


# --- loops --------------------------------------------------------------------
def test_for_range(trace):
    r = trace("for i in range(5):\n    print(i)\n")
    assert r.output == "0\n1\n2\n3\n4\n"
    headers = [s for s in r.steps if s.line == 1]
    assert [h.detail.loop.iteration for h in headers[:-1]] == [1, 2, 3, 4, 5]
    assert headers[-1].detail.loop.continues is False
    assert "No items left in `range(5)`" in headers[-1].explanation
    assert "i = 2 (iteration 3)" in headers[2].explanation
    # output grows step by step
    prints = [s for s in r.steps if s.line == 2]
    assert [r.output[: s.output_length] for s in prints] == ["0\n", "0\n1\n", "0\n1\n2\n", "0\n1\n2\n3\n", r.output]


def test_while_loop(trace):
    r = trace("n = 10\n\nwhile n > 0:\n    n -= 2\n")
    assert r.success
    headers = [s for s in r.steps if s.line == 3]
    assert len(headers) == 6
    assert [h.detail.condition.result for h in headers] == [True] * 5 + [False]
    assert var(r.steps[-1], "n") == "0"
    assert "while loop ends" in headers[-1].explanation


def test_list_iteration(trace):
    r = trace("numbers = [1, 2, 3]\n\nfor num in numbers:\n    print(num)\n")
    assert r.output == "1\n2\n3\n"
    first = r.steps[0].stack[0].variables[0].value
    assert first.type == "list" and [i.repr for i in first.items] == ["1", "2", "3"]


def test_nested_loops_and_iteration_counters_reset(trace):
    code = "for i in range(2):\n    for j in range(3):\n        if (i + j) % 2 == 0:\n            print(i, j)\n"
    r = trace(code)
    assert r.output == "0 0\n0 2\n1 1\n"
    inner = [s.detail.loop.iteration for s in r.steps if s.line == 2 and s.detail.loop.continues]
    assert inner == [1, 2, 3, 1, 2, 3]  # restarts for every outer iteration
    outer = [s.detail.loop.iteration for s in r.steps if s.line == 1 and s.detail.loop.continues]
    assert outer == [1, 2]


def test_break_resets_loop_counter(trace):
    r = trace("for k in range(2):\n    while True:\n        break\n")
    whiles = [s.detail.loop.iteration for s in r.steps if s.line == 2]
    assert whiles == [1, 1]
    assert any(s.explanation.startswith("break") for s in r.steps)


# --- functions ----------------------------------------------------------------
def test_function_call_and_return(trace):
    r = trace("def add(a, b):\n    result = a + b\n    return result\n\nprint(add(10, 20))\n")
    events = [(s.event, s.line) for s in r.steps]
    assert events == [("line", 1), ("call", 1), ("line", 2), ("return", 3), ("line", 5)]
    call = r.steps[1]
    assert call.function == "add"
    assert [(a.name, a.value.repr) for a in call.detail.call.arguments] == [("a", "10"), ("b", "20")]
    assert call.explanation == "Calling add(a=10, b=20)."
    ret = r.steps[3]
    assert ret.detail.return_value.repr == "30"
    assert ret.explanation == "add returns 30."
    assert r.output == "30\n"


def test_variables_are_scoped_per_frame(trace):
    r = trace("total = 0\ndef f(x):\n    local = x * 2\n    return local\ny = f(3)\n")
    inside = [s for s in r.steps if s.function == "f" and s.event == "line"][0]
    assert len(inside.stack) == 2
    glob, frame = inside.stack
    assert glob.is_global and not frame.is_global
    assert "local" in [v.name for v in frame.variables]
    assert "local" not in [v.name for v in glob.variables]
    assert frame.parameters == ["x"]
    last = r.steps[-1]
    assert len(last.stack) == 1 and var(last, "y") == "6"
    assert "local" not in names(last)


def test_recursion_frames(trace):
    r = trace("def fact(n):\n    if n <= 1:\n        return 1\n    return n * fact(n - 1)\nprint(fact(4))\n")
    assert r.output == "24\n"
    assert max(len(s.stack) for s in r.steps) == 5  # global + 4 calls
    returns = [s.detail.return_value.repr for s in r.steps if s.event == "return"]
    assert returns == ["1", "2", "6", "24"]
    assert len({s.frame_id for s in r.steps}) == 5


def test_implicit_return_none(trace):
    r = trace("def hi():\n    print('hi')\nhi()\n")
    ret = [s for s in r.steps if s.event == "return"][0]
    assert ret.detail.return_value.repr == "None"
    assert "reaches its end and returns None" in ret.explanation


def test_generator(trace):
    r = trace("def gen():\n    yield 1\n    yield 2\nfor v in gen():\n    print(v)\n")
    assert r.output == "1\n2\n"
    yields = [s for s in r.steps if s.event == "return" and s.detail.generator]
    assert [y.detail.return_value.repr for y in yields][:2] == ["1", "2"]
    assert "pauses and yields 1" in yields[0].explanation
    assert any(s.event == "call" and s.detail.call.resumed for s in r.steps)


def test_class_and_object(trace):
    r = trace("class Point:\n    def __init__(self, x):\n        self.x = x\np = Point(3)\np.x = 4\n")
    assert r.success
    p_values = [v.value for v in r.steps[-1].stack[0].variables if v.name == "p"]
    assert p_values[0].type == "object" and p_values[0].class_name == "Point"
    assert p_values[0].repr == "Point(x=4)"
    assert any(c.name == "p" and c.kind == "updated" for c in r.steps[-1].changes)


# --- exceptions -----------------------------------------------------------------
def test_runtime_error(trace):
    r = trace("a = [1, 2]\nprint(a[5])\n")
    assert not r.success and r.status == "runtime_error"
    assert r.error.kind == "runtime" and r.error.type == "IndexError"
    assert r.error.message == "list index out of range"
    assert r.error.line == 2 and r.error.step == r.steps[-1].step
    assert r.steps[-1].event == "exception"
    assert r.error.hint


def test_exception_inside_function_points_to_origin(trace):
    r = trace("def f(x):\n    return 10 / x\nf(0)\n")
    assert r.error.type == "ZeroDivisionError" and r.error.line == 2
    origin = r.steps[r.error.step - 1]
    assert origin.event == "exception" and origin.line == 2 and origin.function == "f"
    assert [s.event for s in r.steps[-3:]] == ["exception", "return", "exception"]
    assert r.steps[-2].detail.unwinding is True


def test_caught_exception_continues(trace):
    r = trace("try:\n    x = 1 / 0\nexcept ZeroDivisionError:\n    x = -1\nprint(x)\n")
    assert r.success and r.output == "-1\n"
    assert any(s.event == "exception" for s in r.steps)


def test_output_before_error_is_kept(trace):
    r = trace("print('before')\nraise ValueError('bad value')\n")
    assert r.output == "before\n" and r.error.type == "ValueError" and r.error.message == "bad value"


def test_syntax_error(trace):
    r = trace("x = (1,\nprint(x\n")
    assert r.status == "syntax_error" and r.error.kind == "syntax"
    assert r.error.type == "SyntaxError" and r.error.line == 2 and r.steps == []


def test_indentation_error(trace):
    r = trace("if True:\nprint('x')\n")
    assert r.status == "syntax_error" and r.error.type == "IndentationError"


def test_exit_is_a_normal_end(trace):
    r = trace("print('a')\nexit()\nprint('b')\n")
    assert r.success and r.output == "a\n"
    assert "exit() was called" in r.steps[-1].explanation


# --- input --------------------------------------------------------------------
def test_input_from_stdin(trace):
    r = trace("name = input('Name? ')\nn = int(input())\nprint(name, n * 2)\n", "Asha\n21\n")
    assert r.success and r.output == "Name? Asha 42\n"
    assert var(r.steps[0], "name") == "'Asha'"


def test_input_missing_values(trace):
    r = trace("a = input()\nb = input()\n", "only-one\n")
    assert r.status == "runtime_error" and r.error.type == "EOFError"
    assert "no more input" in r.error.message


def test_windows_newlines_are_normalised(trace):
    r = trace("a = input()\r\nprint(a)\r\n", "x\r\ny\r\n")
    assert r.output == "x\n"


# --- limits -------------------------------------------------------------------
def test_infinite_loop_hits_step_limit(trace, service):
    r = trace("while True:\n    pass\n")
    assert r.status == "step_limit" and r.truncated and not r.success
    assert r.total_steps == service.settings.max_steps
    assert r.error.kind == "limit" and "infinite" not in r.error.message
    assert "loop" in r.error.hint


def test_timeout_returns_partial_trace(trace):
    r = trace("import time\nx = 1\ntime.sleep(30)\n")
    assert r.status == "timeout" and r.truncated
    assert r.total_steps >= 2 and r.error.type == "TimeLimitExceeded"


def test_output_limit(trace):
    r = trace("while True:\n    print('spam' * 50)\n")
    assert r.status in ("output_limit", "step_limit") and r.truncated
    assert len(r.output) <= 2_000


def test_large_trace_limit():
    from conftest import make_settings
    from app.services.visualizer_service import VisualizerService

    svc = VisualizerService(make_settings(max_trace_chars=50_000, max_steps=5_000))
    r = svc.trace("data = list(range(40))\nfor i in range(1000):\n    data[i % 40] = i\n")
    assert r.status == "trace_limit" and r.truncated and r.total_steps > 0


def test_large_but_allowed_trace(service):
    r = service.trace("total = 0\nfor i in range(150):\n    total += i\nprint(total)\n")
    assert r.success and r.output == "11175\n" and r.total_steps == 303  # 1 + 151 headers + 150 bodies + print


def test_memory_error(trace):
    r = trace("x = [0] * (10 ** 10)\n")
    assert r.status in ("memory_limit", "runtime_error")
    assert r.error.type == "MemoryError"


# --- sandbox-facing restrictions (defence in depth) -----------------------------
def test_blocked_import(trace):
    r = trace("import os\n")
    assert r.error.type == "ImportError" and "not available" in r.error.message


def test_allowed_import(trace):
    r = trace("import math\nx = math.sqrt(16)\n")
    assert r.success and var(r.steps[-1], "x") == "4.0"
    assert [v.value.type for v in r.steps[-1].stack[0].variables if v.name == "math"] == ["module"]


def test_open_is_blocked(trace):
    r = trace("open('secret.txt')\n")
    assert r.error.type == "PermissionError"


# --- serialisation ------------------------------------------------------------
def test_value_types(trace):
    code = (
        "i = 7\nf = 2.5\ns = 'hi'\nb = True\nn = None\nl = [1, [2, 3]]\nt = (1,)\n"
        "d = {'a': 1}\nst = {3, 1, 2}\nfs = frozenset()\nbig = 10 ** 5000\nnan = float('nan')\n"
    )
    r = trace(code)
    values = {v.name: v.value for v in r.steps[-1].stack[0].variables}
    assert {k: v.type for k, v in values.items()} == {
        "i": "int", "f": "float", "s": "str", "b": "bool", "n": "none", "l": "list", "t": "tuple",
        "d": "dict", "st": "set", "fs": "frozenset", "big": "int", "nan": "float",
    }
    assert values["s"].repr == "'hi'"
    assert values["l"].repr == "[1, [2, 3]]" and values["l"].items[1].type == "list"
    assert values["t"].repr == "(1,)"
    assert values["d"].entries[0].key.repr == "'a'"
    assert values["st"].repr == "{1, 2, 3}"
    assert values["fs"].repr == "frozenset()"
    assert "digits" in values["big"].repr
    assert values["nan"].repr == "nan"
    json.dumps(r.model_dump(mode="json", by_alias=True))  # whole response is JSON-safe


def test_alias_and_cycle(trace):
    r = trace("a = [1]\nb = a\na.append(a)\n")
    values = {v.name: v.value for v in r.steps[-1].stack[0].variables}
    assert values["a"].ref is not None
    assert values["b"].type == "alias" and values["b"].ref == values["a"].ref
    assert values["a"].items[1].type == "alias"
    assert values["a"].repr == "[1, [...]]"


def test_no_memory_addresses_in_reprs(trace):
    r = trace("class A:\n    pass\nobj = A()\ng = (x for x in [1])\nf = lambda: 1\n")
    text = json.dumps(r.model_dump(mode="json", by_alias=True))
    assert " at 0x" not in text


def test_user_repr_is_never_called(trace):
    r = trace("class Evil:\n    def __repr__(self):\n        while True:\n            pass\ne = Evil()\n")
    assert r.success


def test_long_collections_are_truncated(trace):
    r = trace("big = list(range(1000))\n")
    value = r.steps[-1].stack[0].variables[0].value
    assert value.length == 1000 and value.truncated and len(value.items) == 50


def test_output_length_uses_utf16_units(trace):
    r = trace("print('😀')\nprint('a')\n")
    assert r.output == "😀\na\n"
    # JS: "😀\n".length === 3
    assert [s.output_length for s in r.steps] == [3, 5]


def test_trace_can_be_replayed_backwards(trace):
    """Every step carries a complete snapshot, so going back needs no re-run."""
    r = trace("x = 0\nfor i in range(3):\n    x += i\n")
    forward = [var(s, "x") for s in r.steps]
    backward = [var(s, "x") for s in reversed(r.steps)]
    assert backward == list(reversed(forward))
