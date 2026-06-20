"""Esquemas Pydantic v2 para el payload del webhook de Evolution API.

Define los modelos de datos que representan la estructura del mensaje
entrante desde la API de Evolution (WhatsApp), incluyendo métodos
utilitarios para extraer información relevante del payload.
"""

from pydantic import BaseModel


class MessageKey(BaseModel):
    """Clave única que identifica un mensaje en WhatsApp.

    Attributes:
        remoteJid: Identificador JID del contacto remoto (ej: 5215512345678@s.whatsapp.net).
        fromMe: Indica si el mensaje fue enviado por la cuenta propia.
        id: Identificador único del mensaje asignado por WhatsApp.
    """

    remoteJid: str
    fromMe: bool
    id: str


class MessageContent(BaseModel):
    """Contenido del mensaje de WhatsApp.

    Attributes:
        conversation: Texto plano del mensaje enviado por el usuario.
    """

    conversation: str


class MessageData(BaseModel):
    """Datos principales del mensaje recibido desde Evolution API.

    Attributes:
        key: Clave única del mensaje con información de origen.
        pushName: Nombre de perfil del contacto en WhatsApp (puede ser nulo).
        messageType: Tipo de mensaje recibido (ej: 'conversation', 'imageMessage').
        message: Contenido del mensaje con el texto de la conversación.
        messageTimestamp: Marca de tiempo Unix del momento de envío.
        instanceId: Identificador de la instancia de Evolution API (opcional).
    """

    key: MessageKey
    pushName: str | None = None
    messageType: str
    message: MessageContent
    messageTimestamp: int
    instanceId: str | None = None


class EvolutionWebhookPayload(BaseModel):
    """Payload completo del webhook entrante de Evolution API.

    Encapsula toda la información del evento de WhatsApp y provee
    métodos de conveniencia para extraer datos comunes sin necesidad
    de navegar la estructura anidada del JSON.

    Attributes:
        event: Tipo de evento del webhook (ej: 'messages.upsert').
        instance: Nombre de la instancia de WhatsApp que recibió el mensaje.
        data: Datos completos del mensaje recibido.
    """

    event: str
    instance: str
    data: MessageData

    def extract_phone(self) -> str:
        """Extrae el número de teléfono limpio del remoteJid.

        Elimina el sufijo '@s.whatsapp.net' del JID para obtener
        únicamente el número telefónico con código de país.

        Returns:
            Número de teléfono sin el dominio de WhatsApp
            (ej: '5215512345678').
        """
        return self.data.key.remoteJid.split("@")[0]

    def extract_text(self) -> str:
        """Extrae el texto plano del mensaje recibido.

        Returns:
            Contenido textual del mensaje del candidato.
        """
        return self.data.message.conversation

    def extract_push_name(self) -> str | None:
        """Extrae el nombre de perfil del contacto de WhatsApp.

        Returns:
            Nombre del contacto tal como aparece en su perfil
            de WhatsApp, o None si no está disponible.
        """
        return self.data.pushName


class WebhookResponse(BaseModel):
    """Respuesta estándar para el endpoint del webhook.

    Se retorna inmediatamente al recibir un mensaje para confirmar
    la recepción exitosa al servidor de Evolution API.

    Attributes:
        status: Estado de la operación ('ok' por defecto).
        message: Descripción legible del resultado del procesamiento.
    """

    status: str = "ok"
    message: str = "Mensaje procesado correctamente"
