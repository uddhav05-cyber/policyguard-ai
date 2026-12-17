"""Small, synthetic retrieval smoke benchmark; no models or network."""
import json
import re
from pathlib import Path
from statistics import mean
from time import perf_counter

STOP = set('a the is what are of in to for and how does'.split())

def tokens(text):
    return set(re.findall(r'\b\w+\b', text.lower()))

def lexical(question, documents):
    terms = tokens(question) - STOP
    scored = [(len(terms & tokens(d['text'])), d['id']) for d in documents]
    return [key for score, key in sorted(scored, key=lambda p: (-p[0], p[1])) if score]

def metrics(ranked, relevant, k=5):
    if k <= 0:
        raise ValueError('k must be positive')
    gold = set(relevant)
    if not gold:
        raise ValueError('unanswerable questions are scored separately')
    top = list(dict.fromkeys(ranked))[:k]
    hits = len(set(top) & gold)
    return {'recall': hits / len(gold), 'precision': hits / k,
            'mrr': next((1/i for i, key in enumerate(top, 1) if key in gold), 0.0)}

def evaluate(dataset, retrieve=lexical, k=5):
    rows, negatives, timings = [], [], []
    for item in dataset['questions']:
        start = perf_counter()
        ranked = retrieve(item['question'], dataset['documents'])
        timings.append((perf_counter()-start)*1000)
        if item['relevant']:
            rows.append(metrics(ranked, item['relevant'], k))
        else:
            negatives.append(not ranked)
    return {'k': k, 'answerable': len(rows), 'unanswerable': len(negatives),
            'macro': {key: mean(row[key] for row in rows) for key in ('recall','precision','mrr')} if rows else None,
            'empty_retrieval_rate': mean(negatives) if negatives else None,
            'mean_retrieval_ms': mean(timings) if timings else None}

if __name__ == '__main__':
    data = json.loads(Path(__file__).with_name('dataset.json').read_text())
    print(json.dumps(evaluate(data), indent=2))
