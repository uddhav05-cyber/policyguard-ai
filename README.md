# PolicyGuard AI

Local-first compliance evidence workspace. Index fictional policies, find passages with hybrid retrieval, extract cited answers, and review narrow policy findings.

## What works in the prototype

- FastAPI with tenant-scoped demo keys.
- PostgreSQL + pgvector, full-text and vector retrieval with reciprocal rank fusion.
- PDF text extraction, page-aware overlapping chunks and content-hash deduplication.
- Optional local BGE embeddings, MiniLM reranking and Ollama generation constrained to source quotes.
- LangGraph password-policy investigation with evidence validation and persisted human review.
- Responsive browser workspace with document library, evidence search and investigation review.
- Synthetic retrieval evaluation and GitHub Actions checks.
- Optional Bedrock Converse model adapter, shared quote validator, per-request inference telemetry and a fixed-evidence comparison runner; see [Phase 11](docs/phase11.md).
- Terraform configuration and mock-plan guardrail tests for private S3 and restricted IAM policies; see [Phase 12](docs/phase12.md).
- Optional S3 original-source archive (off by default), with restricted IAM policy example; see [Phase 10](docs/phase10.md).

## Run locally

For the advanced API and workspace, follow [Phase 03](docs/phase03.md) and [Phase 06](docs/phase06.md). Configure distinct demo tenant keys, PostgreSQL and the local models. Run `uvicorn app.advanced:app` and open http://127.0.0.1:8000/workspace/. API documentation is at http://127.0.0.1:8000/docs. Only use fictional policies.

The older SQLite lexical baseline can still run separately using `docker compose up --build` after configuring `.env`, or `uvicorn app.main:app` after installing requirements and setting the keys. It does not share its documents with v2.

## Architecture

```mermaid
flowchart LR
    UI[Browser workspace] --> API[FastAPI / demo tenant resolver]
    API --> PDF[Text / PDF ingestion]
    PDF --> PG[(PostgreSQL + pgvector)]
    PDF -. Optional original bytes .-> S3[(Amazon S3)]
    API --> RAG[Hybrid retrieval + RRF]
    PG --> RAG
    RAG --> RR[Optional reranking]
    RR --> LLM[Ollama or opt-in Bedrock]
    LLM --> V[Quote validation]
    RAG --> G[LangGraph rule inspection + verification]
    G --> H[Human review]
    H --> DB[(SQLite audit records)]
```

## Verification

- `python -m pytest --cov=app --cov=evaluations -ra` (see CI for PostgreSQL service setup).
- `python -m evaluations.benchmark` (small synthetic lexical benchmark).
- Browser smoke tests: see [Phase 09](docs/phase09.md).
- See [GitHub Actions](https://github.com/uddhav05-cyber/policyguard-ai/actions) for actual run results.

The earlier CI run passed tests, Ruff and Bandit; dependency scanning failed on Starlette. Phase 10 updates FastAPI/Starlette constraints; consult CI for remediation status. Browser tests use API fixtures and are not proof of real model or database performance. Full real-model evaluation, production authentication and deployment are not complete. No AWS resources have been created.

## Roadmap

1. Resolve dependency vulnerabilities and validate full browser-to-backend workflows.
2. Measure actual retrieval quality, reranking and grounded generation on a larger labelled dataset.
3. Improve review history, document lifecycle, authorization and observability.
4. Validate the optional S3 adapter against a budget-approved account, validate the opt-in Bedrock adapter, and review the Terraform plan before any approved provisioning.

## Limitations

Demo static keys are not production authentication. Exact vector search is intended for a small dataset. Grounded excerpts are not proof of relevance or truth. The audit only checks retrieved numeric password statements against a user-defined benchmark; it is not a legal or compliance assessment. No confidential documents or public deployment.

