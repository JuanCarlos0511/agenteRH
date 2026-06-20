# 🤖 AgenteRH — Sistema de Reclutamiento con IA

Backend orquestador para entrevistas automatizadas vía WhatsApp, potenciado por inteligencia artificial. El sistema gestiona el ciclo completo de una entrevista técnica: desde la recepción del primer mensaje del candidato hasta la notificación de resultados al equipo de RRHH.

## 📋 Descripción

AgenteRH es un sistema de reclutamiento inteligente que:

- **Recibe mensajes** de candidatos vía WhatsApp (Evolution API).
- **Conduce entrevistas técnicas** automatizadas usando un modelo de lenguaje (Hermes/Ollama).
- **Gestiona el ciclo de vida** de cada entrevista con una máquina de estados.
- **Notifica resultados** al equipo de RRHH vía webhooks de n8n.
- **Persiste** toda la información en PostgreSQL para auditoría y trazabilidad.

## 🏗️ Arquitectura

```
┌─────────────┐     ┌──────────────────┐     ┌───────────────┐
│  WhatsApp   │────▶│   Evolution API   │────▶│    Webhook     │
│  Candidato  │◀────│   (Puente WA)     │◀────│   /whatsapp    │
└─────────────┘     └──────────────────┘     └───────┬───────┘
                                                      │
                                                      ▼
                    ┌──────────────────────────────────────────────────┐
                    │              FastAPI Backend (AgenteRH)          │
                    │                                                  │
                    │  ┌──────────────┐  ┌──────────────────────────┐ │
                    │  │   API Layer  │  │    Service Layer          │ │
                    │  │  - Webhooks  │──│  - InterviewService      │ │
                    │  │  - Vacancies │  │  - HermesService         │ │
                    │  │  - Interviews│  │  - WhatsAppService       │ │
                    │  └──────────────┘  │  - N8nService            │ │
                    │                    └───────────┬──────────────┘ │
                    │                                │                 │
                    │  ┌──────────────┐  ┌──────────┴──────────────┐ │
                    │  │  Repository  │  │     Models & Schemas    │ │
                    │  │    Layer     │──│  - Candidate, Vacancy   │ │
                    │  │  (CRUD DB)   │  │  - Interview, ChatMsg   │ │
                    │  └──────┬───────┘  └─────────────────────────┘ │
                    └─────────┼───────────────────────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │   PostgreSQL     │
                    │   (Async)        │
                    └──────────────────┘

            ┌──────────────────┐         ┌──────────────────┐
            │  Hermes/Ollama   │         │       n8n        │
            │  (Motor IA)      │         │  (Orquestación)  │
            │  /v1/chat/compl. │         │  Webhook POST    │
            └──────────────────┘         └──────────────────┘
```

## 📦 Estructura del Proyecto

```
agenteRH/
├── src/
│   └── app/
│       ├── main.py                    # Punto de entrada FastAPI
│       ├── api/
│       │   ├── deps.py                # Inyección de dependencias
│       │   └── v1/
│       │       ├── webhooks.py        # Endpoints de webhooks
│       │       ├── vacancies.py       # CRUD de vacantes
│       │       └── interviews.py      # Gestión de entrevistas
│       ├── core/
│       │   ├── config.py              # Configuración (Settings)
│       │   ├── database.py            # Engine y sesiones async
│       │   └── logging_config.py      # Logging estructurado
│       ├── models/
│       │   ├── base.py                # Base declarativa SQLAlchemy
│       │   ├── candidate.py           # Modelo Candidate
│       │   ├── vacancy.py             # Modelo Vacancy
│       │   ├── interview.py           # Modelo Interview
│       │   ├── chat_message.py        # Modelo ChatMessage
│       │   └── enums.py               # Enumeraciones
│       ├── repositories/
│       │   ├── candidate_repository.py
│       │   ├── vacancy_repository.py
│       │   └── interview_repository.py
│       ├── schemas/
│       │   ├── webhook.py             # Schemas de webhooks
│       │   ├── vacancy.py             # Schemas de vacantes
│       │   └── interview.py           # Schemas de entrevistas
│       └── services/
│           ├── hermes_service.py      # Integración con IA
│           ├── whatsapp_service.py    # Integración con WhatsApp
│           ├── n8n_service.py         # Integración con n8n
│           └── interview_service.py   # Orquestador principal
├── DATABASE.txt                       # Script DDL de PostgreSQL
├── README.md
├── requirements.txt
└── .env.example
```

## ⚙️ Prerrequisitos

| Componente     | Versión Mínima |
| -------------- | -------------- |
| Python         | 3.11+          |
| PostgreSQL     | 15+            |
| Hermes/Ollama  | Última estable |
| Evolution API  | v2+            |
| n8n            | 1.0+           |

## 🚀 Instalación y Configuración

### 1. Clonar el repositorio

```bash
git clone https://github.com/tu-usuario/agenteRH.git
cd agenteRH
```

### 2. Crear entorno virtual

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

Copia el archivo de ejemplo y configura los valores:

```bash
cp .env.example .env
```

Edita `.env` con tus valores:

```env
# ── Aplicación ──
APP_NAME=AgenteRH

# ── Base de Datos ──
DATABASE_URL=postgresql+asyncpg://usuario:password@localhost:5432/agente_rh

# ── Hermes/Ollama (Motor IA) ──
HERMES_API_URL=http://localhost:11434
HERMES_MODEL_NAME=hermes3:latest
HERMES_SESSION_TIMEOUT_MINUTES=30

# ── Evolution API (WhatsApp) ──
EVOLUTION_API_URL=http://localhost:8080
EVOLUTION_API_TOKEN=tu_token_evolution
EVOLUTION_INSTANCE_NAME=agente_rh

# ── n8n (Orquestación) ──
N8N_WEBHOOK_URL=http://localhost:5678/webhook/interview-completed
N8N_SECRET_TOKEN=tu_secret_n8n

# ── Seguridad ──
BACKEND_API_KEY=tu_api_key_segura
```

### 5. Crear la base de datos

```bash
# Crear la base de datos en PostgreSQL
createdb agente_rh

# (Opcional) Ejecutar el DDL manualmente
psql -d agente_rh -f DATABASE.txt
```

> **Nota**: La aplicación crea las tablas automáticamente al iniciar (estrategia MVP). El archivo `DATABASE.txt` incluye índices y triggers adicionales recomendados para producción.

### 6. Ejecutar la aplicación

```bash
# Desarrollo
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --app-dir src

# Producción
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --app-dir src
```

## 🔌 Endpoints de la API

### Sistema

| Método | Ruta      | Descripción              | Auth |
| ------ | --------- | ------------------------ | ---- |
| GET    | `/health` | Verificación de salud    | No   |

### Webhooks

| Método | Ruta                              | Descripción                    | Auth    |
| ------ | --------------------------------- | ------------------------------ | ------- |
| POST   | `/api/v1/webhook/whatsapp`        | Recibe mensajes de WhatsApp    | No      |
| POST   | `/api/v1/webhook/n8n/close-interview` | Cierre de entrevista vía n8n | API Key |

### Vacantes

| Método | Ruta                          | Descripción            | Auth    |
| ------ | ----------------------------- | ---------------------- | ------- |
| GET    | `/api/v1/vacancies/`          | Listar vacantes        | API Key |
| POST   | `/api/v1/vacancies/`          | Crear vacante          | API Key |
| GET    | `/api/v1/vacancies/{id}`      | Obtener vacante        | API Key |
| PUT    | `/api/v1/vacancies/{id}`      | Actualizar vacante     | API Key |
| DELETE | `/api/v1/vacancies/{id}`      | Eliminar vacante       | API Key |

### Entrevistas

| Método | Ruta                                  | Descripción              | Auth    |
| ------ | ------------------------------------- | ------------------------ | ------- |
| GET    | `/api/v1/interviews/`                 | Listar entrevistas       | API Key |
| GET    | `/api/v1/interviews/{id}`             | Detalle de entrevista    | API Key |
| POST   | `/api/v1/interviews/{id}/close`       | Cerrar entrevista        | API Key |

## 🔑 Autenticación

Los endpoints protegidos requieren el header `X-API-Key` con el valor configurado en `BACKEND_API_KEY`:

```bash
curl -H "X-API-Key: tu_api_key_segura" http://localhost:8000/api/v1/vacancies/
```

## 🛠️ Comandos de Desarrollo

```bash
# Ejecutar servidor de desarrollo con hot-reload
uvicorn app.main:app --reload --app-dir src

# Ejecutar tests
pytest

# Verificar tipos
mypy src/app

# Formatear código
black src/app
isort src/app

# Linting
ruff check src/app
```

## 📊 Flujo de una Entrevista

```
Candidato envía mensaje por WhatsApp
          │
          ▼
  Evolution API dispara webhook
          │
          ▼
  POST /api/v1/webhook/whatsapp
          │
          ▼
  InterviewService.process_incoming_message()
          │
          ├─ Resolver/crear candidato
          ├─ Buscar/crear entrevista activa
          ├─ Guardar mensaje (CANDIDATO)
          ├─ Rehidratar historial (últimos 50 msgs)
          ├─ Construir system prompt dinámico
          ├─ Enviar a Hermes con contexto
          ├─ Guardar respuesta (AGENTE)
          ├─ Detectar marcador [ENTREVISTA_CONCLUIDA]
          │     │
          │     └─ Si detectado:
          │           ├─ Cerrar entrevista (CONCLUIDA)
          │           └─ Notificar a n8n con transcript
          │
          ▼
  Enviar respuesta al candidato vía WhatsApp
```

## 📝 Licencia

Este proyecto es privado y de uso interno.
