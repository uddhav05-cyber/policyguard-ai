import os
import uuid
import pytest

@pytest.mark.skipif(not os.getenv('TEST_RAG_DATABASE_URL'), reason='dedicated test database required')
def test_pg_ingestion_isolation_and_search():
    from app.rag import PgIndex
    def encoder(texts, query=False):
        return [[1.0]+[0.0]*383 for _ in texts]
    store = PgIndex(os.environ['TEST_RAG_DATABASE_URL'], encoder=encoder)
    a,b = str(uuid.uuid4()),str(uuid.uuid4())
    try:
        store.ingest(a,'Policy A',['Passwords require 14 characters.'])
        store.ingest(a,'Policy A',['Passwords require 14 characters.'])
        store.ingest(b,'Policy B',['Backups run daily.'])
        assert [r['title'] for r in store.search(a,'passwords')] == ['Policy A']
        assert [r['title'] for r in store.search(b,'passwords')] == ['Policy B']
    finally:
        with store.connect() as conn:
            conn.execute('DELETE FROM rag_chunks WHERE tenant IN (%s,%s)', (a,b))
