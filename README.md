# PolicyGuard AI
Local-first enterprise compliance intelligence — phase 02 starter.

## Run locally
Requires Python 3.12+ or Docker. Copy `.env.example` to `.env`, replace both demo keys with distinct random values, then run `docker compose up --build`. Open http://localhost:8000/docs. Authorize requests by supplying the `X-API-Key` header in each protected endpoint. Upload JSON with `title` and `content`, then query with `question`. Only use fictional documents.

Without Docker: `python -m venv .venv`, activate it, `pip install -r requirements-dev.txt`, set the two DEMO_KEY environment variables, and run `uvicorn app.main:app`. Run tests with `python -m pytest --cov=app`.

## Current architecture
FastAPI → demo key tenant resolver → SQLite document store → overlapping character chunks → lexical ranking → evidence excerpts. Content hashes prevent duplicate ingestion per tenant. Queries and deletes are scoped by tenant. No model inference or AWS calls occur.

## Verification
7 tests passed, 100% statement coverage for the current 56-statement starter, on Python 3.13.5. Docker and GitHub Actions configuration were not executed here. Coverage is not evidence of production security or retrieval accuracy.

## Roadmap
1. PostgreSQL/pgvector, migrations and document versions.
2. PDF parsing and robust chunk metadata.
3. Embeddings, full-text search, fusion, reranking and grounded LLM generation.
4. Compliance findings, evidence validation and human review.
5. Evaluation datasets, adversarial tests, observability and AWS adapters.
6. Terraform deployment after verifying free plan eligibility and cost.

## Limitations
SQLite is a deliberate lightweight bootstrap, not the final database. Demo static keys are not production authentication. Lexical retrieval is a baseline, not advanced RAG. No UI beyond API docs; no PDF ingestion, AWS deployment, or compliance decisions yet. Do not use with confidential documents or expose publicly.
