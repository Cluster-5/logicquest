"""Plain-English explanations for each step.

Every sentence is derived from data actually recorded for that step (the
event, the AST statement kind, variable changes, output). When the backend
cannot know something (e.g. a one-line ``if x: y()``), it says less rather
than guessing.
"""

from __future__ import annotations

from app.schemas.trace import Change, StepDetail, Value
from app.services.source_analysis import LineInfo

MAX_VALUE_CHARS = 40
MAX_CHANGES_DESCRIBED = 3

ERROR_HINTS = {
    "ZeroDivisionError": "Something was divided by zero. Check the value on the right of / , // or % on this line.",
    "NameError": "A name is used before it has a value, or it is misspelled.",
    "UnboundLocalError": "A variable is used inside a function before it is assigned there.",
    "IndexError": "An index is outside the sequence. Valid indexes go from 0 to len(...) - 1.",
    "KeyError": "The dictionary does not contain that key.",
    "TypeError": "An operation received a value of the wrong type, e.g. adding a str and an int.",
    "ValueError": "A function received a value it cannot use, e.g. int('abc').",
    "AttributeError": "That object has no attribute or method with this name.",
    "RecursionError": "The function keeps calling itself. Check that the base case is reached.",
    "EOFError": "The program asked for more input() values than were provided in the input box.",
    "IndentationError": "The lines of a block must be indented consistently (4 spaces is standard).",
    "TabError": "Tabs and spaces are mixed in the indentation. Use spaces only.",
    "SyntaxError": "Python could not understand this line. Look for missing brackets, quotes or colons.",
    "ImportError": "Only a set of standard modules (math, random, collections, ...) can be imported here.",
    "PermissionError": "This operation is disabled in the LogicQuest code runner.",
    "MemoryError": "The program needed too much memory.",
}

LIMIT_HINTS = {
    "step_limit": "Your program ran more than {max_steps} steps. If it contains a loop, check that its condition eventually becomes False.",
    "timeout": "Your program ran for more than {timeout} seconds. It may contain an infinite loop or a very large calculation.",
    "output_limit": "Your program printed more than {max_output} characters. Check for a print() inside a loop that never ends.",
    "memory_limit": "Your program used more than {memory} MB of memory. Check for very large lists or strings.",
    "trace_limit": "This run is too large to visualize step by step. Try smaller inputs or fewer loop iterations.",
}


def short(value: Value | None) -> str:
    if value is None:
        return "nothing"
    text = value.repr
    return text if len(text) <= MAX_VALUE_CHARS else text[: MAX_VALUE_CHARS - 3] + "..."


def _printed_sentence(printed: str) -> str | None:
    if not printed:
        return None
    text = printed[:-1] if printed.endswith("\n") else printed
    if "\n" in text:
        return "Prints %d lines." % (text.count("\n") + 1)
    if len(text) > 60:
        text = text[:57] + "..."
    return 'Prints "%s".' % text


def describe_changes(changes: list[Change], skip_functions: bool = False) -> list[str]:
    parts = []
    for change in changes:
        if change.kind == "created":
            if skip_functions and change.after is not None and change.after.type in ("function", "class"):
                continue
            parts.append("%s is created with value %s" % (change.name, short(change.after)))
        elif change.kind == "updated":
            parts.append("%s changes from %s to %s" % (change.name, short(change.before), short(change.after)))
        else:
            parts.append("%s is deleted" % change.name)
    if len(parts) > MAX_CHANGES_DESCRIBED:
        extra = len(parts) - MAX_CHANGES_DESCRIBED
        parts = parts[:MAX_CHANGES_DESCRIBED] + ["%d more variable%s change%s" % (extra, "" if extra == 1 else "s", "s" if extra == 1 else "")]
    return parts


def explain_line(
    line: int,
    info: LineInfo | None,
    detail: StepDetail,
    changes: list[Change],
    printed: str,
    loop_values: str,
) -> str:
    kind = info.kind if info else None
    if info and detail.condition is not None:
        cond = detail.condition
        label = "elif" if info.is_elif else kind
        head = "Checking %s condition `%s`: it is %s" % (label, cond.source, cond.result)
        if kind == "while":
            if cond.result:
                return "%s, so the loop body runs (iteration %s)." % (head, detail.loop.iteration if detail.loop else "?")
            return "%s, so the while loop ends." % head
        if cond.result:
            return "%s, so the %s block runs." % (head, label)
        if info.orelse:
            return "%s, so Python moves on to the %s part." % (
                head, "next elif" if _orelse_is_elif(info) else "else")
        return "%s, so the %s block is skipped." % (head, label)

    if kind == "for" and detail.loop is not None and info:
        if detail.loop.continues:
            what = loop_values or "the next item"
            return "Next item from `%s`: %s (iteration %d)." % (info.iter, what, detail.loop.iteration or 0)
        return "No items left in `%s`, so the for loop ends." % info.iter

    if kind == "def" and info:
        return "Defining function %s(%s). Its body runs only when the function is called." % (
            info.name, ", ".join(info.params))
    if kind == "class" and info:
        return "Defining class %s." % info.name
    if kind == "import" and info:
        return "Importing: %s." % info.text
    if kind == "break":
        return "break: leaving the loop early."
    if kind == "continue":
        return "continue: jumping back to the start of the loop."
    if kind == "pass":
        return "pass: nothing happens."
    if kind == "global" and info:
        return "%s: the function will use the global variable(s) of that name." % info.text

    parts = describe_changes(changes, skip_functions=False)
    printed_sentence = _printed_sentence(printed)
    sentences = []
    if parts:
        sentences.append("; ".join(parts) + ".")
    if printed_sentence:
        sentences.append(printed_sentence)
    if not sentences:
        if kind in ("if", "while", "for"):
            return "Line %d runs." % line
        return "Line %d runs; no variables change." % line
    return " ".join(sentences)


def _orelse_is_elif(info: LineInfo) -> bool:
    return info.orelse_is_elif


def explain_call(function: str, detail: StepDetail, info: LineInfo | None) -> str:
    if info and info.kind == "class":
        return "Running the body of class %s." % (info.name or function)
    if detail.call and detail.call.resumed:
        return "Resuming %s where it paused." % function
    args = ", ".join("%s=%s" % (a.name, short(a.value)) for a in (detail.call.arguments if detail.call else []))
    return "Calling %s(%s)." % (function, args)


def explain_return(function: str, detail: StepDetail, info: LineInfo | None, exc_type: str | None) -> str:
    if detail.unwinding:
        if exc_type:
            return "%s stops: the %s was not handled inside it, so it passes to the caller." % (function, exc_type)
        return "%s stops because of an error." % function
    if info and info.kind == "class":
        return "Class %s is now defined." % (info.name or function)
    value = short(detail.return_value)
    if detail.generator:
        return "%s pauses and yields %s." % (function, value)
    if info is not None and info.kind == "return":
        return "%s returns %s." % (function, value)
    return "%s reaches its end and returns %s." % (function, value)


def explain_exception(detail: StepDetail, line: int, from_callee: str | None) -> str:
    exc = detail.exception
    if exc is None:
        return "An error happens on line %d." % line
    if exc.type == "SystemExit":
        return "exit() was called, so the program stops here."
    if from_callee:
        return "The %s from %s arrives at line %d." % (exc.type, from_callee, line)
    if exc.message:
        return "%s on line %d: %s" % (exc.type, line, exc.message)
    return "%s on line %d." % (exc.type, line)
