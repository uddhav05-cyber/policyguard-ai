# Phase 05 — evaluation scaffold

Run `python -m evaluations.benchmark` and `python -m pytest tests/test_evaluation.py` from the repository root. The benchmark contains six fictional documents and nine hand-authored questions (seven answerable and two unanswerable). It measures macro Recall@5, Precision@5 (fixed denominator), MRR@5, empty retrieval rate on unanswerable questions, and mean lexical retrieval time. This is an in-memory approximation of the v1 lexical ranking, not an API benchmark; tie breaking uses stable fixture IDs. Empty retrieval is not proof of answer abstention or injection resistance.

The suite is intentionally small and is not a representative held-out dataset. Actual PostgreSQL, BGE, reranking and Ollama comparisons remain pending. Do not claim faithfulness, model latency, security, or production accuracy from this benchmark. No AWS usage is needed.
