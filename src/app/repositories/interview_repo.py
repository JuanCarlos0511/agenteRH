"""Repositorio de acceso a datos para la entidad Interview y ChatMessage.

Extiende el repositorio base con operaciones complejas de gestión de
entrevistas, incluyendo búsqueda por candidato/teléfono, control de
estados, persistencia de mensajes de chat y detección de timeouts.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.models.candidate import Candidate
from src.app.models.chat_message import ChatMessage, MessageSender
from src.app.models.interview import Interview, InterviewStatus
from src.app.repositories.base_repository import BaseRepository


class InterviewRepository(BaseRepository[Interview]):
    """Repositorio especializado para operaciones sobre entrevistas.

    Gestiona el ciclo de vida completo de las entrevistas, desde la
    creación de sesiones hasta el cierre, incluyendo la persistencia
    del historial de mensajes de chat y la detección de entrevistas
    inactivas por timeout.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Inicializa el repositorio de entrevistas.

        Args:
            session: Sesión asíncrona activa de SQLAlchemy.
        """
        super().__init__(Interview, session)

    async def get_active_by_phone(self, phone: str) -> Interview | None:
        """Busca una entrevista activa (EN_PROCESO) por número de teléfono del candidato.

        Realiza un JOIN con la tabla de candidatos para localizar la
        entrevista en curso asociada al número telefónico proporcionado.

        Args:
            phone: Número de teléfono del candidato (formato WhatsApp).

        Returns:
            La entrevista activa del candidato, o None si no hay ninguna.
        """
        stmt = (
            select(Interview)
            .join(Candidate, Interview.candidate_id == Candidate.id)
            .where(
                Candidate.phone == phone,
                Interview.status == InterviewStatus.EN_PROCESO,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_active_by_candidate(
        self, candidate_id: uuid.UUID
    ) -> Interview | None:
        """Busca una entrevista activa (EN_PROCESO) por identificador de candidato.

        Args:
            candidate_id: UUID del candidato a buscar.

        Returns:
            La entrevista activa del candidato, o None si no tiene
            ninguna sesión en curso.
        """
        stmt = select(Interview).where(
            Interview.candidate_id == candidate_id,
            Interview.status == InterviewStatus.EN_PROCESO,
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def create_interview(
        self, candidate_id: uuid.UUID, vacancy_id: uuid.UUID | None
    ) -> Interview:
        """Crea una nueva entrevista para un candidato y una vacante.

        Genera automáticamente el session_id como la combinación
        del candidate_id y vacancy_id. La entrevista se crea con
        estado EN_PROCESO.

        Args:
            candidate_id: UUID del candidato que será entrevistado.
            vacancy_id: UUID de la vacante a la que aplica.

        Returns:
            La entrevista recién creada con valores generados por la DB.
        """
        session_id: str = f"{candidate_id}_{vacancy_id or 'explorer'}"
        return await self.create(
            candidate_id=candidate_id,
            vacancy_id=vacancy_id,
            session_id=session_id,
            status=InterviewStatus.EN_PROCESO,
        )

    async def close_interview(
        self, interview: Interview, status: InterviewStatus
    ) -> Interview:
        """Cierra una entrevista activa estableciendo un estado terminal.

        Solo permite la transición desde el estado EN_PROCESO hacia
        uno de los estados terminales (CONCLUIDA, TIMEOUT, ABANDONADA).

        Args:
            interview: Instancia de la entrevista a cerrar.
            status: Estado terminal al que se transiciona.

        Returns:
            La entrevista actualizada con el nuevo estado y fecha de cierre.

        Raises:
            ValueError: Si la entrevista no está en estado EN_PROCESO
                o si el estado de destino no es un estado terminal válido.
        """
        if interview.status != InterviewStatus.EN_PROCESO:
            raise ValueError(
                f"No se puede cerrar la entrevista '{interview.id}': "
                f"estado actual es '{interview.status.value}', "
                f"solo se permite cerrar entrevistas en estado 'EN_PROCESO'."
            )

        terminal_statuses: set[InterviewStatus] = {
            InterviewStatus.CONCLUIDA,
            InterviewStatus.TIMEOUT,
            InterviewStatus.ABANDONADA,
        }
        if status not in terminal_statuses:
            raise ValueError(
                f"Estado de cierre inválido: '{status.value}'. "
                f"Los estados terminales válidos son: "
                f"{', '.join(s.value for s in terminal_statuses)}"
            )

        now: datetime = datetime.now(timezone.utc)
        return await self.update(
            interview,
            status=status,
            closed_at=now,
        )

    async def get_chat_history(
        self, interview_id: uuid.UUID, limit: int = 50
    ) -> Sequence[ChatMessage]:
        """Obtiene el historial de mensajes de chat de una entrevista.

        Los mensajes se devuelven ordenados cronológicamente (más
        antiguos primero) con un límite configurable.

        Args:
            interview_id: UUID de la entrevista cuyo historial se consulta.
            limit: Número máximo de mensajes a retornar (por defecto 50).

        Returns:
            Secuencia de mensajes de chat ordenados por fecha de creación.
        """
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.interview_id == interview_id)
            .order_by(ChatMessage.created_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def save_message(
        self, interview_id: uuid.UUID, sender: MessageSender, content: str
    ) -> ChatMessage:
        """Persiste un nuevo mensaje de chat en el historial de la entrevista.

        Args:
            interview_id: UUID de la entrevista a la que pertenece el mensaje.
            sender: Origen del mensaje (CANDIDATO, AGENTE o SISTEMA).
            content: Contenido textual del mensaje.

        Returns:
            El mensaje de chat creado y refrescado con valores de la DB.
        """
        message = ChatMessage(
            interview_id=interview_id,
            sender=sender,
            content=content,
        )
        self.session.add(message)
        await self.session.flush()
        await self.session.refresh(message)
        return message

    async def get_timed_out_interviews(
        self, timeout_minutes: int
    ) -> Sequence[Interview]:
        """Obtiene las entrevistas activas que han excedido el tiempo de inactividad.

        Busca entrevistas en estado EN_PROCESO cuya última actividad
        registrada es anterior al umbral de timeout especificado.

        Args:
            timeout_minutes: Minutos de inactividad permitidos antes de
                considerar una entrevista como expirada.

        Returns:
            Secuencia de entrevistas que han excedido el timeout.
        """
        cutoff: datetime = datetime.now(timezone.utc) - timedelta(
            minutes=timeout_minutes
        )
        stmt = select(Interview).where(
            Interview.status == InterviewStatus.EN_PROCESO,
            Interview.last_activity_at < cutoff,
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_filters(
        self,
        status: str | None = None,
        vacancy_id: uuid.UUID | None = None,
    ) -> Sequence[Interview]:
        """Obtiene entrevistas aplicando filtros opcionales de forma dinámica.

        Construye la consulta de forma incremental, agregando condiciones
        WHERE solo para los filtros que se proporcionan.

        Args:
            status: Filtrar por estado de la entrevista (ej: 'EN_PROCESO').
            vacancy_id: Filtrar por UUID de la vacante asociada.

        Returns:
            Secuencia de entrevistas que cumplen con los filtros aplicados.
        """
        stmt = select(Interview)

        if status is not None:
            interview_status = InterviewStatus(status)
            stmt = stmt.where(Interview.status == interview_status)

        if vacancy_id is not None:
            stmt = stmt.where(Interview.vacancy_id == vacancy_id)

        stmt = stmt.order_by(Interview.started_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()
