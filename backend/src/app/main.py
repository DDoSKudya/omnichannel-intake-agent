from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai_chat.router import router as ai_chat_router
from app.analysis.ollama_runtime import sync_ollama_on_startup
from app.core.config import settings
from app.core.db import engine, session_scope
from app.core.db_middleware import db_session_middleware
from app.core.logging import configure_logging
from app.core.migrate import run_migrations
from app.health.router import router as health_router
from app.intake.attachment_router import router as attachment_router
from app.intake.router import router as intake_router
from app.settings.router import router as settings_router
from app.settings.runtime import get_runtime_settings
from app.text_channel.router import router as text_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    run_migrations()
    with session_scope():
        runtime = get_runtime_settings()
        sync_ollama_on_startup(
            provider=runtime.ai_provider,
            base_url=runtime.ollama_base_url,
            model=runtime.ollama_model,
        )
    yield
    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Omnichannel Intake Agent",
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        lifespan=lifespan,
    )
    app.middleware("http")(db_session_middleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(intake_router, prefix="/api/v1")
    app.include_router(attachment_router, prefix="/api/v1")
    app.include_router(text_router, prefix="/api/v1")
    app.include_router(ai_chat_router, prefix="/api/v1")
    app.include_router(settings_router, prefix="/api/v1")
    return app


app = create_app()
