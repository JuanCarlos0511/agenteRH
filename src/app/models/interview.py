"""Modelo ORM de entrevistas automatizadas.

Mapea la tabla ``interviews`` que registra cada sesión de entrevista
entre un candidato y el agente IA para una vacante específica.
"""

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import DDL, Enum, ForeignKey, Index, String, event, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.app.models.base import Base

if TYPE_CHECKING:
    from src.app.models.candidate import Candidate
    from src.app.models.chat_message import ChatMessage
    from src.app.models.vacancy import Vacancy


class InterviewStatus(str, enum.Enum):
    """Estados posibles de una entrevista.

    Attributes:
        EN_PROCESO: La entrevista está activa y en curso.
        CONCLUIDA: La entrevista finalizó exitosamente.
        TIMEOUT: La entrevista expiró por inactividad.
        ABANDONADA: El candidato abandonó la entrevista.
    """

    EN_PROCESO = "EN_PROCESO"
    CONCLUIDA = "CONCLUIDA"
    TIMEOUT = "TIMEOUT"
    ABANDONADA = "ABANDONADA"


class Interview(Base):
    """Representación ORM de una sesión de entrevista.

    Attributes:
        id: Identificador único UUID generado en el servidor.
        candidate_id: Referencia al candidato entrevistado.
        vacancy_id: Referencia a la vacante para la que se entrevista.
        session_id: Identificador único de sesión del agente.
        status: Estado actual de la entrevista.
        started_at: Momento de inicio de la entrevista.
        last_activity_at: Última actividad registrada en la sesión.
        closed_at: Momento de cierre (nulo si sigue abierta).
        candidate: Relación ORM con el modelo Candidate.
        vacancy: Relación ORM con el modelo Vacancy.
        messages: Colección de mensajes de la entrevista.
    """

    __tablename__ = "interviews"
    __table_args__ = (
        Index(
            "idx_one_active_interview_per_candidate",
            "candidate_id",
            unique=True,
            postgresql_where=text("status = 'EN_PROCESO'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
    )
    vacancy_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("vacancies.id", ondelete="CASCADE"),
        nullable=True,
    )
    session_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    status: Mapped[InterviewStatus] = mapped_column(
        Enum(InterviewStatus, name="interview_status", native_enum=True),
        nullable=False,
        default=InterviewStatus.EN_PROCESO,
        server_default=text("'EN_PROCESO'"),
    )
    started_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=text("NOW()"),
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=text("NOW()"),
    )
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        nullable=True,
    )

    # --- Relaciones ORM ---
    candidate: Mapped["Candidate"] = relationship(
        lazy="selectin",
    )
    vacancy: Mapped[Optional["Vacancy"]] = relationship(
        lazy="selectin",
    )
    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="interview",
        lazy="selectin",
        cascade="all, delete-orphan",
        order_by="ChatMessage.created_at",
    )

    def __repr__(self) -> str:
        """Representación legible de la entrevista para depuración."""
        return (
            f"<Interview(id={self.id!s}, session={self.session_id!r}, "
            f"status={self.status.value})>"
        )

# --- Triggers DDL ---
trigger_ddl = DDL(
    """
    CREATE OR REPLACE FUNCTION update_last_activity()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.last_activity_at = NOW();
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_interviews_last_activity ON interviews;
    CREATE TRIGGER trg_interviews_last_activity
    BEFORE UPDATE ON interviews
    FOR EACH ROW
    EXECUTE FUNCTION update_last_activity();
    """
)
event.listen(Interview.__table__, "after_create", trigger_ddl)
