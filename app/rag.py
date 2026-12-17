"""Optional PostgreSQL retrieval backend; no paid services required."""
import hashlib
import math
from functools import lru_cache


def chunks(pages, size=900, overlap=200):
    if not 0 <= overlap < size:
        raise ValueError('invalid chunk overlap')
    for page, text in enumerate(pages, 1):
        for offset in range(0, len(text), size-overlap):
            piece = text[offset:offset+size]
            if piece.strip():
                yield page, offset, piece
            if offset+size >= len(text):
                break


def pdf_pages(data):
    import fitz
    if len(data) > 10_000_000:
        raise ValueError('PDF exceeds 10 MB')
    with fitz.open(stream=data, filetype='pdf') as doc:
        if doc.needs_pass or len(doc) > 100:
            raise ValueError('encrypted PDF or over 100 pages')
        pages = [p.get_text() for p in doc]
    if not any(p.strip() for p in pages):
        raise ValueError('no extractable text; OCR not supported yet')
    return pages


def fuse(rankings, k=60):
    scores, items = {}, {}
    for ranking in rankings:
        seen = set()
        for rank, item in enumerate(ranking, 1):
            key = item['id']
            if key in seen:
                continue
            seen.add(key)
            items[key] = item
            scores[key] = scores.get(key, 0) + 1/(k+rank)
    return [dict(items[key], rrf_score=scores[key]) for key in sorted(scores, key=lambda key: (-scores[key], key))]


@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('BAAI/bge-small-en-v1.5', trust_remote_code=False)


def embed(texts, query=False):
    if query:
        texts = ['Represent this sentence for searching relevant passages: '+t for t in texts]
    return model().encode(texts, normalize_embeddings=True).tolist()


def vector_literal(values):
    if len(values) != 384 or not all(math.isfinite(v) for v in values):
        raise ValueError('invalid embedding')
    return '['+','.join(map(str, values))+']'


class PgIndex:
    def __init__(self, dsn, encoder=embed):
        self.dsn, self.encoder = dsn, encoder

    def connect(self):
        import psycopg
        from psycopg.rows import dict_row
        return psycopg.connect(self.dsn, row_factory=dict_row)

    def ingest(self, tenant, title, pages):
        import json
        digest = hashlib.sha256(json.dumps(pages, ensure_ascii=False).encode()).hexdigest()
        parts = list(chunks(pages))
        if not parts:
            raise ValueError('empty document')
        vectors = self.encoder([p[2] for p in parts])
        with self.connect() as conn:
            for (page, offset, text), vector in zip(parts, vectors, strict=True):
                conn.execute('INSERT INTO rag_chunks (tenant,digest,title,page,offset_chars,content,embedding) VALUES (%s,%s,%s,%s,%s,%s,%s::vector) ON CONFLICT (tenant,digest,page,offset_chars) DO NOTHING', (tenant,digest,title,page,offset,text,vector_literal(vector)))
        return {'digest':digest,'chunks':len(parts)}

    def search(self, tenant, question, limit=5):
        v = vector_literal(self.encoder([question], query=True)[0])
        with self.connect() as conn:
            lexical = conn.execute("SELECT id,digest,title,page,offset_chars,content FROM rag_chunks WHERE tenant=%s AND search_vector @@ plainto_tsquery('english',%s) ORDER BY ts_rank_cd(search_vector,plainto_tsquery('english',%s)) DESC,id LIMIT 20", (tenant,question,question)).fetchall()
            semantic = conn.execute('SELECT id,digest,title,page,offset_chars,content FROM rag_chunks WHERE tenant=%s ORDER BY embedding <=> %s::vector,id LIMIT 20', (tenant,v)).fetchall()
        return fuse([lexical,semantic])[:limit]
