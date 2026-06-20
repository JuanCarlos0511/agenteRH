# -*- coding: utf-8 -*-
"""Dependencias de inyección para los endpoints de FastAPI.

Centraliza las dependencias reutilizables como la sesión de base de
datos y la verificación de API Key para endpoints protegidos.
"""

from __future__ import annotations

from typing import AsyncGenerator

from fastapi import Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.core.config import get_settings
from src.app.core.database import get_db_session


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provee una sesión de base de datos asíncrona.

    Delega la creación y el cierre de la sesión al generador definido
    en ``src.app.core.database.get_db_session``.

    Yields:
        Sesión asíncrona de SQLAlchemy lista para operaciones de BD.
    """
    async for session in get_db_session():
        yield session


async def verify_api_key(
    x_api_key: str = Header(..., alias="X-API-Key"),
) -> str:
    """Valida la API Key para endpoints protegidos.

    Compara el header ``X-API-Key`` recibido con la clave configurada
    en la variable de entorno ``BACKEND_API_KEY``. Se utiliza para
    proteger endpoints consumidos por n8n y otros servicios internos.

    Args:
        x_api_key: Valor del header ``X-API-Key`` enviado en la petición.

    Returns:
        La API Key validada.

    Raises:
        HTTPException: Si la API Key es inválida (HTTP 403).
    """
    settings = get_settings()
    if x_api_key != settings.BACKEND_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="API Key inválida",
        )
    return x_api_key
