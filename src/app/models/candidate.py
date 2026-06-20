"""Modelo ORM del candidato en el proceso de reclutamiento.

Mapea la tabla ``candidates`` que almacena la información de contacto
básica de cada persona que interactúa con el sistema vía WhatsApp.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, text
from sqlalchemy.orm import Mapped, mapped_column

from src.app.models.base import Base


class Candidate(Base):
    """Representación ORM de un candidato.

    Attributes:
        id: Identificador único UUID generado en el servidor.
        phone: Número de teléfono en formato internacional (único).
        full_name: Nombre completo del candidato (opcional).
        email: Correo electrónico del candidato (opcional).
        created_at: Marca temporal de creación del registro.
    """

    __tablename__ = "candidates"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    phone: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
    )
    full_name: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=text("NOW()"),
    )

    def __repr__(self) -> str:
        """Representación legible del candidato para depuración."""
        return f"<Candidate(id={self.id!s}, phone={self.phone!r})>"
