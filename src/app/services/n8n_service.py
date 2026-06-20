# -*- coding: utf-8 -*-
"""Servicio de integración con n8n vía webhooks.

Dispara notificaciones hacia flujos de n8n cuando ocurren eventos
relevantes en el ciclo de vida de una entrevista (ej. entrevista
completada).
"""

from __future__ import annotations

from datetime import datetime, timezone

import httpx

from src.app.core.config import get_settings
from src.app.core.logging_config import get_logger
from src.app.models.candidate import Candidate
from src.app.models.chat_message import ChatMessage
from src.app.models.interview import Interview
from src.app.models.vacancy import Vacancy


class N8nService:
    """Cliente asíncrono para disparar webhooks hacia n8n.

    Envía payloads estructurados con toda la información de una
    entrevista finalizada para que n8n pueda orquestar los pasos
    subsiguientes (evaluación, notificación a RRHH, etc.).
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(30.0))
        self.logger = get_logger("n8n_service")

    # ── API pública ──────────────────────────

    async def notify_interview_completed(
        self,
        interview: Interview,
        candidate: Candidate,
        vacancy: Vacancy,
        chat_history: list[ChatMessage],
    ) -> bool:
        """Dispara webhook hacia n8n con resultados completos de la entrevista.

        Construye un payload JSON con la información del candidato, la vacante,
        los metadatos de la entrevista y la transcripción completa del chat.

        Args:
            interview: Instancia de la entrevista finalizada.
            candidate: Candidato asociado a la entrevista.
            vacancy: Vacante asociada a la entrevista.
            chat_history: Lista completa de mensajes de la entrevista.

        Returns:
            ``True`` si la notificación se envió exitosamente, ``False`` en
            caso contrario.
        """
        payload = self._build_payload(interview, candidate, vacancy, chat_history)

        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "X-N8N-Secret": self.settings.N8N_SECRET_TOKEN,
        }

        self.logger.info(
            "Enviando notificación a n8n",
            interview_id=str(interview.id),
            candidate_phone=candidate.phone,
            vacancy_title=vacancy.title,
            messages_count=len(chat_history),
        )

        try:
            response = await self.client.post(
                self.settings.N8N_WEBHOOK_URL,
                json=payload,
                headers=headers,
            )
            response.raise_for_status()

            self.logger.info(
                "Notificación a n8n enviada exitosamente",
                interview_id=str(interview.id),
                status_code=response.status_code,
            )
            return True

        except httpx.HTTPStatusError as exc:
            self.logger.error(
                "Error HTTP al notificar a n8n",
                interview_id=str(interview.id),
                status_code=exc.response.status_code,
                detail=exc.response.text[:500],
            )
            return False

        except httpx.RequestError as exc:
            self.logger.error(
                "Error de conexión con n8n",
                interview_id=str(interview.id),
                error=str(exc),
            )
            return False

    async def close(self) -> None:
        """Cierra el cliente HTTP de forma ordenada."""
        await self.client.aclose()
        self.logger.debug("Cliente HTTP de n8n cerrado")

    # ── Helpers privados ─────────────────────

    @staticmethod
    def _build_payload(
        interview: Interview,
        candidate: Candidate,
        vacancy: Vacancy,
        chat_history: list[ChatMessage],
    ) -> dict:
        """Construye el payload estructurado para el webhook de n8n.

        Args:
            interview: Entrevista finalizada.
            candidate: Candidato entrevistado.
            vacancy: Vacante evaluada.
            chat_history: Transcripción completa.

        Returns:
            Diccionario serializable a JSON con toda la información.
        """
        transcript: list[dict[str, str]] = [
            {
                "sender": msg.sender.value,
                "content": msg.content,
                "timestamp": msg.created_at.isoformat() if msg.created_at else "",
            }
            for msg in chat_history
        ]

        return {
            "event": "interview_completed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "candidate": {
                "id": str(candidate.id),
                "phone": candidate.phone,
                "full_name": candidate.full_name,
                "email": candidate.email,
            },
            "vacancy": {
                "id": str(vacancy.id),
                "title": vacancy.title,
                "description": vacancy.description,
                "requirements": vacancy.raw_requirements,
            },
            "interview": {
                "id": str(interview.id),
                "session_id": interview.session_id,
                "status": interview.status.value,
                "started_at": interview.started_at.isoformat() if interview.started_at else None,
                "closed_at": interview.closed_at.isoformat() if interview.closed_at else None,
                "duration_seconds": (
                    int((interview.closed_at - interview.started_at).total_seconds())
                    if interview.closed_at and interview.started_at
                    else None
                ),
            },
            "transcript": transcript,
            "total_messages": len(transcript),
        }
