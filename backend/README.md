# CodeIntelis Backend

FastAPI-based backend for the CodeIntelis enterprise codebase analysis and migration platform. Uses a multi-agent AI architecture powered by the OpenAI Agents SDK with pluggable LLM providers.

## Tech Stack

| Technology | Purpose |
|------------|---------|
| FastAPI + Uvicorn | Async web framework |
| SQLAlchemy 2.0 (async) | ORM with asyncio support |
| Alembic | Database migrations |
| PostgreSQL / SQLite | Production / local dev database |
| OpenAI Agents SDK | Multi-agent AI orchestration |
| OpenAI / OpenRouter / Azure | Pluggable LLM providers |
| Azure Blob Storage | File storage (local fallback for dev) |
| python-jose + passlib | JWT auth & password hashing |
| Pydantic v2 | Request/response validation & settings |

## Getting Started

### Prerequisites

- Python 3.11+
- pip

### Installation

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
```

### Configuration

Copy `.env.example` to `.env` and configure:

```env
# AI Provider (openai | openrouter | azure)
AI_PROVIDER=openrouter
AI_API_KEY=your-api-key
AI_MODEL=your-model-name

# Database (SQLite for local dev)
DB_DRIVER=sqlite+aiosqlite
DB_NAME=codeintelis.db

# JWT
JWT_SECRET=your-secret-key

# OAuth (optional)
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GITHUB_CLIENT_ID=...
GITHUB_CLIENT_SECRET=...
FRONTEND_URL=http://localhost:5173
```

### Running

```bash
uvicorn app.main:app --reload --port 8000
```

- **API**: http://localhost:8000
- **Swagger Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Project Structure

```
app/
├── main.py                  # FastAPI entry point, lifespan hooks, route registration
├── config.py                # Pydantic settings (env-based configuration)
├── dependencies.py          # FastAPI dependency injection
│
├── api/                     # Route handlers
│   ├── auth.py              # Register, login, OAuth (Google/GitHub), token refresh/logout
│   ├── projects.py          # Upload ZIP, list/get projects
│   ├── analysis.py          # Trigger analysis, fetch reports, dependency graph, explain entity
│   ├── migration.py         # Trigger migration planning, get migration reports
│   ├── reports.py           # Report generation & PDF export
│   └── health.py            # Health check
│
├── models/                  # SQLAlchemy ORM models
│   ├── base.py              # Base model with audit fields
│   ├── user.py              # User, OAuth, brute-force tracking
│   ├── project.py           # Project with JSONB metadata
│   ├── file_analysis.py     # Per-file AI analysis results
│   ├── migration_report.py  # Migration strategy & recommendations
│   ├── refresh_token.py     # Token rotation tracking
│   └── audit_log.py         # Audit trail
│
├── schemas/                 # Pydantic request/response models
│   ├── auth.py              # Login, register, token, user schemas
│   ├── project.py           # Project create/list/detail schemas
│   ├── analysis.py          # Analysis request/response schemas
│   ├── migration.py         # Migration request/response schemas
│   └── agent_schemas.py     # Structured agent I/O schemas
│
├── services/                # Business logic
│   ├── auth_service.py      # Registration, login, JWT lifecycle, OAuth
│   ├── analysis_service.py  # Full analysis pipeline orchestration
│   ├── migration_service.py # Migration strategy planning
│   ├── ingestion_service.py # ZIP extraction, language/framework detection
│   ├── oauth_service.py     # Google & GitHub OAuth flows
│   └── report_service.py    # PDF/markdown report generation
│
├── agents/                  # Multi-agent AI system (OpenAI Agents SDK)
│   ├── orchestrator.py      # Central agent coordination
│   ├── file_analyzer.py     # Per-file code analysis agent
│   ├── architecture_agent.py# Architecture pattern extraction
│   ├── risk_assessor.py     # Security & performance risk identification
│   ├── code_explainer.py    # On-demand code entity explanation
│   ├── migration_planner.py # Strategy-specific migration planning
│   ├── report_generator.py  # Report generation agent
│   └── base.py              # Base agent classes
│
├── ai/                      # AI infrastructure (legacy, being replaced by agents/)
│   ├── client.py            # LLM client setup
│   ├── cache.py             # Response caching
│   ├── chunker.py           # Code chunking for context windows
│   └── prompts.py           # Prompt templates
│
├── core/                    # Infrastructure
│   ├── security.py          # JWT validation, current user extraction
│   ├── middleware.py        # Rate limiting, request logging, security headers
│   ├── exceptions.py        # Custom exception classes
│   ├── logging.py           # Structured logging with sensitive data masking
│   └── storage.py           # Azure Blob Storage (local fallback)
│
├── db/
│   └── session.py           # Async SQLAlchemy engine & session factory
│
├── guardrails/
│   └── validators.py        # Prompt injection detection, input sanitization
│
└── providers/
    └── factory.py           # LLM provider factory (OpenAI/OpenRouter/Azure)

alembic/                     # Database migrations
├── versions/
│   ├── 001_initial_postgresql_schema.py
│   └── 002_auth_upgrade.py
└── env.py

tests/                       # Test suite
├── conftest.py              # Fixtures (async client, event loop)
├── test_api.py              # Endpoint tests
├── test_analysis.py         # Analysis pipeline tests
└── test_ingestion.py        # Ingestion tests
```

## API Endpoints

### Authentication (`/api/auth`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register` | Create account |
| POST | `/login` | Email/password login (returns JWT) |
| GET | `/me` | Current user profile |
| POST | `/refresh` | Rotate access/refresh tokens |
| POST | `/logout` | Revoke refresh token |
| GET | `/google` | Google OAuth redirect |
| POST | `/google/callback` | Google OAuth callback |
| GET | `/github` | GitHub OAuth redirect |
| POST | `/github/callback` | GitHub OAuth callback |

### Projects (`/api/projects`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/` | Upload ZIP archive |
| GET | `/` | List user's projects |
| GET | `/{project_id}` | Get project details |

### Analysis (`/api/projects/{project_id}`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/analyze` | Trigger background analysis |
| GET | `/analysis` | Get full analysis report |
| GET | `/analysis/files` | Per-file analysis results |
| GET | `/analysis/file-content` | Raw file content from ZIP |
| GET | `/analysis/dependency-graph` | Dependency node/edge graph |
| POST | `/analysis/explain-entity` | Explain a code entity (cached) |

### Migration (`/api/projects/{project_id}`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/migrate` | Trigger migration plan generation |
| GET | `/migration` | Get migration report |

### Other

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/projects/{id}/generate-pdf-report` | Export PDF report |

## Architecture Highlights

- **Async-first**: Full async/await with SQLAlchemy AsyncSession, aiofiles, and async HTTP
- **Multi-agent AI**: Orchestrator coordinates specialized agents (file analysis, architecture, risk, migration planning)
- **Provider-agnostic**: Switch LLM providers (OpenAI, OpenRouter, Azure) via environment variables
- **Content-hash caching**: Avoids re-analyzing unchanged files
- **Security**: JWT + refresh token rotation, OAuth 2.0, brute-force protection, rate limiting, sensitive data masking
- **Background processing**: Analysis and migration run as FastAPI background tasks

## Testing

```bash
python -m pytest tests/ -v
```

Tests use `pytest-asyncio` with `httpx.AsyncClient` for in-process async API testing.

## Database Migrations

```bash
# Generate a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1
```