"""Esquemas Pydantic v2 para entrevistas y mensajes de chat.

Define los modelos de validación de datos para las respuestas de
entrevistas, historial de mensajes y solicitudes de cierre de sesión.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Estados terminales válidos para cerrar una entrevista
_VALID_CLOSE_STATUSES: set[str] = {"CONCLUIDA", "TIMEOUT", "ABANDONADA"}


class ChatMessageResponse(BaseModel):
    """Esquema de respuesta para un mensaje individual del chat.

    Attributes:
        id: Identificador secuencial del mensaje.
        sender: Origen del mensaje ('CANDIDATO', 'AGENTE' o 'SISTEMA').
        content: Contenido textual del mensaje.
        created_at: Fecha y hora en que se registró el mensaje.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    sender: str
    content: str
    created_at: datetime


class InterviewResponse(BaseModel):
    """Esquema de respuesta para una entrevista.

    Attributes:
        id: Identificador único de la entrevista.
        candidate_id: Identificador del candidato entrevistado.
        vacancy_id: Identificador de la vacante asociada.
        session_id: Clave de sesión compuesta (candidateId_vacancyId).
        status: Estado actual de la entrevista.
        started_at: Fecha y hora de inicio de la entrevista.
        last_activity_at: Fecha y hora de la última actividad registrada.
        closed_at: Fecha y hora de cierre (None si aún está activa).
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    vacancy_id: uuid.UUID
    session_id: str
    status: str
    started_at: datetime
    last_activity_at: datetime
    closed_at: datetime | None = None


class InterviewDetailResponse(InterviewResponse):
    """Esquema de respuesta detallada de una entrevista con historial de chat.

    Extiende InterviewResponse incluyendo la lista completa de mensajes
    intercambiados durante la sesión de entrevista.

    Attributes:
        messages: Lista ordenada cronológicamente de mensajes del chat.
    """

    messages: list[ChatMessageResponse] = []


class InterviewCloseRequest(BaseModel):
    """Esquema de solicitud para cerrar una entrevista activa.

    Attributes:
        reason: Razón de cierre de la entrevista. Debe ser uno de los
            estados terminales válidos: CONCLUIDA, TIMEOUT o ABANDONADA.
    """

    reason: str = Field(
        ...,
        description="Razón de cierre: CONCLUIDA, TIMEOUT, ABANDONADA",
    )

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        """Valida que la razón de cierre sea un estado terminal válido.

        Args:
            value: Razón de cierre proporcionada.

        Returns:
            El valor normalizado en mayúsculas.

        Raises:
            ValueError: Si la razón no corresponde a un estado terminal válido.
        """
        normalized: str = value.upper()
        if normalized not in _VALID_CLOSE_STATUSES:
            raise ValueError(
                f"Razón de cierre inválida: '{value}'. "
                f"Los valores permitidos son: {', '.join(sorted(_VALID_CLOSE_STATUSES))}"
            )
        return normalized
