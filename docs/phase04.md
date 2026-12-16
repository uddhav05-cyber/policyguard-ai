# Phase 04 — extractive grounded generation

Follow Phase 03 setup in docs/phase03.md. Install Ollama locally, run ollama pull qwen2.5:3b, and ensure Ollama listens at 127.0.0.1:11434. Start uvicorn app.advanced:app. POST /v2/answer with JSON question and X-API-Key. First reranking downloads cross-encoder/ms-marco-MiniLM-L6-v2. The optional OLLAMA_MODEL environment variable selects the local model.

The pipeline retrieves up to 20 candidates, reranks to five, requests verbatim evidence, checks exact quotation membership and source IDs, and constructs an extractive answer. It abstains on malformed or unsupported quotations. Exact membership does not prove relevance, completeness, or prompt-injection resistance. No relevance threshold is calibrated yet.

Local tests: python -m pytest -q --cov=app — 23 passed in 0.85s; overall statement coverage 63%, app/grounded.py 83%. Tests use mock provider and scorer. PostgreSQL, real model inference, Docker, API integration, and benchmark quality are not verified. No AWS resources provisioned.
