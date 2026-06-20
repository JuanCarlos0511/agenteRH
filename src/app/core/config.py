"""Configuración centralizada de la aplicación mediante Pydantic Settings.

Carga las variables de entorno desde el archivo .env y las expone como un
objeto tipado e inmutable, garantizando validación en tiempo de arranque.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración global de la aplicación de reclutamiento con IA.

    Todos los campos se cargan desde variables de entorno o desde el
    archivo ``.env`` ubicado en la raíz del proyecto.  Los valores por
    defecto se utilizan únicamente cuando la variable no está definida.

    Attributes:
        APP_NAME: Nombre público de la aplicación.
        ENV: Entorno de ejecución (development, staging, production).
        HOST: Dirección de escucha del servidor Uvicorn.
        PORT: Puerto de escucha del servidor Uvicorn.
        DATABASE_URL: URI de conexión asíncrona a PostgreSQL.
        N8N_WEBHOOK_URL: URL del webhook de n8n para evaluación de entrevistas.
        N8N_SECRET_TOKEN: Token secreto para autenticación con n8n.
        EVOLUTION_API_URL: URL base de la API Evolution (WhatsApp).
        EVOLUTION_API_TOKEN: Token de autenticación de Evolution API.
        EVOLUTION_INSTANCE_NAME: Nombre de la instancia Evolution.
        HERMES_API_URL: URL del servidor Ollama/Hermes.
        HERMES_MODEL_NAME: Nombre del modelo agéntico a utilizar.
        HERMES_SESSION_TIMEOUT_MINUTES: Tiempo máximo de sesión en minutos.
        BACKEND_API_KEY: Clave API interna para autenticar servicios externos.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # --- Servidor ---
    APP_NAME: str = "AI Recruitment Backend"
    ENV: str = "development"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # --- Base de datos ---
    DATABASE_URL: str

    # --- Integración n8n ---
    N8N_WEBHOOK_URL: str
    N8N_SECRET_TOKEN: str

    # --- Evolution API (WhatsApp) ---
    EVOLUTION_API_URL: str
    EVOLUTION_API_TOKEN: str
    EVOLUTION_INSTANCE_NAME: str = "hr_whatsapp_prod"

    # --- Motor agéntico (Hermes / Ollama) ---
    HERMES_API_URL: str = "http://localhost:11434"
    HERMES_MODEL_NAME: str = "hermes-3-llama-3-8b"
    HERMES_SESSION_TIMEOUT_MINUTES: int = 120

    # --- Seguridad interna ---
    BACKEND_API_KEY: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve la instancia singleton de la configuración.

    Utiliza ``lru_cache`` para garantizar que la configuración se carga
    una sola vez desde disco y se reutiliza en todas las invocaciones
    posteriores.

    Returns:
        Settings: Instancia inmutable con la configuración cargada.
    """
    return Settings()  # type: ignore[call-arg]
