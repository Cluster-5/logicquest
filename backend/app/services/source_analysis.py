"""Static (AST) analysis of the student's source.

The tracer tells us *what happened* at runtime (which line ran, what the
variables were). The AST tells us *what kind of statement* a line is, so the
trace builder can say "the condition was False" or "the loop ended" instead
of only "line 5 ran". AST analysis never executes anything.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field

_KIND = {
    ast.Assign: "assign", ast.AugAssign: "augassign", ast.AnnAssign: "assign",
    ast.Expr: "expression", ast.If: "if", ast.While: "while", ast.For: "for",
    ast.FunctionDef: "def", ast.AsyncFunctionDef: "def", ast.ClassDef: "class",
    ast.Return: "return", ast.Import: "import", ast.ImportFrom: "import",
    ast.Break: "break", ast.Continue: "continue", ast.Pass: "pass",
    ast.Try: "try", ast.With: "with", ast.Raise: "raise", ast.Assert: "assert",
    ast.Delete: "delete", ast.Global: "global", ast.Nonlocal: "nonlocal",
}
if hasattr(ast, "TryStar"):
    _KIND[ast.TryStar] = "try"
if hasattr(ast, "Match"):
    _KIND[ast.Match] = "match"
if hasattr(ast, "TypeAlias"):
    _KIND[ast.TypeAlias] = "assign"

_COMPOUND = {"if", "while", "for", "def", "class", "try", "with", "match"}


@dataclass(frozen=True)
class LineInfo:
    line: int
    kind: str
    text: str
    test: str | None = None                      # if / while condition source
    body: tuple[int, int] | None = None          # first..last line of the body
    orelse: tuple[int, int] | None = None        # first..last line of else/elif
    is_elif: bool = False
    orelse_is_elif: bool = False                 # the else part is an "elif"
    end_line: int | None = None                  # last line of the whole statement
    target: str | None = None                    # for-loop target source
    target_names: tuple[str, ...] = ()
    iter: str | None = None                      # for-loop iterable source
    name: str | None = None                      # def / class name
    params: tuple[str, ...] = ()
    value: str | None = None                     # return value source
    call: str | None = None                      # called function in an expression statement
    contains_yield: bool = False
    statement_count: int = 1


@dataclass
class SourceAnalysis:
    lines: dict[int, LineInfo] = field(default_factory=dict)

    def get(self, line: int) -> LineInfo | None:
        return self.lines.get(line)

    def kind(self, line: int) -> str | None:
        info = self.lines.get(line)
        return info.kind if info else None


def _range(nodes: list[ast.stmt]) -> tuple[int, int] | None:
    if not nodes:
        return None
    return nodes[0].lineno, max(getattr(n, "end_lineno", n.lineno) or n.lineno for n in nodes)


def _segment(source: str, node: ast.AST | None) -> str | None:
    if node is None:
        return None
    text = ast.get_source_segment(source, node)
    if text is None:
        try:
            text = ast.unparse(node)
        except Exception:  # pragma: no cover - defensive
            return None
    return " ".join(text.split())


def _names(target: ast.AST) -> tuple[str, ...]:
    return tuple(n.id for n in ast.walk(target) if isinstance(n, ast.Name))


def _has_yield(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, (ast.Yield, ast.YieldFrom)):
            return True
        if child is not node and isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            return False
    return False


def _describe(node: ast.stmt, source: str, source_lines: list[str]) -> LineInfo:
    kind = _KIND.get(type(node), "other")
    line = node.lineno
    text = source_lines[line - 1].strip() if 0 < line <= len(source_lines) else ""
    kwargs: dict = {"end_line": getattr(node, "end_lineno", line)}
    if isinstance(node, ast.If):
        orelse_is_elif = (
            len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)
            and 0 < node.orelse[0].lineno <= len(source_lines)
            and source_lines[node.orelse[0].lineno - 1].lstrip().startswith("elif")
        )
        kwargs.update(test=_segment(source, node.test), body=_range(node.body),
                      orelse=_range(node.orelse), is_elif=text.startswith("elif"),
                      orelse_is_elif=orelse_is_elif)
    elif isinstance(node, ast.While):
        kwargs.update(test=_segment(source, node.test), body=_range(node.body), orelse=_range(node.orelse))
    elif isinstance(node, (ast.For, ast.AsyncFor)):
        kind = "for"
        kwargs.update(target=_segment(source, node.target), target_names=_names(node.target),
                      iter=_segment(source, node.iter), body=_range(node.body), orelse=_range(node.orelse))
    elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = node.args
        params = [a.arg for a in args.posonlyargs + args.args]
        if args.vararg:
            params.append("*" + args.vararg.arg)
        params += [a.arg for a in args.kwonlyargs]
        if args.kwarg:
            params.append("**" + args.kwarg.arg)
        kwargs.update(name=node.name, params=tuple(params), body=_range(node.body))
    elif isinstance(node, ast.ClassDef):
        kwargs.update(name=node.name, body=_range(node.body))
    elif isinstance(node, ast.Return):
        kwargs.update(value=_segment(source, node.value))
    elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        kwargs.update(call=_segment(source, node.value.func))
    if kind not in _COMPOUND:
        kwargs["contains_yield"] = _has_yield(node)
    return LineInfo(line=line, kind=kind, text=text, **kwargs)


def analyze_source(source: str) -> SourceAnalysis:
    """Parse ``source``. Raises ``SyntaxError`` (or ``ValueError`` for NUL bytes)."""
    tree = ast.parse(source, filename="<logicquest>", mode="exec")
    source_lines = source.splitlines()
    by_line: dict[int, list[ast.stmt]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt):
            by_line.setdefault(node.lineno, []).append(node)
    analysis = SourceAnalysis()
    for line, nodes in by_line.items():
        # Outermost statement first: a compound header owns its line
        # (``if x: y = 1`` is described as the ``if``).
        nodes.sort(key=lambda n: (n.col_offset, -(getattr(n, "end_lineno", n.lineno) or 0)))
        info = _describe(nodes[0], source, source_lines)
        if len(nodes) > 1:
            info = LineInfo(**{**info.__dict__, "statement_count": len(nodes),
                               "contains_yield": any(_has_yield(n) for n in nodes if _KIND.get(type(n)) not in _COMPOUND)})
        analysis.lines[line] = info
    return analysis
