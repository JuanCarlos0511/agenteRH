# -*- coding: utf-8 -*-
"""Servicio de integración con el motor de IA Hermes/Ollama.

Utiliza el endpoint compatible con OpenAI (/v1/chat/completions)
para enviar mensajes con historial rehidratado al modelo de lenguaje.
"""

from __future__ import annotations

import httpx

from src.app.core.config import get_settings
from src.app.core.logging_config import get_logger
from src.app.models.chat_message import ChatMessage, MessageSender

# ──────────────────────────────────────────────
# Mapeo de roles internos a roles OpenAI
# ──────────────────────────────────────────────
_SENDER_TO_ROLE: dict[MessageSender, str] = {
    MessageSender.CANDIDATO: "user",
    MessageSender.AGENTE: "assistant",
    MessageSender.SISTEMA: "system",
}


class HermesService:
    """Cliente asíncrono para interactuar con Hermes/Ollama.

    Construye el arreglo de mensajes en formato OpenAI, inyecta el
    system-prompt y el historial de conversación, y retorna la respuesta
    generada por el modelo.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = httpx.AsyncClient(
            base_url=self.settings.HERMES_API_URL,
            timeout=httpx.Timeout(60.0),
        )
        self.logger = get_logger("hermes_service")

    # ── API pública ──────────────────────────

    async def send_to_agent(
        self,
        session_id: str,
        message: str,
        chat_history: list[ChatMessage],
        system_prompt: str,
    ) -> str:
        """Envía un mensaje al motor de IA con historial rehidratado.

        Construye el arreglo ``messages`` en formato OpenAI:

        1. ``system``: prompt del sistema con instrucciones y contexto.
        2. Historial previo mapeado a ``user`` / ``assistant`` / ``system``.
        3. ``user``: el mensaje actual del candidato.

        Realiza un POST a ``/v1/chat/completions`` y devuelve el texto
        de la respuesta del asistente.

        Args:
            session_id: Identificador único de la sesión de entrevista.
            message: Texto del mensaje entrante del candidato.
            chat_history: Lista ordenada de mensajes previos (más antiguos primero).
            system_prompt: Instrucciones del sistema para el modelo.

        Returns:
            Texto de la respuesta generada por el asistente.

        Raises:
            httpx.HTTPStatusError: Si el servidor retorna un código de error HTTP.
        """
        messages = self._build_messages(system_prompt, chat_history, message)

        payload: dict = {
            "model": self.settings.HERMES_MODEL_NAME,
            "messages": messages,
            "temperature": 0.3,
            "stream": False,
        }

        self.logger.info(
            "Enviando solicitud a Hermes",
            session_id=session_id,
            model=self.settings.HERMES_MODEL_NAME,
            history_length=len(chat_history),
        )

        try:
            response = await self.client.post(
                "/v1/chat/completions",
                json=payload,
            )
            response.raise_for_status()

            data: dict = response.json()
            assistant_content: str = data["choices"][0]["message"]["content"]

            self.logger.info(
                "Respuesta recibida de Hermes",
                session_id=session_id,
                response_length=len(assistant_content),
            )

            return assistant_content.strip()

        except httpx.HTTPStatusError as exc:
            self.logger.error(
                "Error HTTP al comunicarse con Hermes",
                session_id=session_id,
                status_code=exc.response.status_code,
                detail=exc.response.text[:500],
            )
            raise

        except httpx.RequestError as exc:
            self.logger.error(
                "Error de conexión con Hermes",
                session_id=session_id,
                error=str(exc),
            )
            raise

        except (KeyError, IndexError) as exc:
            self.logger.error(
                "Respuesta inesperada de Hermes",
                session_id=session_id,
                error=str(exc),
            )
            raise ValueError(
                f"El formato de respuesta de Hermes es inválido: {exc}"
            ) from exc

    async def close(self) -> None:
        """Cierra el cliente HTTP de forma ordenada."""
        await self.client.aclose()
        self.logger.debug("Cliente HTTP de Hermes cerrado")

    # ── Helpers privados ─────────────────────

    @staticmethod
    def _build_messages(
        system_prompt: str,
        chat_history: list[ChatMessage],
        current_message: str,
    ) -> list[dict[str, str]]:
        """Construye el arreglo de mensajes compatible con OpenAI.

        Args:
            system_prompt: Texto del prompt del sistema.
            chat_history: Historial previo de la conversación.
            current_message: Mensaje actual del usuario.

        Returns:
            Lista de diccionarios ``{"role": ..., "content": ...}``.
        """
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt},
        ]

        for msg in chat_history:
            role = _SENDER_TO_ROLE.get(msg.sender, "user")
            messages.append({"role": role, "content": msg.content})

        messages.append({"role": "user", "content": current_message})

        return messages
