"""Configuración de logging estructurado con structlog.

Produce logs en formato JSON para facilitar su ingestión por sistemas
de observabilidad como Loki, Elasticsearch o CloudWatch.
"""

import logging
import sys

import structlog


def setup_logging(*, log_level: int = logging.INFO) -> None:
    """Configura structlog con salida JSON y procesadores estándar.

    Debe invocarse una única vez durante el arranque de la aplicación,
    preferentemente antes de crear la instancia de FastAPI.

    Args:
        log_level: Nivel mínimo de logging (por defecto ``logging.INFO``).
    """
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configurar el logging estándar de Python para capturar logs de
    # bibliotecas de terceros y redirigirlos a structlog.
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    root_logger.addHandler(handler)


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Obtiene un logger vinculado con el nombre del módulo.

    Args:
        name: Nombre del módulo o componente (típicamente ``__name__``).

    Returns:
        BoundLogger: Logger estructurado listo para emitir eventos JSON.
    """
    return structlog.get_logger(name)
