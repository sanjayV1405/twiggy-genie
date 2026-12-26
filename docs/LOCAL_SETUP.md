# Local Setup Guide — Twiggy Genie

## 1. Prerequisites

- **Python:** 3.10+ (verified on 3.10.11)
- **Node.js:** 20+ (verified on v22.19.0) & npm 10+
- **PostgreSQL:** Supabase PostgreSQL project (recommended) or local PostgreSQL 15+

## 2. Environment Configuration

1. Copy the root template:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Fill in your local/Supabase values in `.env` (never commit `.env`).
3. For the frontend:
   ```powershell
   Copy-Item frontend\.env.example frontend\.env.local
   ```

## 3. Backend Setup & Startup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Apply database migrations (requires DATABASE_URL pointing to PostgreSQL)
alembic upgrade head

# Start FastAPI dev server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify:
- Health endpoint: `http://localhost:8000/api/v1/health`
- Interactive OpenAPI docs: `http://localhost:8000/docs`

## 4. Running Tests

From the workspace root (or inside `backend/`):

```powershell
$env:PYTHONPATH = "backend"
python -m pytest -v backend/tests
```

The test suite uses isolated in-memory SQLite databases and mocked connectivity probes; it never touches production data.

## 5. Frontend Setup & Startup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. The landing page displays live connectivity status from `NEXT_PUBLIC_API_BASE_URL/health`.

## 6. Dataset Audit (Phase 1)

```powershell
python scripts/audit_dataset.py
```
