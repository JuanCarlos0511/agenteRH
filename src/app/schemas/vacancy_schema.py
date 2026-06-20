"""Esquemas Pydantic v2 para operaciones CRUD de vacantes.

Define los modelos de validación de datos para la creación,
actualización y respuesta de vacantes en el sistema de reclutamiento.
"""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Valores válidos del enum VacancyStatus en la base de datos
_VALID_VACANCY_STATUSES: set[str] = {"ABIERTA", "CERRADA"}


class VacancyCreate(BaseModel):
    """Esquema de entrada para crear una nueva vacante.

    Attributes:
        title: Título del puesto (máx. 100 caracteres).
        description: Descripción completa del puesto (Job Description).
        raw_requirements: Estructura JSON con las habilidades y requisitos
            clave extraídos de la descripción del puesto.
    """

    title: str = Field(..., max_length=100, description="Título del puesto")
    description: str = Field(..., description="Descripción completa del puesto")
    raw_requirements: dict[str, Any] = Field(
        ..., description="Habilidades clave extraídas en formato JSON"
    )


class VacancyUpdate(BaseModel):
    """Esquema de entrada para actualizar una vacante existente.

    Todos los campos son opcionales; solo se actualizan los campos
    que se envían en el request body.

    Attributes:
        title: Nuevo título del puesto (máx. 100 caracteres).
        description: Nueva descripción del puesto.
        raw_requirements: Nueva estructura JSON de requisitos.
        status: Nuevo estado de la vacante ('ABIERTA' o 'CERRADA').
    """

    title: str | None = Field(None, max_length=100, description="Título del puesto")
    description: str | None = Field(None, description="Descripción del puesto")
    raw_requirements: dict[str, Any] | None = Field(
        None, description="Habilidades clave en formato JSON"
    )
    status: str | None = Field(
        None, description="Estado de la vacante: 'ABIERTA' o 'CERRADA'"
    )

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        """Valida que el estado proporcionado sea un valor válido de VacancyStatus.

        Args:
            value: Valor de estado a validar.

        Returns:
            El valor validado en mayúsculas, o None si no se proporcionó.

        Raises:
            ValueError: Si el valor no corresponde a un estado válido.
        """
        if value is None:
            return value
        normalized: str = value.upper()
        if normalized not in _VALID_VACANCY_STATUSES:
            raise ValueError(
                f"Estado inválido: '{value}'. "
                f"Los valores permitidos son: {', '.join(sorted(_VALID_VACANCY_STATUSES))}"
            )
        return normalized


class VacancyResponse(BaseModel):
    """Esquema de respuesta para una vacante.

    Utiliza `from_attributes=True` para permitir la serialización
    directa desde instancias de SQLAlchemy ORM.

    Attributes:
        id: Identificador único de la vacante.
        title: Título del puesto.
        description: Descripción completa del puesto.
        raw_requirements: Estructura JSON de requisitos extraídos.
        status: Estado actual de la vacante.
        created_at: Fecha y hora de creación.
        updated_at: Fecha y hora de la última actualización.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    raw_requirements: dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime
