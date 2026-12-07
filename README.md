# Orchestrix AI

> Autonomous Multi-Agent Software Engineering Platform

Orchestrix AI is a full-stack multi-agent engineering platform built with **FastAPI**, **Next.js 16 (App Router)**, **PostgreSQL (Neon)**, and **Tree-sitter** repository intelligence. It connects GitHub repositories, indexes codebases, and coordinates six specialist AI engineering agents under human-in-the-loop approval gates.

---

## Specialist Agents

| Agent | Role |
|---|---|
| **DevPilot** | Repository-aware planning, code generation, automated review, and sandboxed validation with human approval gates. |
| **ImpactMind** | AST blast-radius analysis, breaking-change detection, and regression risk scoring. |
| **TestPilot** | Framework detection, test suite generation, approval gating, and sandboxed test execution. |
| **SecureFlow** | SAST, secret detection (with redaction), dependency auditing, and immutable audit-retained findings. |
| **FlowForge** | Visual DAG workflow builder, orchestration engine, and execution audit logs. |
| **DevMemory** | Persistent engineering memory, architectural decision records (ADRs), and semantic retrieval. |

---

## Tech Stack

- **Frontend**: Next.js 16, React, TypeScript, Tailwind CSS, Lucide Icons, Vitest + Testing Library.
- **Backend**: Python 3.11+, FastAPI, SQLAlchemy (async), Alembic, Pydantic Settings, `uv`.
- **Database & Intelligence**: PostgreSQL (with `pgvector` / Neon), Tree-sitter multi-language AST parsing, optional Neo4j & Redis.
- **AI Providers**: Google Gemini, Mistral AI, and optional local offline GGUF fallback (`Qwen2.5-Coder-0.5B-Instruct` via `llama.cpp`).

---

## Project Structure

```text
Orchestrix AI/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── api/v1/              # Versioned REST API routers & schemas
│   │   ├── core/                # Configuration & security settings
│   │   ├── db/                  # SQLAlchemy models & async session
│   │   └── services/            # Agent engines (DevPilot, ImpactMind, TestPilot, SecureFlow, FlowForge, DevMemory)
│   ├── tests/                   # Pytest unit, integration & security suites
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router pages
│   │   ├── components/          # UI & dashboard components
│   │   ├── lib/                 # Typed API clients
│   │   └── __tests__/           # Vitest suites
│   └── package.json
├── .env.example                 # Sanitized environment template
└── README.md
```

---

## Quick Start

### 1. Prerequisites
- **Python 3.11+** and **`uv`** (`pip install uv`)
- **Node.js 20+** and **npm 10+**
- **PostgreSQL** (e.g. Neon)

### 2. Environment Configuration
Copy `.env.example` to `.env` and fill in your credentials (Database URL, Google OAuth, GitHub OAuth, and AI provider keys):

```powershell
copy .env.example .env
```

### 3. Backend Setup & Migrations
```powershell
cd backend
uv sync
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 4. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

---

## Running Tests

### Backend (`pytest`, `ruff`, `mypy`)
```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests/ -q
backend\.venv\Scripts\ruff.exe check backend/app
backend\.venv\Scripts\mypy.exe backend/app
```

### Frontend (`vitest`, `tsc`, `next build`)
```powershell
npm --prefix frontend test -- --run --pool=vmThreads
frontend\node_modules\.bin\tsc.cmd -p frontend\tsconfig.json --noEmit
npm --prefix frontend run build
```
