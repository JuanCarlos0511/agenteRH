# -*- coding: utf-8 -*-
"""Punto de entrada principal de la aplicación FastAPI.

Configura la aplicación, los middleware, el ciclo de vida (lifespan),
los routers de la API y el endpoint de health check.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.app.api.v1 import interviews, vacancies, webhooks
from src.app.core.config import get_settings
from src.app.core.database import async_engine
from src.app.core.logging_config import get_logger, setup_logging
from src.app.models.base import Base

# Importar todos los modelos para que Base.metadata los registre
from src.app.models.candidate import Candidate  # noqa: F401
from src.app.models.chat_message import ChatMessage  # noqa: F401
from src.app.models.interview import Interview  # noqa: F401
from src.app.models.vacancy import Vacancy  # noqa: F401

# ──────────────────────────────────────────────
# Configuración global
# ──────────────────────────────────────────────
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Gestiona el ciclo de vida de la aplicación.

    Al iniciar:
        - Configura el sistema de logging estructurado.
        - Crea las tablas de la base de datos si no existen (MVP).
        - Registra el arranque exitoso.

    Al finalizar:
        - Libera la conexión del engine de base de datos.
        - Registra la detención de la aplicación.
    """
    setup_logging()
    logger = get_logger("main")

    logger.info(
        "Iniciando aplicación",
        app_name=settings.APP_NAME,
        version="1.0.0",
    )

    # Inicializar cliente HTTP global para reutilizar sockets
    async_client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
    app.state.http_client = async_client

    # Crear tablas automáticamente (estrategia MVP)
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Tablas de base de datos verificadas")

    yield

    # Limpieza al detener
    await async_client.aclose()
    await async_engine.dispose()
    logger.info("Aplicación detenida")


# ──────────────────────────────────────────────
# Instancia de la aplicación
# ──────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Backend orquestador para el sistema de reclutamiento basado en IA. "
        "Gestiona entrevistas automatizadas vía WhatsApp, integrando un "
        "modelo de lenguaje (Hermes/Ollama) para conducir entrevistas "
        "técnicas y n8n para orquestación de procesos post-entrevista."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ──────────────────────────────────────────────
# Middleware
# ──────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────
# Routers
# ──────────────────────────────────────────────
app.include_router(webhooks.router, prefix="/api/v1")
app.include_router(vacancies.router, prefix="/api/v1")
app.include_router(interviews.router, prefix="/api/v1")


# ──────────────────────────────────────────────
# Endpoints de sistema
# ──────────────────────────────────────────────
@app.get("/health", tags=["Sistema"])
async def health_check() -> dict[str, str]:
    """Endpoint de verificación de salud de la aplicación.

    Retorna el estado actual del servicio, el nombre de la aplicación
    y la versión. Utilizado por balanceadores de carga, monitores y
    herramientas de orquestación.

    Returns:
        Diccionario con estado, nombre de la aplicación y versión.
    """
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": "1.0.0",
    }
