# Python Execution Visualizer: backend design, API and trace schema

This document is for backend and frontend developers. For setup, see
[`../README.md`](../README.md).

## 1. Architecture

The visualizer records first and plays back later. The program runs **once** on
the server. The response holds every step with a full snapshot of the state at
that step, so Next, Previous, Restart, Play and the slider are just changes to
an index on the frontend. Nothing is re-run.

```
POST /api/v1/visualizer/trace
        |
        v
VisualizerService.trace()            app/services/visualizer_service.py
  1. normalise newlines, check sizes
  2. AST analysis (no execution)     app/services/source_analysis.py
     -> syntax errors return here, without starting a sandbox
  3. run tracer in the sandbox       app/services/sandbox_runner.py
        |   docker run --rm --init --network none --read-only ...
        |   +--------------------------------------------------+
        |   | sandbox/tracer.py (runs inside the container)    |
        |   |  sys.settrace -> call / line / return / exception|
        |   |  snapshot of the user call stack after each line |
        |   |  safe value encoder, capped stdout, input()      |
        |   +--------------------------------------------------+
        |   raw JSON on stdout (read with a byte cap, then validated)
        v
  4. trace_builder.build_response()  app/services/trace_builder.py
     merge "return x" lines, variable diffs, if/while results,
     loop iteration numbers, explanations (explanations.py)
        |
        v
TraceResponse JSON                   app/schemas/trace.py
```

### Step semantics ("after" snapshots)

`sys.settrace` fires a `line` event *before* a line runs. The tracer keeps one
*pending* line per frame and records it when the next event happens in that
frame. So **step N means: line `N.line` has just finished, and `N.stack` is
the state it left behind.** That is what the LogicQuest mock-up shows
("STEP 14 OF 17, line 6 NOW, n CHANGED, was 1"). The real Palindrome trace in
`examples/palindrome_trace.json` has exactly that at step 14.

* `if` / `while` header steps: the condition result comes from where
  execution went next (into the body or not). One-line compound statements
  (`if x: y()`) cannot be decided this way, so they get no condition info
  rather than a guess.
* `for` header steps: the loop variable already holds the next item.
* A `return x` line is merged into the `return` step that follows it, so it
  is shown once.
* Generator expressions, lambdas and comprehensions are not stepped into.
  Functions they call still are.

## 2. API

### `POST /api/v1/visualizer/trace`

Request:

```json
{ "code": "n = int(input())\nprint(n * 2)\n", "stdin": "21" }
```

| field   | type   | notes                                                       |
|---------|--------|-------------------------------------------------------------|
| `code`  | string | required, at most `LOGICQUEST_MAX_CODE_CHARS` (default 20 000) |
| `stdin` | string | optional; `input()` reads it one line at a time              |

Responses:

| status | meaning |
|--------|---------|
| 200 | A trace. **Program errors are 200 too**: check `status` (`syntax_error`, `runtime_error`, `timeout`, ...). |
| 413 | Code or stdin too long: `{"code": "input_too_large", "message": ...}` |
| 422 | Malformed request body (FastAPI validation) |
| 502 | `sandbox_failure`: the sandbox returned something unusable |
| 503 | `sandbox_unavailable` (Docker or image missing) or `server_busy` (has `Retry-After`) |

Fields that would be `null` are **left out** of the response, except the
top-level `error`, which is always present.

### `GET /api/v1/visualizer/limits`

Returns the limits and the importable modules, for showing in the UI:

```json
{ "max_steps": 2000, "timeout_seconds": 5.0, "max_output_chars": 20000, "memory_mb": 256,
  "max_code_chars": 20000, "max_stdin_chars": 10000,
  "allowed_modules": ["abc", "array", "bisect", "...", "typing"],
  "interactive_input": false, "input_note": "..." }
```

### `GET /health`

`{"status": "ok", "sandbox_backend": "docker", "sandbox_ready": true, "detail": "ok"}`

## 3. Trace schema (`schema_version` "1.0")

Pydantic source of truth: `app/schemas/trace.py`. Full real responses:
`docs/examples/*.json`.

### TraceResponse

| field | type | description |
|-------|------|-------------|
| `schema_version` | string | `"1.0"` |
| `success` | bool | `true` only when `status == "ok"` |
| `status` | enum | `ok`, `syntax_error`, `runtime_error`, `timeout`, `step_limit`, `output_limit`, `memory_limit`, `trace_limit` |
| `language` | `"python"` | |
| `python_version` | string? | Python version inside the sandbox |
| `total_steps` | int | `== steps.length` |
| `truncated` | bool | execution stopped early by a limit; the steps so far are still valid |
| `output` | string | everything the program printed (stdout and stderr together) |
| `steps` | Step[] | in execution order |
| `error` | TraceError \| null | |
| `limits` | object | `max_steps`, `timeout_seconds`, `max_output_chars`, `memory_mb` |

### Step

| field | type | description |
|-------|------|-------------|
| `step` | int | 1-based index (`steps[i].step == i + 1`) |
| `line` | int | line to highlight |
| `event` | enum | `line` (a line finished), `call` (function entered; `line` = `def` line), `return` (function returning), `exception` (an exception was raised or arrived here) |
| `frame_id` | int | which frame the step belongs to (unique per function call) |
| `function` | string | `<module>` or the function's qualified name, e.g. `Solution.twoSum` |
| `stack` | Frame[] | full user call stack, global frame first, current frame last |
| `changes` | Change[] | what changed since the previous step |
| `output_length` | int | length of `output` printed so far, in **UTF-16 code units**, so `output.slice(0, step.output_length)` in JavaScript is exact even with emoji |
| `explanation` | string | one or two plain-English sentences |
| `detail` | StepDetail | structured data behind the explanation |

### Frame

| field | type | description |
|-------|------|-------------|
| `frame_id` | int | |
| `function` | string | |
| `line` | int | current line of that frame (a call site for outer frames) |
| `is_global` | bool | |
| `parameters` | string[]? | function frames only, e.g. `["a", "b", "*args"]` |
| `variables` | `{name, value: Value}[]` | in definition order. Dunder names are hidden; imported modules, functions and classes appear with their own `type`. |

### Change

`{ frame_id, name, kind: "created" | "updated" | "removed", before?: Value, after?: Value }`.
For the "CHANGED, was 1" badge, show `before.repr`.

### StepDetail

| field | when |
|-------|------|
| `statement` | AST kind of the line: `assign`, `augassign`, `expression`, `if`, `while`, `for`, `def`, `class`, `return`, `import`, `break`, `continue`, `pass`, `try`, `with`, `raise`, `assert`, `delete`, `global`, ... |
| `condition` | `{source: "n > 0", result: true}` on `if` / `elif` / `while` headers |
| `loop` | `{kind: "for"\|"while", iteration: 3, continues: true}`; `iteration` is absent and `continues` false when the loop ends |
| `call` | `call` steps: `{function, arguments: [{name, value}], resumed}`; `resumed` is true when a generator continues |
| `return_value` | `return` steps |
| `generator` | `return` step that is a `yield` |
| `unwinding` | `return` step caused by an unhandled exception leaving the function |
| `exception` | `exception` steps: `{type, message}` |

### Value

Every value has `type` and a display string `repr` (at most 200 characters).
User-defined `__repr__` / `__str__` are **never** called, and no memory
addresses are shown.

| `type` | extra fields |
|--------|--------------|
| `none`, `bool`, `int`, `float`, `complex`, `range` | none (`repr` is exact; very large ints say how many digits they have) |
| `str`, `bytes`, `bytearray` | `length`; `repr` includes quotes and is cut at 200 characters |
| `list`, `tuple`, `set`, `frozenset` | `ref`, `length`, `items: Value[]`, `truncated?`; `class` for `deque` |
| `dict` | `ref`, `length`, `entries: {key, value}[]`, `truncated?`; `class` for `Counter` / `OrderedDict` / `defaultdict` |
| `object` | instance of a class defined in the program: `ref`, `class`, `attributes: {name, value}[]` |
| `alias` | `ref` and `repr`: the same object appears earlier in this step's snapshot (shared list, or a cycle) |
| `function`, `builtin_function`, `method`, `class`, `module`, `exception`, `other` | `repr` only (`class` on `other` / `exception`) |

Limits: nesting depth 4, 50 items per container (then `truncated: true`).
`ref` numbers are only meaningful **within one step** (they let the UI draw
"b is the same list as a"). Compare values across steps by content, not by `ref`.

### TraceError

| field | description |
|-------|-------------|
| `kind` | `syntax`, `runtime`, `limit` |
| `type` | e.g. `ZeroDivisionError`, `IndentationError`, `StepLimitExceeded`, `TimeLimitExceeded`, `OutputLimitExceeded`, `MemoryError`, `TraceTooLarge` |
| `message` | Python's message (or ours for limits) |
| `line`, `column` | where it happened, if known |
| `step` | step where the exception was **raised** (not where it ended the program) |
| `hint` | short student-friendly hint, when we have one |

## 4. Notes for the frontend

* Keep one `currentStep` index (0-based). Everything else is derived from
  `steps[currentStep]`: the Monaco highlight (`line`), the variable panel
  (`stack`), the badges (`changes`), the explanation, the output
  (`output.slice(0, output_length)`) and the progress (`step / total_steps`).
* Monaco: keep the ids returned by `editor.deltaDecorations(oldIds, newIds)`
  (or use a decorations collection) so the previous highlight is removed.
  Call `revealLineInCenterIfOutsideViewport(line)`.
* Play: a single `setInterval` stored in a ref; clear it before starting and
  when `currentStep === total_steps - 1`.
* If `status !== "ok"`, still allow stepping through `steps`. Show `error`,
  and jump to `error.step` if it is set.
* If the code is edited after a run, the trace is stale. Clear it, or show
  "code changed, run again".
* `steps` can be empty (empty program, syntax error, or a run stopped before
  its first step). Show an empty state, not "Step 1 of 0".

## 5. Security model

The user's code is **never** run in the API process. In production every run
gets a new Docker container, started with:

| flag | why |
|------|-----|
| `--network none` | no internet or LAN access |
| `--read-only` + `--tmpfs /tmp:noexec,nosuid,size=16m` | no writes except a small non-executable /tmp |
| `--user 65534:65534` | runs as `nobody`, not root |
| `--cap-drop ALL`, `--security-opt no-new-privileges` | no Linux capabilities, no privilege escalation |
| `--memory` = `--memory-swap` | hard RAM limit, no swap |
| `--cpus`, `--pids-limit` | CPU share; blocks fork bombs |
| `--ulimit nofile / fsize` | file-descriptor and file-size limits |
| `--init` | tiny PID 1, so CPU-limit signals and zombie reaping work |
| `--rm`, `--log-driver none` | nothing left behind |
| no `-v` volume mounts | the container sees nothing from the host |

Inside the container the tracer also sets rlimits (address space, CPU time,
file size), a wall-clock timer, a step limit, an output cap and a trace-size
cap. The host has a hard timeout, after which it `docker kill`s the
container, and it reads at most N bytes of output, which it validates with
Pydantic before using it.

The import allow-list and the blocked builtins (`open`, `eval`, `exec`, ...)
make error messages clearer and add **defence in depth only**. They can be
bypassed with Python introspection, and `tests/test_docker_sandbox.py` does
exactly that to prove the container still blocks file writes, network,
root and fork bombs.

For a stronger boundary (recommended before opening this to the public
internet), run the containers under gVisor:
`LOGICQUEST_DOCKER_RUNTIME=runsc`.

The API server needs access to the Docker daemon. That is powerful, so run
the API on a dedicated host or VM, never on a machine that holds other
secrets.

## 6. Known limitations

* `input()` is not interactive. All input is sent up front in `stdin`. Running
  out of input raises `EOFError` with a clear message.
* No threads, files, network or third-party packages (by design).
* Lambdas, comprehensions and generator expressions run as one step.
* `if` / `while` / `for` written on a single line get no condition or loop info.
* Code stuck inside a single C call (e.g. `sum(range(10**12))`) returns
  `timeout` with **no** partial trace, because the sandbox has to be killed.
* Deep recursion makes snapshots large (every frame, every step); such runs
  stop with `trace_limit`.
* Aliases (`ref`) are tracked within a step, not across steps.
* Each run starts a container, which costs about 0.3 to 1.5 s depending on
  the host. A pool of pre-warmed containers would cut this; see the README
  for future work.
