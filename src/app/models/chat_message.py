"""Modelo ORM de mensajes de chat de las entrevistas.

Mapea la tabla ``chat_messages`` que almacena cada mensaje intercambiado
durante una sesión de entrevista entre el candidato y el agente IA.
"""

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Enum, ForeignKey, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.app.models.base import Base

if TYPE_CHECKING:
    from src.app.models.interview import Interview


class MessageSender(str, enum.Enum):
    """Origen del mensaje dentro de la conversación.

    Attributes:
        CANDIDATO: Mensaje enviado por el candidato.
        AGENTE: Mensaje generado por el agente IA.
        SISTEMA: Mensaje del sistema (notificaciones, alertas).
    """

    CANDIDATO = "CANDIDATO"
    AGENTE = "AGENTE"
    SISTEMA = "SISTEMA"


class ChatMessage(Base):
    """Representación ORM de un mensaje de chat.

    Attributes:
        id: Identificador secuencial BIGSERIAL (autoincrement).
        interview_id: Referencia a la entrevista a la que pertenece.
        sender: Origen del mensaje (CANDIDATO, AGENTE o SISTEMA).
        content: Contenido textual del mensaje.
        created_at: Marca temporal de creación del mensaje.
        interview: Relación ORM inversa con el modelo Interview.
    """

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )
    interview_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
    )
    sender: Mapped[MessageSender] = mapped_column(
        Enum(MessageSender, name="message_sender", native_enum=True),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        nullable=False,
        server_default=text("NOW()"),
    )

    # --- Relación ORM ---
    interview: Mapped["Interview"] = relationship(
        back_populates="messages",
    )

    def __repr__(self) -> str:
        """Representación legible del mensaje para depuración."""
        preview = self.content[:40] if self.content else ""
        return (
            f"<ChatMessage(id={self.id}, sender={self.sender.value}, "
            f"preview={preview!r})>"
        )
