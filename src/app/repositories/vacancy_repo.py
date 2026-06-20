"""Repositorio de acceso a datos para la entidad Vacancy.

Extiende el repositorio base con operaciones específicas para la
consulta de vacantes activas y conteo de posiciones abiertas.
"""

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.models.vacancy import Vacancy, VacancyStatus
from src.app.repositories.base_repository import BaseRepository


class VacancyRepository(BaseRepository[Vacancy]):
    """Repositorio especializado para operaciones sobre vacantes.

    Provee métodos adicionales para filtrar vacantes por estado
    y obtener estadísticas de posiciones abiertas.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Inicializa el repositorio de vacantes.

        Args:
            session: Sesión asíncrona activa de SQLAlchemy.
        """
        super().__init__(Vacancy, session)

    async def get_open_vacancies(self) -> Sequence[Vacancy]:
        """Obtiene todas las vacantes con estado ABIERTA.

        Las vacantes se devuelven ordenadas por fecha de creación
        descendente (más recientes primero).

        Returns:
            Secuencia de vacantes abiertas ordenadas por fecha de creación.
        """
        stmt = (
            select(Vacancy)
            .where(Vacancy.status == VacancyStatus.ABIERTA)
            .order_by(Vacancy.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_open_vacancies(self) -> int:
        """Cuenta el número total de vacantes con estado ABIERTA.

        Returns:
            Número entero de vacantes abiertas actualmente.
        """
        stmt = select(func.count()).select_from(Vacancy).where(
            Vacancy.status == VacancyStatus.ABIERTA
        )
        result = await self.session.execute(stmt)
        count: int | None = result.scalar()
        return count if count is not None else 0
