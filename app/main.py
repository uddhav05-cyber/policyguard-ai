import os, re, sqlite3, hashlib, uuid, hmac
from contextlib import contextmanager
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel, Field

app = FastAPI(title='PolicyGuard AI', version='0.1.0')

@contextmanager
def db():
    c = sqlite3.connect(os.getenv('DB_PATH','policyguard.db'))
    c.row_factory = sqlite3.Row
    try:
        c.execute('CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, tenant TEXT NOT NULL, title TEXT, digest TEXT, content TEXT, UNIQUE(tenant,digest))')
        yield c
        c.commit()
    finally:
        c.close()

def tenant(x_api_key: str = Header(default='')):
    # Local demo only; production must use verified identity and membership.
    keys = {name: os.getenv('DEMO_KEY_'+name.upper(), '') for name in ('alpha','beta')}
    if not all(keys.values()) or keys['alpha'] == keys['beta']:
        raise HTTPException(503, 'Demo authentication not configured safely')
    for name, key in keys.items():
        if hmac.compare_digest(key.encode(), x_api_key.encode()):
            return name
    raise HTTPException(401,'Invalid API key')

class Document(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    content: str = Field(min_length=1,max_length=100000)

class Query(BaseModel):
    question: str = Field(min_length=1,max_length=1000)

@app.get('/health')
def health(): return {'status':'ok'}

@app.post('/v1/documents')
def ingest(doc: Document, org: str = Depends(tenant)):
    digest=hashlib.sha256(doc.content.encode()).hexdigest()
    with db() as c:
        c.execute('INSERT OR IGNORE INTO documents VALUES (?,?,?,?,?)',(str(uuid.uuid4()),org,doc.title,digest,doc.content))
        row=c.execute('SELECT id,title FROM documents WHERE tenant=? AND digest=?',(org,digest)).fetchone()
        return dict(row)

@app.get('/v1/documents')
def documents(org: str = Depends(tenant)):
    with db() as c:
        return [dict(r) for r in c.execute('SELECT id,title FROM documents WHERE tenant=?',(org,))]

@app.delete('/v1/documents/{doc_id}')
def delete(doc_id: str, org: str = Depends(tenant)):
    with db() as c:
        if not c.execute('DELETE FROM documents WHERE id=? AND tenant=?',(doc_id,org)).rowcount: raise HTTPException(404,'Not found')
    return {'deleted':True}

def tokens(s): return set(re.findall(r'\b\w+\b',s.lower()))

@app.post('/v1/query')
def query(q: Query, org: str = Depends(tenant)):
    terms=tokens(q.question)-{'a','the','is','what','are','of','in','to','for','and','how','does'}
    hits=[]
    with db() as c:
        for r in c.execute('SELECT * FROM documents WHERE tenant=?',(org,)):
            for offset in range(0,len(r['content']),700):
                chunk=r['content'][offset:offset+900]
                score=len(terms & tokens(chunk))
                if score: hits.append({'document_id':r['id'],'title':r['title'],'offset':offset,'excerpt':chunk,'score':score})
    hits.sort(key=lambda h:(-h['score'],h['document_id'],h['offset']))
    return {'status':'evidence_found' if hits else 'insufficient_evidence','mode':'lexical_baseline','evidence':hits[:5]}
