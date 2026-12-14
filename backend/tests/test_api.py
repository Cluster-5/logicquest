"""HTTP API tests (need fastapi + httpx: pip install -r requirements-dev.txt)."""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from conftest import make_settings  # noqa: E402

from app.main import create_app  # noqa: E402
from app.services.sandbox_runner import SandboxRunner, SandboxUnavailableError  # noqa: E402
from app.services.visualizer_service import VisualizerService  # noqa: E402


@pytest.fixture(scope="module")
def client():
    settings = make_settings()
    with TestClient(create_app(settings)) as c:
        yield c


def test_trace_endpoint(client):
    res = client.post("/api/v1/visualizer/trace", json={"code": "x = 10\ny = x * 2\nprint(y)\n"})
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True and body["status"] == "ok" and body["error"] is None
    assert body["total_steps"] == 3 and body["output"] == "20\n"
    step = body["steps"][1]
    assert step["line"] == 2 and step["event"] == "line"
    assert step["stack"][0]["variables"][1] == {"name": "y", "value": {"type": "int", "repr": "20"}}
    assert step["changes"][0]["kind"] == "created"
    assert step["explanation"] == "y is created with value 20."
    assert body["schema_version"] == "1.0"


def test_trace_with_input_and_runtime_error(client):
    res = client.post("/api/v1/visualizer/trace", json={"code": "n = int(input())\nprint(10 // n)\n", "stdin": "0"})
    body = res.json()
    assert res.status_code == 200 and body["status"] == "runtime_error"
    assert body["error"]["type"] == "ZeroDivisionError" and body["error"]["line"] == 2


def test_syntax_error_is_200(client):
    body = client.post("/api/v1/visualizer/trace", json={"code": "if True print(1)"}).json()
    assert body["status"] == "syntax_error" and body["steps"] == []


def test_object_value_uses_class_key(client):
    body = client.post("/api/v1/visualizer/trace",
                       json={"code": "class A:\n    pass\na = A()\n"}).json()
    a = [v for v in body["steps"][-1]["stack"][0]["variables"] if v["name"] == "a"][0]
    assert a["value"]["class"] == "A"


def test_validation_errors(client):
    assert client.post("/api/v1/visualizer/trace", json={}).status_code == 422
    assert client.post("/api/v1/visualizer/trace", json={"code": "x=1", "extra": 1}).status_code == 422


def test_too_large(client):
    res = client.post("/api/v1/visualizer/trace", json={"code": "x = 1\n" * 4000})
    assert res.status_code == 413 and res.json()["code"] == "input_too_large"


def test_body_size_middleware(client):
    res = client.post("/api/v1/visualizer/trace", content=b"{" + b" " * 500_000 + b"}",
                      headers={"content-type": "application/json"})
    assert res.status_code == 413


def test_limits_endpoint(client):
    body = client.get("/api/v1/visualizer/limits").json()
    assert body["max_steps"] == 500 and "math" in body["allowed_modules"] and "os" not in body["allowed_modules"]


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["sandbox_backend"] == "local"


def test_sandbox_unavailable_is_503():
    class Broken(SandboxRunner):
        def run(self, code, stdin):
            raise SandboxUnavailableError("docker is down")

    settings = make_settings()
    app = create_app(settings, VisualizerService(settings, Broken(settings)))
    with TestClient(app) as c:
        res = c.post("/api/v1/visualizer/trace", json={"code": "x = 1"})
    assert res.status_code == 503 and res.json()["code"] == "sandbox_unavailable"


def test_cors_allows_frontend(client):
    res = client.options("/api/v1/visualizer/trace", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    assert res.headers.get("access-control-allow-origin") == "http://localhost:3000"
