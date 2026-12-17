# Phase 07: integration and security

The previous GitHub Actions run at ff740c2 reported success, but optional dependencies were not explicitly installed. The revised CI adds a dedicated PostgreSQL/pgvector service, PDF and LangGraph dependencies, evaluation execution, and a separate security job. The database test uses deterministic fake embeddings, not BGE. The test database credentials are disposable CI-only values.

Demo authentication now rejects missing or identical tenant keys. Empty audit results are distinguished from reviewed findings. These changes do not constitute production authentication, RLS, rate limiting or comprehensive prompt-injection defense.

Run python -m pytest --cov=app --cov=evaluations -ra locally after installing requirements-dev.txt and requirements-audit.txt. Set TEST_RAG_DATABASE_URL only to a dedicated test database initialized with sql/001_rag.sql. Real BGE/MiniLM/Ollama inference, coverage targets, security scanner results and full retrieval comparisons remain unverified. No AWS provisioning.
