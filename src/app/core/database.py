"""Configuración del motor asíncrono de base de datos y fábrica de sesiones.

Provee el ``AsyncEngine`` y el ``async_sessionmaker`` configurados para
PostgreSQL con ``asyncpg``, además de un generador asíncrono para inyección
de dependencias en FastAPI.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.app.core.config import get_settings

settings = get_settings()

async_engine = create_async_engine(
    url=settings.DATABASE_URL,
    echo=(settings.ENV == "development"),
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)
"""Motor asíncrono de SQLAlchemy configurado con pool de conexiones."""

AsyncSessionFactory = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
"""Fábrica de sesiones asíncronas vinculada al motor principal."""


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Generador asíncrono que provee una sesión de base de datos.

    Gestiona el ciclo de vida de la sesión: confirma la transacción si
    la operación fue exitosa, o la revierte en caso de excepción.  La
    sesión se cierra siempre al finalizar.

    Yields:
        AsyncSession: Sesión asíncrona lista para ejecutar consultas.

    Raises:
        Exception: Re-lanza cualquier excepción ocurrida durante la
            transacción después de ejecutar el rollback.
    """
    session: AsyncSession = AsyncSessionFactory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
