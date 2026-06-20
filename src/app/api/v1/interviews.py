# -*- coding: utf-8 -*-
"""Endpoints para gestión y consulta de entrevistas.

Proporciona operaciones de listado, detalle y cierre manual de
entrevistas, protegidas con API Key.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.api.deps import verify_api_key
from src.app.core.database import get_db_session
from src.app.core.logging_config import get_logger
from src.app.models.interview import InterviewStatus
from src.app.repositories.interview_repo import InterviewRepository
from src.app.schemas.interview_schema import (
    ChatMessageResponse,
    InterviewCloseRequest,
    InterviewDetailResponse,
    InterviewResponse,
)
from src.app.services.interview_service import InterviewService

logger = get_logger("interviews_api")

router = APIRouter(
    prefix="/interviews",
    tags=["Entrevistas"],
    dependencies=[Depends(verify_api_key)],
)


@router.get("/", response_model=list[InterviewResponse])
async def list_interviews(
    status: str | None = Query(
        default=None,
        description="Filtrar por estado (EN_PROCESO, CONCLUIDA, TIMEOUT, ABANDONADA)",
    ),
    vacancy_id: uuid.UUID | None = Query(
        default=None,
        description="Filtrar por ID de vacante",
    ),
    session: AsyncSession = Depends(get_db_session),
) -> list[InterviewResponse]:
    """Lista entrevistas con filtros opcionales.

    Permite filtrar por estado y/o vacante asociada. Si no se
    proporcionan filtros, retorna todas las entrevistas.

    Args:
        status: Estado de la entrevista para filtrar (opcional).
        vacancy_id: ID de la vacante para filtrar (opcional).
        session: Sesión de base de datos inyectada.

    Returns:
        Lista de entrevistas serializadas.

    Raises:
        HTTPException: Si el valor de ``status`` no es válido (HTTP 400).
    """
    # Validar el estado si fue proporcionado
    if status is not None:
        try:
            InterviewStatus(status)
        except ValueError:
            valid_values = [s.value for s in InterviewStatus]
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Estado inválido: '{status}'. "
                    f"Valores válidos: {valid_values}"
                ),
            )

    repo = InterviewRepository(session)
    interviews = await repo.get_by_filters(
        status=status,
        vacancy_id=vacancy_id,
    )

    return [InterviewResponse.model_validate(i) for i in interviews]


@router.get("/{interview_id}", response_model=InterviewDetailResponse)
async def get_interview(
    interview_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
) -> InterviewDetailResponse:
    """Obtiene el detalle completo de una entrevista, incluyendo el historial de chat.

    Args:
        interview_id: Identificador único de la entrevista.
        session: Sesión de base de datos inyectada.

    Returns:
        Detalle de la entrevista con historial de mensajes.

    Raises:
        HTTPException: Si la entrevista no existe (HTTP 404).
    """
    repo = InterviewRepository(session)

    interview = await repo.get_by_id(interview_id)
    if interview is None:
        raise HTTPException(
            status_code=404,
            detail=f"Entrevista no encontrada: {interview_id}",
        )

    chat_history = await repo.get_chat_history(interview_id=interview_id)

    messages = [
        ChatMessageResponse.model_validate(msg) for msg in chat_history
    ]

    # Construir la respuesta de detalle con los mensajes incluidos
    interview_data = InterviewResponse.model_validate(interview)

    return InterviewDetailResponse(
        **interview_data.model_dump(),
        messages=messages,
    )


@router.post("/{interview_id}/close", response_model=InterviewResponse)
async def close_interview(
    interview_id: uuid.UUID,
    request: InterviewCloseRequest,
    session: AsyncSession = Depends(get_db_session),
) -> InterviewResponse:
    """Cierra manualmente una entrevista.

    Permite cerrar una entrevista proporcionando un motivo válido
    de cierre. Valida la transición de estados y, si aplica,
    dispara las notificaciones correspondientes.

    Args:
        interview_id: Identificador único de la entrevista.
        request: Cuerpo con el motivo del cierre.
        session: Sesión de base de datos inyectada.

    Returns:
        Entrevista actualizada serializada.

    Raises:
        HTTPException: Si la entrevista no existe (HTTP 404) o la
                       transición no es válida (HTTP 400).
    """
    service = InterviewService(session)

    try:
        interview = await service.close_interview(
            interview_id=interview_id,
            reason=request.reason,
        )
    except ValueError as exc:
        error_message = str(exc)
        if "no encontrada" in error_message:
            raise HTTPException(status_code=404, detail=error_message) from exc
        raise HTTPException(status_code=400, detail=error_message) from exc

    logger.info(
        "Entrevista cerrada vía API",
        interview_id=str(interview_id),
        reason=request.reason,
    )

    return InterviewResponse.model_validate(interview)
