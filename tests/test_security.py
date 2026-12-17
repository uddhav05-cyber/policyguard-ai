from fastapi.testclient import TestClient
from app.main import app

def test_duplicate_keys_fail_closed(monkeypatch):
    monkeypatch.setenv('DEMO_KEY_ALPHA','same')
    monkeypatch.setenv('DEMO_KEY_BETA','same')
    assert TestClient(app).get('/v1/documents',headers={'X-API-Key':'same'}).status_code == 503

def test_missing_key_fails_closed(monkeypatch):
    monkeypatch.setenv('DEMO_KEY_ALPHA','alpha')
    monkeypatch.delenv('DEMO_KEY_BETA',raising=False)
    assert TestClient(app).get('/v1/documents',headers={'X-API-Key':'alpha'}).status_code == 503
