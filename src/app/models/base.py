"""Base declarativa para todos los modelos SQLAlchemy 2.0 del proyecto.

Todos los modelos ORM deben heredar de ``Base`` para ser registrados
automáticamente en el metadata y ser detectados por Alembic.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Clase base declarativa de SQLAlchemy 2.0.

    Provee el ``MetaData`` compartido y el registro de mapeo para
    todos los modelos del dominio de reclutamiento.
    """

    pass
