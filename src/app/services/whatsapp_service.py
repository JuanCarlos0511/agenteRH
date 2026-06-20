# -*- coding: utf-8 -*-
"""Servicio de integración con WhatsApp vía Evolution API.

Permite enviar mensajes de texto a candidatos a través de la API de
Evolution, que actúa como puente hacia WhatsApp Business.
"""

from __future__ import annotations

import httpx

from src.app.core.config import get_settings
from src.app.core.logging_config import get_logger


class WhatsAppService:
    """Cliente asíncrono para enviar mensajes de WhatsApp vía Evolution API.

    Utiliza el endpoint ``/message/sendText/{instance}`` de Evolution API
    para despachar mensajes de texto plano a los candidatos.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = httpx.AsyncClient(
            base_url=self.settings.EVOLUTION_API_URL,
            timeout=httpx.Timeout(15.0),
        )
        self.logger = get_logger("whatsapp_service")

    # ── API pública ──────────────────────────

    async def send_message(self, phone: str, text: str) -> bool:
        """Envía un mensaje de texto vía Evolution API (WhatsApp).

        Realiza un ``POST`` al endpoint de envío de texto de Evolution API
        con el número de destino y el contenido del mensaje.

        Args:
            phone: Número de teléfono del destinatario (formato WhatsApp,
                   ej. ``5215512345678``).
            text: Contenido del mensaje a enviar.

        Returns:
            ``True`` si el mensaje fue enviado exitosamente, ``False``
            en caso contrario.
        """
        instance_name = self.settings.EVOLUTION_INSTANCE_NAME
        url = f"/message/sendText/{instance_name}"

        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "apikey": self.settings.EVOLUTION_API_TOKEN,
        }

        payload: dict[str, str] = {
            "number": phone,
            "text": text,
        }

        self.logger.info(
            "Enviando mensaje de WhatsApp",
            phone=phone,
            text_length=len(text),
            instance=instance_name,
        )

        try:
            response = await self.client.post(
                url,
                json=payload,
                headers=headers,
            )
            response.raise_for_status()

            self.logger.info(
                "Mensaje de WhatsApp enviado exitosamente",
                phone=phone,
                status_code=response.status_code,
            )
            return True

        except httpx.HTTPStatusError as exc:
            self.logger.error(
                "Error HTTP al enviar mensaje de WhatsApp",
                phone=phone,
                status_code=exc.response.status_code,
                detail=exc.response.text[:500],
            )
            return False

        except httpx.RequestError as exc:
            self.logger.error(
                "Error de conexión con Evolution API",
                phone=phone,
                error=str(exc),
            )
            return False

    async def close(self) -> None:
        """Cierra el cliente HTTP de forma ordenada."""
        await self.client.aclose()
        self.logger.debug("Cliente HTTP de WhatsApp cerrado")
