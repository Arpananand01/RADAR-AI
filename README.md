# RADAR AI — Market Research & Product Opportunity Intelligence

RADAR AI is an AI-powered market research and product opportunity intelligence platform designed for aspiring entrepreneurs, startup founders, small business owners, and market researchers.

## Intended Architecture

```text
Next.js -> FastAPI -> Research Orchestrator -> Scrapingdog APIs -> MongoDB -> LLM (Phase 3)
```

> **Current Progress:**
> - **Phase 1:** Project structure, responsive Next.js + Tailwind CSS dashboard shell, FastAPI setup, and MongoDB health connectivity.
> - **Phase 2:** Backend REST APIs (`/api/v1/*`), background research execution, modular Research Orchestrator, Scrapingdog placeholder integrations, data normalization & validation, configurable opportunity scoring, and MongoDB persistence. LLM report generation is deferred to Phase 3.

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
│   │   ├── api/               # Router aggregation, dependencies, & v1 routes
│   │   ├── core/config.py     # Shared environment, CORS, & scoring settings
│   │   ├── db/                # MongoDB connection & research repository
│   │   ├── research/          # Orchestrator, modular collectors, Scrapingdog placeholders, normalizer, metrics, scoring
│   │   └── main.py            # FastAPI application entry point
│   ├── tests/                 # Phase 2 pytest verification suite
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

Verify the health endpoint at `http://localhost:8000/health` and interactive OpenAPI docs at `http://localhost:8000/docs`.

#### Phase 2 API Endpoints

- `POST /api/v1/research` — Start background research (`product_category`, `target_city`, `target_audience`)
- `GET /api/v1/research/{id}` — Retrieve job status and module progress
- `GET /api/v1/research/{id}/results` — Retrieve collected data, normalized metrics, and opportunity scoring
- `GET /api/v1/opportunities` — List scored opportunities
- `GET /api/v1/opportunities/{id}` — Retrieve opportunity details and score breakdown
- `GET /api/v1/reports/{id}` — Retrieve report metadata (Phase 3 LLM pending)
- `GET /api/v1/history` — List research history
- `GET /health` — Backend and MongoDB health status

Run backend tests:

```bash
cd backend
pytest tests -v
```

### 3. Frontend (Next.js)

```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

Open `http://localhost:3000` in your browser.
