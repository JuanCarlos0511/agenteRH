"""Repositorio base genérico para operaciones CRUD asíncronas.

Provee una implementación genérica del patrón Repository utilizando
SQLAlchemy 2.0 async, con métodos reutilizables para las operaciones
más comunes de persistencia sobre cualquier modelo del dominio.
"""

import uuid
from typing import Any, Generic, Sequence, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Repositorio base genérico con operaciones CRUD asíncronas.

    Provee métodos estándar de persistencia que pueden ser heredados
    y extendidos por repositorios específicos de cada entidad del dominio.

    Attributes:
        model: Clase del modelo SQLAlchemy asociado a este repositorio.
        session: Sesión asíncrona de SQLAlchemy para ejecutar operaciones.
    """

    def __init__(self, model: Type[ModelType], session: AsyncSession) -> None:
        """Inicializa el repositorio con el modelo y la sesión de base de datos.

        Args:
            model: Clase del modelo SQLAlchemy (ej: Candidate, Vacancy).
            session: Sesión asíncrona activa de SQLAlchemy.
        """
        self.model = model
        self.session = session

    async def get_by_id(self, id: uuid.UUID) -> ModelType | None:
        """Obtiene una entidad por su identificador UUID.

        Args:
            id: Identificador único de la entidad a buscar.

        Returns:
            La instancia del modelo si se encuentra, o None si no existe.
        """
        stmt = select(self.model).where(self.model.id == id)
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def create(self, **kwargs: Any) -> ModelType:
        """Crea una nueva entidad en la base de datos.

        Instancia el modelo con los atributos proporcionados, lo agrega
        a la sesión, ejecuta flush para obtener valores generados por la
        DB (como UUIDs y timestamps) y refresca la instancia.

        Args:
            **kwargs: Atributos del modelo a establecer en la nueva instancia.

        Returns:
            La instancia creada y refrescada con valores de la base de datos.
        """
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def update(self, instance: ModelType, **kwargs: Any) -> ModelType:
        """Actualiza los atributos de una entidad existente.

        Solo modifica los atributos cuyos valores se proporcionan
        explícitamente en kwargs, dejando el resto sin cambios.

        Args:
            instance: Instancia del modelo a actualizar.
            **kwargs: Pares atributo-valor a modificar en la entidad.

        Returns:
            La instancia actualizada y refrescada con valores de la base de datos.
        """
        for key, value in kwargs.items():
            setattr(instance, key, value)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, instance: ModelType) -> None:
        """Elimina una entidad de la base de datos.

        Args:
            instance: Instancia del modelo a eliminar.
        """
        await self.session.delete(instance)
        await self.session.flush()

    async def list_all(self) -> Sequence[ModelType]:
        """Obtiene todas las entidades del modelo.

        Returns:
            Secuencia con todas las instancias del modelo en la base de datos.
        """
        stmt = select(self.model)
        result = await self.session.execute(stmt)
        return result.scalars().all()
