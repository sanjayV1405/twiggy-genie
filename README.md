# Twiggy Genie

Safety-first AI food ordering assistant built for the **India AI Open Round 2** competition.

- **Phase 01 (Approved):** Dataset intelligence, security threat modeling, database design, requirements matrix (`docs/`, `scripts/audit_dataset.py`, `reports/dataset_audit.json`).
- **Phase 02 (Current):** Modular FastAPI + SQLAlchemy 2.x + Alembic backend foundation, Next.js App Router + TypeScript + Tailwind frontend foundation, isolated pytest suite, and environment templates.

## Locked Technology Stack

| Layer | Technology |
| --- | --- |
| Backend API | Python 3.10+, FastAPI, Pydantic v2 |
| Database / ORM | Supabase PostgreSQL, SQLAlchemy 2.x, Alembic |
| MCP Server (upcoming) | Official Python MCP SDK |
| AI Models (upcoming) | Gemini (primary), DeepSeek (fallback) |
| Frontend | Next.js App Router, TypeScript, Tailwind CSS |
| Testing | Pytest, HTTPX |

## Repository Structure

```text
twiggy-genie/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── api/           # DI providers & versioned routers (/api/v1)
│   │   ├── core/          # Config, structured JSON logging, exceptions, security utils
│   │   ├── database/      # DeclarativeBase, engine, session & DB health probe
│   │   ├── middleware/    # Request correlation ID & structured access logs
│   │   ├── models/        # 12 SQLAlchemy 2.x ORM models
│   │   ├── schemas/       # Pydantic v2 request/response envelopes
│   │   ├── services/      # Business logic layer (health service in Phase 2)
│   │   └── main.py        # FastAPI app factory & entry point
│   ├── migrations/        # Alembic env & initial schema (0001_initial_schema)
│   └── tests/             # Isolated pytest suite
├── frontend/              # Minimal Next.js App Router + Tailwind foundation
├── docs/                  # Phase 1 & Phase 2 architecture/setup docs
├── scripts/               # Read-only dataset audit script
├── reports/               # Machine-readable audit report
└── 1797832421911-twiggy_genie_v1/  # Original read-only dataset (unmodified)
```

## Quick Start

See [`docs/LOCAL_SETUP.md`](./docs/LOCAL_SETUP.md) for full setup instructions and [`docs/DATABASE_SETUP.md`](./docs/DATABASE_SETUP.md) for Supabase PostgreSQL migrations.

- **Backend:** `cd backend && uvicorn app.main:app --reload --port 8000`
- **Health endpoint:** `GET http://localhost:8000/api/v1/health`
- **Tests:** `python -m pytest -v backend/tests`
- **Frontend:** `cd frontend && npm install && npm run dev`
- **Dataset audit (Phase 1):** `python scripts/audit_dataset.py`
