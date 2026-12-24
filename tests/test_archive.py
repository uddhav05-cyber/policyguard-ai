import base64
from hashlib import sha256
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import rag_api
from app.archive import ArchiveUnavailable, DisabledArchive, S3Archive, configured_archive, object_key


def test_off_default_and_invalid_configuration(monkeypatch):
    monkeypatch.delenv("POLICYGUARD_ARCHIVE_MODE", raising=False)
    assert isinstance(configured_archive(), DisabledArchive)
    monkeypatch.setenv("POLICYGUARD_ARCHIVE_MODE", "bad")
    with pytest.raises(ArchiveUnavailable):
        configured_archive()
    monkeypatch.setenv("POLICYGUARD_ARCHIVE_MODE", "s3")
    monkeypatch.delenv("POLICYGUARD_S3_BUCKET", raising=False)
    with pytest.raises(ArchiveUnavailable):
        configured_archive()


def test_content_addressed_keys():
    raw = b"Fictional source"
    key, digest = object_key("alpha", raw, "text/plain")
    assert digest == sha256(raw).hexdigest()
    assert key == f"policyguard/alpha/{digest}.txt"
    assert object_key("beta", raw, "text/plain")[0] != key
    assert object_key("alpha", raw, "application/pdf")[0] != key
    for invalid in ("../beta", "alpha/beta", "", "A"):
        with pytest.raises(ValueError):
            object_key(invalid, raw, "text/plain")
    for data, kind in ((b"", "text/plain"), (b"x", "image/png"), (b"x"*10_000_001, "application/pdf")):
        with pytest.raises(ValueError):
            object_key("alpha", data, kind)


@pytest.fixture
def s3():
    import boto3
    from botocore.stub import Stubber
    # Explicit fictional credentials: never resolve real credentials or reach AWS.
    client = boto3.client("s3", region_name="ap-south-1", aws_access_key_id="test", aws_secret_access_key="test")
    with Stubber(client) as stub:
        yield S3Archive(client, "fictional-test-bucket", "123456789012"), stub
        stub.assert_no_pending_responses()


def put_parameters(raw, media_type="text/plain"):
    key, digest = object_key("alpha", raw, media_type)
    return dict(Bucket="fictional-test-bucket", Key=key, Body=raw, ContentType=media_type,
                ServerSideEncryption="AES256", ChecksumSHA256=base64.b64encode(bytes.fromhex(digest)).decode(),
                ExpectedBucketOwner="123456789012", IfNoneMatch="*")


def test_s3_conditional_write_and_duplicate(s3):
    archive, stub = s3
    raw = b"example"
    params = put_parameters(raw)
    stub.add_response("put_object", {}, params)
    assert archive.put("alpha", raw, "text/plain") == {"key":params["Key"], "sha256":sha256(raw).hexdigest(), "created":True}
    stub.add_client_error("put_object", service_error_code="PreconditionFailed", http_status_code=412, expected_params=params)
    assert archive.put("alpha", raw, "text/plain")["created"] is False


@pytest.mark.parametrize("code,status", [("AccessDenied",403),("ConditionalRequestConflict",409),("InternalError",500)])
def test_s3_failure_not_treated_as_duplicate(s3, code, status):
    archive, stub = s3
    raw = b"%PDF"
    stub.add_client_error("put_object", service_error_code=code, http_status_code=status, expected_params=put_parameters(raw,"application/pdf"))
    with pytest.raises(ArchiveUnavailable, match="Source archive unavailable"):
        archive.put("alpha", raw, "application/pdf")


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("DEMO_KEY_ALPHA", "fixture-alpha")
    monkeypatch.setenv("DEMO_KEY_BETA", "fixture-beta")
    monkeypatch.setenv("POLICYGUARD_ARCHIVE_MODE", "off")
    calls = []
    store = SimpleNamespace(ingest=lambda *args: calls.append(("index",*args)) or {"digest":"index-digest","chunks":1})
    app = FastAPI()
    app.include_router(rag_api.router)
    app.dependency_overrides[rag_api.index] = lambda: store
    return TestClient(app), calls


def test_default_ingest_contract(api):
    client, calls = api
    res = client.post("/v2/documents",headers={"X-API-Key":"fixture-alpha"},json={"title":"Policy","content":"fictional"})
    assert res.status_code == 200
    assert res.json() == {"digest":"index-digest","chunks":1}
    assert calls == [("index","alpha","Policy",["fictional"])]


def test_archive_order_tenant_and_pdf(api, monkeypatch):
    client, calls = api
    archive = SimpleNamespace(put=lambda *args: calls.append(("archive",*args)) or {"key":"fake","sha256":"hash","created":True})
    monkeypatch.setattr(rag_api, "configured_archive", lambda: archive)
    monkeypatch.setattr(rag_api, "pdf_pages", lambda data: ["parsed fictional text"])
    headers = {"X-API-Key":"fixture-beta"}
    res = client.post("/v2/pdf?title=Policy", headers=headers, content=b"%PDF-1.4 fixture")
    assert res.status_code == 200 and res.json()["archive"]["key"] == "fake"
    assert calls == [("archive","beta",b"%PDF-1.4 fixture","application/pdf"),("index","beta","Policy",["parsed fictional text"])]


def test_archive_failure_and_invalid_requests_do_not_index(api, monkeypatch):
    client, calls = api

    class Failure:
        def put(self, *args):
            calls.append(("archive",*args))
            raise ArchiveUnavailable("private diagnostic")

    monkeypatch.setattr(rag_api, "configured_archive", lambda: Failure())
    payload = {"title":"Policy","content":"fictional"}
    assert client.post("/v2/documents",json=payload).status_code == 401
    headers = {"X-API-Key":"fixture-alpha"}
    assert client.post("/v2/documents",headers=headers,json={"title":"Policy","content":" "}).status_code == 422
    assert calls == []
    res = client.post("/v2/documents",headers=headers,json=payload)
    assert res.status_code == 503 and res.json()["detail"] == "Source archive unavailable"
    assert calls == [("archive","alpha",b"fictional","text/plain")]
