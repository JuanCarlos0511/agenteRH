"""Repositorio de acceso a datos para la entidad Candidate.

Extiende el repositorio base con operaciones específicas de búsqueda
y creación de candidatos por número de teléfono, que es el identificador
natural proveniente de WhatsApp.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.models.candidate import Candidate
from src.app.repositories.base_repository import BaseRepository


class CandidateRepository(BaseRepository[Candidate]):
    """Repositorio especializado para operaciones sobre candidatos.

    Provee métodos adicionales para la gestión de candidatos basada
    en su número de teléfono, que actúa como identificador único
    natural desde la plataforma de WhatsApp.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Inicializa el repositorio de candidatos.

        Args:
            session: Sesión asíncrona activa de SQLAlchemy.
        """
        super().__init__(Candidate, session)

    async def get_by_phone(self, phone: str) -> Candidate | None:
        """Busca un candidato por su número de teléfono.

        Args:
            phone: Número de teléfono del candidato (formato WhatsApp,
                sin el sufijo @s.whatsapp.net).

        Returns:
            La instancia del candidato si existe, o None si no se encuentra.
        """
        stmt = select(Candidate).where(Candidate.phone == phone)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_or_create_by_phone(
        self, phone: str, push_name: str | None = None
    ) -> tuple[Candidate, bool]:
        """Obtiene un candidato existente o crea uno nuevo por su teléfono.

        Intenta localizar al candidato por su número de teléfono. Si no
        existe, crea un nuevo registro con el teléfono y opcionalmente
        el nombre de perfil de WhatsApp como nombre completo.

        Args:
            phone: Número de teléfono del candidato.
            push_name: Nombre de perfil de WhatsApp del contacto (opcional).

        Returns:
            Tupla con (candidato, fue_creado) donde fue_creado es True
            si el candidato fue creado en esta operación, False si ya existía.
        """
        existing: Candidate | None = await self.get_by_phone(phone)
        if existing is not None:
            return existing, False

        new_candidate: Candidate = await self.create(
            phone=phone,
            full_name=push_name,
        )
        return new_candidate, True
