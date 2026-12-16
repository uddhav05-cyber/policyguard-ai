# Architecture decisions

- ADR-001: local-first; no cloud credentials or paid inference for baseline tests.
- ADR-002: start with deterministic lexical retrieval and SQLite to validate API contracts; migrate to PostgreSQL/pgvector before advanced RAG. Preserve a baseline for comparative evaluation.
- ADR-003: tenant identity is resolved server-side from demo keys; replace with verified identity and database row-level security before production.
- ADR-004: return source excerpts and offsets rather than generate unsupported answers. Future generation must validate citations and abstain where evidence is insufficient.
- ADR-005: eventual S3/SQS ingestion will require idempotency, retries and dead-letter handling. Cloud deployment is gated on budget and eligibility checks.
