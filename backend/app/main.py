"""LogicQuest backend entry point.

Run (from the backend/ folder):
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import visualizer
from app.core.config import Settings
from app.core.middleware import BodySizeLimitMiddleware
from app.services.visualizer_service import VisualizerService

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None, service: VisualizerService | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(
        title="LogicQuest API",
        version="0.1.0",
        description="Backend for LogicQuest. Includes the Python execution visualizer.",
    )
    app.state.settings = settings
    app.state.visualizer_service = service or VisualizerService(settings)

    # JSON escaping can at most ~6x the size of the text; leave headroom.
    max_body = 6 * (settings.max_code_chars + settings.max_stdin_chars) + 16_384
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=max_body)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )

    api = APIRouter(prefix="/api/v1")
    api.include_router(visualizer.router)
    app.include_router(api)

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok", **app.state.visualizer_service.health()}

    return app


app = create_app()
