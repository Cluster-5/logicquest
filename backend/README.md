# LogicQuest backend: Python Execution Visualizer

FastAPI service that runs a student's Python program **once** inside an isolated
Docker sandbox and returns a complete step-by-step execution trace: every
executed line, a call-stack snapshot of variables, variable changes, output,
and a plain-English explanation of each step. The frontend plays the trace back
(Play / Pause / Next / Previous / Restart / slider) without re-running anything.

* API, trace schema, security model, frontend notes: [`docs/VISUALIZER.md`](docs/VISUALIZER.md)
* Real example responses: [`docs/examples/`](docs/examples/)
* Interactive API docs while the server runs: <http://localhost:8000/docs>

## Layout

```
backend/
├── app/
│   ├── main.py                    FastAPI app factory, CORS, body-size limit, /health
│   ├── core/config.py             settings from LOGICQUEST_* environment variables
│   ├── core/middleware.py         rejects oversized request bodies
│   ├── api/v1/visualizer.py       POST /api/v1/visualizer/trace, GET /api/v1/visualizer/limits
│   ├── schemas/trace.py           request/response models (the trace JSON schema)
│   └── services/
│       ├── visualizer_service.py  validate -> analyse -> sandbox -> build trace
│       ├── source_analysis.py     AST: what kind of statement each line is
│       ├── sandbox_runner.py      Docker runner (production) + local runner (dev only)
│       ├── trace_builder.py       raw events -> steps, diffs, conditions, loops
│       └── explanations.py        explanation sentences and error hints
├── sandbox/
│   ├── tracer.py                  runs INSIDE the container (sys.settrace engine, stdlib only)
│   └── Dockerfile                 sandbox image (python:3.12-slim + tracer.py)
├── tests/                         pytest suite (engine, API, Docker isolation)
└── docs/
```

## Run it locally (Windows / PowerShell)

Requirements (all free): Python 3.12, Docker Desktop (WSL 2 backend).

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 1. Build the sandbox image (once, and again whenever sandbox/tracer.py changes)
docker build -t logicquest-python-sandbox:latest sandbox

# 2. Start the API
uvicorn app.main:app --reload --port 8000
```

Check it works:

```powershell
Invoke-RestMethod http://localhost:8000/health
$body = @{ code = "x = 10`ny = x * 2`nprint(y)`n" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/visualizer/trace -ContentType "application/json" -Body $body
```

(macOS/Linux: same commands with `python3.12 -m venv .venv` and `source .venv/bin/activate`.)

### Without Docker (development only)

If Docker isn't available on your machine, you can run the tracer as a plain
subprocess. **This has no isolation**: never use it with code from other
people, and never deploy it.

```powershell
$env:LOGICQUEST_SANDBOX_BACKEND = "local"
$env:LOGICQUEST_ALLOW_UNSAFE_LOCAL_SANDBOX = "1"
uvicorn app.main:app --reload --port 8000
```

On Windows the local mode also has no memory limit. Timeouts still work.

## Tests

```powershell
pytest                                    # engine + API tests (local runner, no Docker needed)
$env:LOGICQUEST_TEST_DOCKER = "1"; pytest # also runs the real container isolation tests
```

| file | covers |
|------|--------|
| `tests/test_execution_trace.py` | assignments, line tracking, snapshots, updates, if/elif/else, for/while, nested loops, break/continue, functions, scope, recursion, generators, classes, runtime/syntax/indentation errors, input(), step/time/output/memory/trace limits, value serialisation, aliases, cycles, UTF-16 output offsets, backward replay |
| `tests/test_units.py` | AST analysis, trace builder, Docker command flags, output cap, hard timeout, error mapping |
| `tests/test_api.py` | HTTP contract, status codes, validation, body-size limit, CORS, /limits, /health |
| `tests/test_docker_sandbox.py` | real container: no network, read-only FS, non-root, escape attempt, fork bomb, CPU and memory kills, no leftover containers |

## Configuration (environment variables)

| variable | default | |
|----------|---------|-|
| `LOGICQUEST_SANDBOX_BACKEND` | `docker` | `docker` or `local` (dev only) |
| `LOGICQUEST_ALLOW_UNSAFE_LOCAL_SANDBOX` | `0` | must be `1` to use `local` |
| `LOGICQUEST_SANDBOX_IMAGE` | `logicquest-python-sandbox:latest` | |
| `LOGICQUEST_DOCKER_RUNTIME` | *(empty)* | `runsc` to use gVisor (recommended in production) |
| `LOGICQUEST_DOCKER_BINARY` | `docker` | |
| `LOGICQUEST_CONTAINER_CPUS` | `0.5` | CPU share per run |
| `LOGICQUEST_CONTAINER_PIDS` | `32` | process limit per run |
| `LOGICQUEST_MAX_STEPS` | `2000` | |
| `LOGICQUEST_TIMEOUT_SECONDS` | `5` | wall-clock budget for the program |
| `LOGICQUEST_MEMORY_MB` | `256` | |
| `LOGICQUEST_MAX_OUTPUT_CHARS` | `20000` | |
| `LOGICQUEST_MAX_TRACE_CHARS` | `8000000` | size cap for the raw trace |
| `LOGICQUEST_MAX_CODE_CHARS` / `LOGICQUEST_MAX_STDIN_CHARS` | `20000` / `10000` | |
| `LOGICQUEST_MAX_CONCURRENT_RUNS` | `4` | sandboxes running at the same time |
| `LOGICQUEST_CORS_ORIGINS` | `http://localhost:3000` | comma-separated |

## Dependencies

Runtime: `fastapi`, `uvicorn[standard]`, `pydantic` (v2). Dev: `pytest`, `httpx`.
The sandbox image is plain `python:3.12-slim`. The tracer uses the standard
library only. Everything is free and open source.

## Future improvements

* Pool of pre-started containers, to remove the per-run startup cost.
* gVisor (`runsc`) as the default runtime in production.
* Interactive `input()` (pause the trace and ask the student).
* Track object identity across steps, for arrows like Python Tutor's.
* Reuse the same sandbox for running challenge test cases ("2 / 5 PASSED").
* Authentication and per-user rate limits, once the team's auth service exists.
