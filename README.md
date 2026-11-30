# AI Regulatory Change & Compliance Copilot

Hackathon demo for ingesting regulatory PDFs, extracting obligations with clause citations, mapping gaps to an internal handbook/control register, drafting owner tasks, and collecting compliance-officer decisions.

**Assumption:** the bundled mock handbook is the approved baseline for demo Q&A; generated seed PDFs are training scenarios, not authentic circulars.

## What is implemented

- PDF upload with file size/type checks and entity-applicability tagging.
- PDF clause extraction, repeated-clause page labels, structured LLM extraction, and clause-level citations.
- Policy/control retrieval, severity/confidence scoring, draft policy clauses and separate owner tasks.
- Officer review with blank-edit validation, approve/edit/reject actions, published-policy storage, and a hash-chained audit trail with a verification endpoint.
- Circular, obligation, finding, dashboard, and audit APIs.
- Q&A limited to the approved handbook and clauses published by an approval.
- A separate RAG regulation assistant retrieves relevant uploaded PDF clauses and linked findings, then uses the configured LLM to answer with validated citations; offline mode returns retrieved excerpts without generation.
- In-memory sample PII scanning that returns field/category metadata, not raw values.
- Optional RSS polling for configured HTTPS regulator feeds on approved regulator domains.

The demo seed creates three **simulated training scenarios** (not RBI, SEBI, IRDAI, or CERT-In circulars). For a real-document demo, obtain 3–5 public PDFs from the regulator and upload them through the Circulars page. Replace the mock handbook/control register with approved organization data before using real decisions.

Four official sample PDFs from CERT-In and the Gazette of India are also included
in `backend/app/data/regulatory_samples/`. Their source links and caveats are in
`SOURCES.md` in that folder. After configuring the Gemini key, seed and process
them from the `backend/` directory with `python -m scripts.seed_official_documents`.

## Run locally

Requirements: Python 3.11+ and Node.js 20.19+ or 22.12+.

### Backend

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
python -m scripts.seed_demo
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the API or check `http://127.0.0.1:8000/api/v1/health`. On Windows, activate with `.venv\Scripts\Activate.ps1`.

Choose `LLM_PROVIDER=gemini`, `openai`, or `azure_openai` in `.env`, then set the matching model/deployment and API key. Provider-specific keys take precedence over `LLM_API_KEY`. Keep secrets in `.env`; never commit it. Gemini retries transient 429/5xx responses according to `LLM_RATE_LIMIT_RETRIES`; explicit quota-exhaustion errors fail immediately.

For an API-free demo, set `LLM_PROVIDER=offline` and restart the backend. Offline extraction uses deterministic keyword heuristics, is visibly marked **OFFLINE** in the UI and health response, and is not equivalent to LLM analysis or suitable for compliance decisions.

### Frontend

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to the backend on port 8000. If a custom API origin is needed, set `VITE_API_BASE_URL`.

### Tests and quality checks

```bash
cd backend
pytest
ruff check app tests
black --check app tests
mypy --strict app
```

```bash
cd frontend
npm run lint
npm run build
```

The frontend build runs both `tsc -b` and `vite build`.

## API

All routes use `/api/v1`: `health`, `ingest`, `pipeline/run`, `circulars`, `obligations`, `findings`, `findings/{id}/review`, `audit`, `audit/verify`, `dashboard/summary`, `qa`, `qa/regulations`, `pii/scan`, and `regulators/poll`.

Set `REGULATOR_FEEDS` to a JSON object of regulator names and RSS URLs to enable polling; URLs must use HTTPS and an approved regulator domain. Polling returns feed entries but does not ingest or interpret them automatically.

## Demo and production boundary

This is a local MVP, not a production compliance system. The included handbook, controls, and hashed-token retrieval are demo inputs; confidence scores are heuristic, not calibrated probabilities. Before production use, add authenticated role-based access, durable transactional audit/review writes, database migrations, validated semantic retrieval, deployment/backup controls, and regulatory/legal validation. AI output must be independently reviewed and is not legal advice.
