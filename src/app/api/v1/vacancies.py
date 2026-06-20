# -*- coding: utf-8 -*-
"""Endpoints CRUD para gestión de vacantes.

Proporciona operaciones completas de creación, lectura, actualización
y eliminación de vacantes, protegidas con API Key.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.api.deps import verify_api_key
from src.app.core.database import get_db_session
from src.app.core.logging_config import get_logger
from src.app.repositories.vacancy_repo import VacancyRepository
from src.app.schemas.vacancy_schema import VacancyCreate, VacancyResponse, VacancyUpdate

logger = get_logger("vacancies_api")

router = APIRouter(
    prefix="/vacancies",
    tags=["Vacantes"],
    dependencies=[Depends(verify_api_key)],
)


@router.get("/", response_model=list[VacancyResponse])
async def list_vacancies(
    session: AsyncSession = Depends(get_db_session),
) -> list[VacancyResponse]:
    """Lista todas las vacantes registradas en el sistema.

    Retorna la lista completa de vacantes sin filtros, incluyendo
    tanto abiertas como cerradas.

    Args:
        session: Sesión de base de datos inyectada.

    Returns:
        Lista de vacantes serializadas.
    """
    repo = VacancyRepository(session)
    vacancies = await repo.list_all()

    return [VacancyResponse.model_validate(v) for v in vacancies]


@router.post("/", response_model=VacancyResponse, status_code=201)
async def create_vacancy(
    data: VacancyCreate,
    session: AsyncSession = Depends(get_db_session),
) -> VacancyResponse:
    """Crea una nueva vacante.

    Recibe los datos de la vacante y la registra en el sistema con
    estado ``ABIERTA`` por defecto.

    Args:
        data: Datos de la vacante a crear.
        session: Sesión de base de datos inyectada.

    Returns:
        Vacante creada serializada.
    """
    repo = VacancyRepository(session)

    vacancy = await repo.create(
        title=data.title,
        description=data.description,
        raw_requirements=data.raw_requirements,
    )

    logger.info(
        "Vacante creada",
        vacancy_id=str(vacancy.id),
        title=vacancy.title,
    )

    return VacancyResponse.model_validate(vacancy)


@router.get("/{vacancy_id}", response_model=VacancyResponse)
async def get_vacancy(
    vacancy_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
) -> VacancyResponse:
    """Obtiene una vacante específica por su identificador.

    Args:
        vacancy_id: Identificador único de la vacante.
        session: Sesión de base de datos inyectada.

    Returns:
        Vacante encontrada serializada.

    Raises:
        HTTPException: Si la vacante no existe (HTTP 404).
    """
    repo = VacancyRepository(session)
    vacancy = await repo.get_by_id(vacancy_id)

    if vacancy is None:
        raise HTTPException(
            status_code=404,
            detail=f"Vacante no encontrada: {vacancy_id}",
        )

    return VacancyResponse.model_validate(vacancy)


@router.put("/{vacancy_id}", response_model=VacancyResponse)
async def update_vacancy(
    vacancy_id: uuid.UUID,
    data: VacancyUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> VacancyResponse:
    """Actualiza una vacante existente.

    Solo actualiza los campos proporcionados en el cuerpo de la
    solicitud; los campos omitidos o ``None`` se mantienen sin cambios.

    Args:
        vacancy_id: Identificador único de la vacante.
        data: Campos a actualizar.
        session: Sesión de base de datos inyectada.

    Returns:
        Vacante actualizada serializada.

    Raises:
        HTTPException: Si la vacante no existe (HTTP 404).
    """
    repo = VacancyRepository(session)
    vacancy = await repo.get_by_id(vacancy_id)

    if vacancy is None:
        raise HTTPException(
            status_code=404,
            detail=f"Vacante no encontrada: {vacancy_id}",
        )

    # Construir diccionario solo con campos proporcionados
    update_data = data.model_dump(exclude_unset=True)

    updated_vacancy = await repo.update(vacancy, **update_data)

    logger.info(
        "Vacante actualizada",
        vacancy_id=str(vacancy_id),
        fields_updated=list(update_data.keys()),
    )

    return VacancyResponse.model_validate(updated_vacancy)


@router.delete("/{vacancy_id}", status_code=204)
async def delete_vacancy(
    vacancy_id: uuid.UUID,
    session: AsyncSession = Depends(get_db_session),
) -> None:
    """Elimina una vacante del sistema.

    Esta operación es irreversible. Las entrevistas asociadas
    se manejan según la política de cascada definida en el modelo.

    Args:
        vacancy_id: Identificador único de la vacante.
        session: Sesión de base de datos inyectada.

    Raises:
        HTTPException: Si la vacante no existe (HTTP 404).
    """
    repo = VacancyRepository(session)
    vacancy = await repo.get_by_id(vacancy_id)

    if vacancy is None:
        raise HTTPException(
            status_code=404,
            detail=f"Vacante no encontrada: {vacancy_id}",
        )

    await repo.delete(vacancy)

    logger.info(
        "Vacante eliminada",
        vacancy_id=str(vacancy_id),
    )
