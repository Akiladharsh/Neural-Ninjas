# AI Regulatory Change & Compliance Copilot

Hackathon MVP for reviewing regulatory updates against an internal policy handbook and
control register. The application is an assistive workflow: regulatory interpretations,
citations, severity, and proposed actions require compliance-officer review.

## Demo workflow

The backend supports PDF upload, clause extraction, structured obligation extraction with
Gemini, OpenAI, or Azure OpenAI, Chroma-backed handbook/control retrieval, gap and severity
analysis, draft actions, officer review, an append-only audit log, and dashboard queries.
The local demo uses deterministic hashed-token embeddings for retrieval (no model download);
configure an approved embedding provider before relying on semantic similarity in production.
If LLM credentials are not available, run the offline seed for an end-to-end walkthrough:

```powershell
cd backend
python -m scripts.seed_demo
```

The seed creates three **simulated training scenarios** (not genuine RBI, SEBI, or IRDAI
instruments), a mock control workbook, and pending findings. This avoids presenting
fabricated legal notices as real circulars. Real uploaded documents are analyzed only when an LLM provider is configured. All outputs
are drafts requiring officer review.

## Configure the LLM

Copy `backend/.env.example` to `backend/.env`. For Gemini, set `LLM_PROVIDER=gemini` and
provide `GEMINI_API_KEY`; `GEMINI_MODEL` defaults to `gemini-2.5-flash`. To use the standard
OpenAI API, set `LLM_PROVIDER=openai`, `OPENAI_API_KEY`, and `OPENAI_MODEL`. For Azure OpenAI,
set `LLM_PROVIDER=azure_openai` and provide `AZURE_OPENAI_ENDPOINT`,
`AZURE_OPENAI_API_KEY`, and `AZURE_OPENAI_DEPLOYMENT`. Keep API keys in `backend/.env`;
never commit or share that file.

## Run the backend (Windows PowerShell)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Verify at `http://127.0.0.1:8000/api/v1/health` or open `http://127.0.0.1:8000/docs`.
Start the frontend in a second PowerShell window; it is available at `http://localhost:5173`.

Run tests:

```powershell
cd backend
pytest
```

Core API paths are under `/api/v1`: `/ingest`, `/pipeline/run`, `/obligations`,
`/findings`, `/findings/{id}/review`, `/audit`, and `/dashboard/summary`.

## Frontend

```powershell
cd frontend
npm install
npm run dev
```

