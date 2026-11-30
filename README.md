# RADAR AI — Phase 1: Project Foundation and Frontend

RADAR AI is an AI-powered market research and product opportunity intelligence platform designed for aspiring entrepreneurs, startup founders, small business owners, and market researchers.

## Intended Architecture

```text
Next.js -> FastAPI -> Research Orchestrator -> Scrapingdog -> MongoDB -> LLM
```

> **Phase 1 Scope:** Project structure, responsive Next.js + Tailwind CSS dashboard shell with empty states, FastAPI backend setup (`GET /health` and Phase 1 placeholder endpoints), MongoDB connectivity, and frontend-backend API wiring. The Research Orchestrator, Scrapingdog integrations, and LLM synthesis will be implemented in subsequent phases.

## Project Structure

```text
RADAR AI/
├── frontend/                  # Next.js (App Router), React, Tailwind CSS
│   ├── src/
│   │   ├── app/               # Layout, global styles, main dashboard page
│   │   ├── components/        # Sidebar (Research History), ResearchInputForm, DashboardSectionCard
│   │   └── lib/api.ts         # FastAPI communication layer
│   ├── .env.example
│   ├── next.config.ts
│   ├── package.json
│   ├── postcss.config.mjs
│   └── tsconfig.json
├── backend/                   # Python + FastAPI
│   ├── app/
│   │   ├── api/               # Router aggregation & route modules (/health, /api/research)
│   │   ├── core/config.py     # Shared environment & CORS settings
│   │   ├── db/mongodb.py      # MongoDB connection & health check
│   │   ├── research/          # Prepared boundary for Phase 2+ orchestrator, Scrapingdog, LLM
│   │   └── main.py            # FastAPI application entry point
│   ├── .env.example
│   └── requirements.txt
└── README.md
```

## Running Locally

### 1. Prerequisites

- Node.js 18+ and npm
- Python 3.11+
- MongoDB (local instance or MongoDB Atlas URI)

### 2. Backend (FastAPI + MongoDB)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Update MONGODB_URI if using a remote cluster
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify the health endpoint at `http://localhost:8000/health`.

### 3. Frontend (Next.js)

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open `http://localhost:3000` in your browser.
