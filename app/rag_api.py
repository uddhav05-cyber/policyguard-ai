import os
from fastapi import APIRouter, Depends, HTTPException, Request
from app.main import tenant, Query
from app.rag import PgIndex, pdf_pages
from pydantic import BaseModel, Field

router = APIRouter(prefix='/v2')

class TextDocument(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    content: str = Field(min_length=1,max_length=100000)

def index():
    dsn = os.getenv('RAG_DATABASE_URL')
    if not dsn:
        raise HTTPException(503,'RAG database not configured')
    return PgIndex(dsn)

@router.post('/documents')
def ingest(doc: TextDocument, org: str = Depends(tenant), store: PgIndex = Depends(index)):
    return store.ingest(org,doc.title,[doc.content])

@router.post('/pdf')
async def ingest_pdf(request: Request, title: str, org: str = Depends(tenant), store: PgIndex = Depends(index)):
    from starlette.concurrency import run_in_threadpool
    if not 1 <= len(title) <= 200:
        raise HTTPException(422,'Invalid title')
    data = bytearray()
    async for part in request.stream():
        if len(data)+len(part)>10_000_000:
            raise HTTPException(413,'PDF exceeds 10 MB')
        data.extend(part)
    try:
        pages = await run_in_threadpool(pdf_pages, bytes(data))
    except (ValueError, RuntimeError):
        raise HTTPException(422,'Invalid or unsupported PDF')
    return await run_in_threadpool(store.ingest,org,title,pages)

@router.post('/query')
def query(q: Query, org: str = Depends(tenant), store: PgIndex = Depends(index)):
    return {'mode':'hybrid_retrieval','evidence':store.search(org,q.question)}

@router.post('/answer')
def grounded_answer(q: Query, org: str = Depends(tenant), store: PgIndex = Depends(index)):
    from app.grounded import answer
    try:
        return answer(q.question, store.search(org, q.question, limit=20))
    except (OSError, ValueError, KeyError, RuntimeError):
        raise HTTPException(503, 'Local model or retrieval unavailable')

@router.get('/documents')
def list_indexed_documents(org: str = Depends(tenant), store: PgIndex = Depends(index)):
    with store.connect() as conn:
        return conn.execute('SELECT digest, min(title) AS title, count(*) AS chunks FROM rag_chunks WHERE tenant=%s GROUP BY digest ORDER BY min(title), digest', (org,)).fetchall()
