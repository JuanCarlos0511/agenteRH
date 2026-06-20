"""Modelo ORM de vacantes laborales.

Mapea la tabla ``vacancies`` que contiene las posiciones abiertas junto
con sus requisitos almacenados en formato JSONB para máxima flexibilidad.
"""

import enum
import uuid
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Enum, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class VacancyStatus(str, enum.Enum):
    """Estados posibles de una vacante.

    Attributes:
        ABIERTA: La vacante acepta candidatos activamente.
        CERRADA: La vacante ya no acepta nuevos candidatos.
    """

    ABIERTA = "ABIERTA"
    CERRADA = "CERRADA"


class Vacancy(Base):
    """Representación ORM de una vacante laboral.

    Attributes:
        id: Identificador único UUID generado en el servidor.
        title: Título de la posición (máx. 100 caracteres).
        description: Descripción detallada de la vacante.
        raw_requirements: Requisitos en formato JSONB sin esquema fijo.
        status: Estado actual de la vacante (ABIERTA o CERRADA).
        created_at: Marca temporal de creación.
        updated_at: Marca temporal de última actualización.
    """

    __tablename__ = "vacancies"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    title: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    raw_requirements: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )
    status: Mapped[VacancyStatus] = mapped_column(
        Enum(VacancyStatus, name="vacancy_status", native_enum=True),
        nullable=False,
        default=VacancyStatus.ABIERTA,
        server_default=text("'ABIERTA'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=text("NOW()"),
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        nullable=True,
        onupdate=text("NOW()"),
        server_default=text("NOW()"),
    )

    def __repr__(self) -> str:
        """Representación legible de la vacante para depuración."""
        return (
            f"<Vacancy(id={self.id!s}, title={self.title!r}, "
            f"status={self.status.value})>"
        )
