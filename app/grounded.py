"""Evidence-constrained extraction shared by all model providers."""
import math
from functools import lru_cache
from app.providers import Inference, configured_provider


@lru_cache(maxsize=1)
def cross_encoder():
    from sentence_transformers import CrossEncoder
    return CrossEncoder('cross-encoder/ms-marco-MiniLM-L6-v2', trust_remote_code=False)


def rerank(question, evidence, scorer=None, limit=5):
    if not evidence:
        return []
    pairs = [(question, row['content']) for row in evidence]
    scores = list((scorer or cross_encoder().predict)(pairs))
    if len(scores) != len(evidence) or not all(math.isfinite(float(s)) for s in scores):
        raise ValueError('invalid reranker scores')
    return [row for _, row in sorted(zip(scores, evidence), key=lambda p: -float(p[0]))][:limit]


def answer(question, evidence, provider=None, scorer=None):
    abstain = {'status': 'insufficient_evidence', 'answer': None, 'citations': []}
    selected = rerank(question, evidence, scorer)
    if not selected:
        return abstain
    sources = {row['id']: row for row in selected}
    output = (provider if provider is not None else configured_provider())(question, [{'id': r['id'], 'title': r['title'], 'content': r['content']} for r in selected])
    metadata = {}
    if isinstance(output, Inference):
        metadata = {'inference': output.metadata()}
        output = output.output
        abstain.update(metadata)
    if not isinstance(output, dict) or not isinstance(output.get('quotes'), list) or not 1 <= len(output['quotes']) <= 5:
        return abstain
    citations = []
    for item in output['quotes']:
        if not isinstance(item, dict) or type(item.get('id')) is not int or not isinstance(item.get('quote'), str):
            return abstain
        row = sources.get(item['id'])
        quote = item['quote'].strip()
        if not row or not quote or quote not in row['content']:
            return abstain
        citations.append({'id': row['id'], 'title': row['title'], 'page': row['page'], 'quote': quote})
    return {'status': 'evidence_found', 'answer': '\n'.join(c['quote'] for c in citations), 'citations': citations, **metadata}
