import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setenv('DB_PATH',str(tmp_path/'test.db'))
    monkeypatch.setenv('DEMO_KEY_ALPHA','alpha-test')
    monkeypatch.setenv('DEMO_KEY_BETA','beta-test')
    return TestClient(app)

A={'X-API-Key':'alpha-test'}
B={'X-API-Key':'beta-test'}
D={'title':'Security policy','content':'Passwords must contain 14 characters.'}

def test_health(client): assert client.get('/health').json()=={'status':'ok'}
def test_auth(client): assert client.get('/v1/documents').status_code==401
def test_idempotent(client):
    a=client.post('/v1/documents',json=D,headers=A).json()
    b=client.post('/v1/documents',json=D,headers=A).json()
    assert a==b and len(client.get('/v1/documents',headers=A).json())==1
def test_retrieval(client):
    client.post('/v1/documents',json=D,headers=A)
    r=client.post('/v1/query',json={'question':'Passwords characters'},headers=A).json()
    assert r['evidence'][0]['excerpt']==D['content']
def test_isolation(client):
    doc=client.post('/v1/documents',json=D,headers=A).json()
    assert client.get('/v1/documents',headers=B).json()==[]
    assert client.post('/v1/query',json={'question':'Passwords'},headers=B).json()['status']=='insufficient_evidence'
    assert client.delete('/v1/documents/'+doc['id'],headers=B).status_code==404
def test_delete(client):
    doc=client.post('/v1/documents',json=D,headers=A).json()
    assert client.delete('/v1/documents/'+doc['id'],headers=A).status_code==200
    assert client.get('/v1/documents',headers=A).json()==[]
def test_validation(client): assert client.post('/v1/documents',json={'title':'','content':''},headers=A).status_code==422
