# Backend

Assumption: the bundled handbook is the approved baseline for demo Q&A; seeded PDFs are synthetic training scenarios.

## Setup

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
```

Set `LLM_PROVIDER` and the matching provider key/model in `.env`, then run. Gemini retries transient rate limits and service errors according to `LLM_RATE_LIMIT_RETRIES`, but stops immediately for explicit quota exhaustion.

To demo without a provider key, set `LLM_PROVIDER=offline`. The offline extractor uses keyword heuristics only; the UI and `/api/v1/health` label this mode clearly. Treat its output as a demo, not compliance advice.

```bash
python -m scripts.seed_demo
uvicorn app.main:app --reload
```

The seed creates a mock control workbook and three clearly labeled synthetic PDFs. For real evaluation, upload public regulator PDFs in the UI or with `POST /api/v1/ingest`.

## Official sample documents

Four public sample PDFs from CERT-In and the Gazette of India are available in
`app/data/regulatory_samples/`; source links and caveats are listed in
`app/data/regulatory_samples/SOURCES.md`. To ingest and process them with the
configured LLM provider, run:

```bash
python -m scripts.seed_official_documents
```

The script skips files already ingested by content hash. It does not replace the
synthetic demo seed.

The Q&A page keeps approved-policy answers separate from regulatory RAG. The
regulatory assistant retrieves clauses from uploaded PDFs and linked findings,
then asks the configured LLM to answer from that context and cite retrieved
source IDs. In offline mode it returns retrieved excerpts without LLM generation.

## Validation

```bash
pytest
ruff check app tests
black --check app tests
mypy --strict app
```

Runtime data is kept in the configured SQLite database, Chroma directory, and circular upload directory. Secrets belong in `.env`, not source control.
