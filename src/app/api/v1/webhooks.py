# -*- coding: utf-8 -*-
"""Endpoints de webhooks para recepción de eventos externos.

Gestiona la recepción de mensajes de WhatsApp vía Evolution API y
solicitudes de cierre de entrevista desde n8n.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.api.deps import verify_api_key
from src.app.core.database import get_db_session
from src.app.core.logging_config import get_logger
from src.app.schemas.interview_schema import InterviewCloseRequest
from src.app.schemas.webhook_schema import EvolutionWebhookPayload, WebhookResponse
from src.app.services.interview_service import InterviewService
from src.app.services.whatsapp_service import WhatsAppService

logger = get_logger("webhooks")

router = APIRouter(prefix="/webhook", tags=["Webhooks"])


@router.post("/whatsapp", response_model=WebhookResponse)
async def receive_whatsapp_message(
    request: Request,
    payload: EvolutionWebhookPayload,
    session: AsyncSession = Depends(get_db_session),
) -> WebhookResponse:
    """Recibe mensajes de WhatsApp vía Evolution API.

    Procesa los webhooks entrantes de Evolution API, filtrando eventos
    no relevantes (eventos que no son ``messages.upsert``, mensajes
    propios, mensajes no textuales) y delegando el procesamiento al
    servicio de entrevistas.

    La respuesta del agente se envía de vuelta al candidato a través
    del servicio de WhatsApp.

    Args:
        payload: Cuerpo del webhook de Evolution API.
        session: Sesión de base de datos inyectada.

    Returns:
        Respuesta indicando el resultado del procesamiento.
    """
    # Validar tipo de evento
    if payload.event != "messages.upsert":
        logger.debug(
            "Evento ignorado",
            event=payload.event,
        )
        return WebhookResponse(
            status="ignored",
            message=f"Evento '{payload.event}' no procesable",
        )

    # Ignorar mensajes propios (fromMe)
    if payload.data.key.fromMe:
        logger.debug("Mensaje propio ignorado")
        return WebhookResponse(
            status="ignored",
            message="Mensaje propio ignorado",
        )

    # Ignorar mensajes no textuales
    if payload.data.messageType != "conversation":
        logger.debug(
            "Mensaje no textual ignorado",
            message_type=payload.data.messageType,
        )
        return WebhookResponse(
            status="ignored",
            message="Solo se procesan mensajes de texto",
        )

    # Extraer datos del mensaje
    phone = payload.extract_phone()
    text = payload.extract_text()
    push_name = payload.extract_push_name()

    if not phone:
        logger.warning("Webhook sin número de teléfono válido")
        return WebhookResponse(
            status="error",
            message="No se pudo extraer el número de teléfono",
        )

    if not text:
        logger.debug(
            "Mensaje sin contenido textual ignorado",
            phone=phone,
        )
        return WebhookResponse(
            status="ignored",
            message="Mensaje sin contenido de texto",
        )

    logger.info(
        "Mensaje de WhatsApp recibido",
        phone=phone,
        push_name=push_name,
        text_length=len(text),
    )

    http_client = request.app.state.http_client

    # Procesar mensaje
    service = InterviewService(session, http_client)
    agent_response = await service.process_incoming_message(
        phone=phone,
        text=text,
        push_name=push_name,
    )

    # Enviar respuesta al candidato
    whatsapp = WhatsAppService(http_client)
    try:
        await whatsapp.send_message(phone=phone, text=agent_response)
    except Exception as exc:
        logger.error(
            "Error enviando respuesta de WhatsApp",
            phone=phone,
            error=str(exc),
        )

    return WebhookResponse(
        status="processed",
        message="Mensaje procesado exitosamente",
    )


@router.post(
    "/n8n/close-interview",
    dependencies=[Depends(verify_api_key)],
)
async def close_interview_from_n8n(
    request: Request,
    interview_id: uuid.UUID,
    payload_close: InterviewCloseRequest,
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    """Cierra una entrevista por solicitud de n8n.

    Endpoint protegido con API Key que permite a n8n solicitar el
    cierre de una entrevista específica con un motivo determinado.

    Args:
        interview_id: Identificador de la entrevista (query parameter).
        request: Cuerpo con el motivo del cierre.
        session: Sesión de base de datos inyectada.

    Returns:
        Diccionario con el resultado de la operación.

    Raises:
        HTTPException: Si la entrevista no existe o la transición de
                       estado no es válida (HTTP 400/404).
    """
    http_client = request.app.state.http_client
    service = InterviewService(session, http_client)

    try:
        interview = await service.close_interview(
            interview_id=interview_id,
            reason=payload_close.reason,
        )
    except ValueError as exc:
        error_message = str(exc)
        if "no encontrada" in error_message:
            raise HTTPException(status_code=404, detail=error_message) from exc
        raise HTTPException(status_code=400, detail=error_message) from exc

    logger.info(
        "Entrevista cerrada vía n8n",
        interview_id=str(interview_id),
        reason=payload_close.reason,
    )

    return {
        "status": "success",
        "interview_id": str(interview.id),
        "new_status": interview.status.value,
    }
