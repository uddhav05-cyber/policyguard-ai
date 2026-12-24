import json
import pytest
from app import providers
from app.grounded import answer

E = [{"id": 1, "title": "Policy", "page": 1, "content": "Passwords require 14 characters."}]
MODEL = "amazon.nova-micro-v1:0"


def test_default_and_cloud_gate(monkeypatch):
    monkeypatch.delenv("POLICYGUARD_LLM_PROVIDER", raising=False)
    assert providers.configured_provider() is providers.ollama
    monkeypatch.setenv("POLICYGUARD_LLM_PROVIDER", "bedrock")
    monkeypatch.delenv("POLICYGUARD_BEDROCK_ENABLED", raising=False)
    with pytest.raises(providers.ProviderUnavailable):
        providers.configured_provider()
    monkeypatch.setenv("POLICYGUARD_BEDROCK_ENABLED", "yes")
    monkeypatch.delenv("POLICYGUARD_BEDROCK_MODEL", raising=False)
    with pytest.raises(providers.ProviderUnavailable):
        providers.configured_provider()


def test_prompt_size():
    with pytest.raises(providers.ProviderUnavailable):
        providers.prompt_for("x" * 33_000, [])


@pytest.fixture
def bedrock():
    import boto3
    from botocore.stub import Stubber
    client = boto3.client("bedrock-runtime", region_name="us-east-1",
                          aws_access_key_id="test", aws_secret_access_key="test")
    with Stubber(client) as stub:
        yield providers.Bedrock(client, MODEL), stub
        stub.assert_no_pending_responses()


def params():
    return {"modelId": MODEL, "system": [{"text": providers.SYSTEM}],
            "messages": [{"role": "user", "content": [{"text": providers.prompt_for("passwords", [{"id": 1, "title": E[0]["title"], "content": E[0]["content"]}])}]}],
            "inferenceConfig": {"maxTokens": 500, "temperature": 0.0}}


def response(output, stop="end_turn"):
    return {"output": {"message": {"role": "assistant", "content": [{"text": output}]}},
            "stopReason": stop, "usage": {"inputTokens": 100, "outputTokens": 20, "totalTokens": 120},
            "metrics": {"latencyMs": 12}}


@pytest.mark.parametrize("text,stop,expected", [
    ('{"quotes":[{"id":1,"quote":"Passwords require 14 characters."}]}', "end_turn", "evidence_found"),
    ('{"quotes":[{"id":1,"quote":"Passwords require 8 characters."}]}', "end_turn", "insufficient_evidence"),
    ('{"quotes":[{"id":1,"quote":"Passwords require 14 characters."}]}', "max_tokens", "insufficient_evidence"),
    ("not JSON", "end_turn", "insufficient_evidence"),
])
def test_bedrock_quote_verification(bedrock, text, stop, expected):
    provider, stub = bedrock
    stub.add_response("converse", response(text, stop), params())
    result = answer("passwords", E, provider, lambda pairs: [1])
    assert result["status"] == expected
    assert result["inference"]["provider"] == "bedrock"
    assert result["inference"]["input_tokens"] == 100
    assert result["inference"]["output_tokens"] == 20
    assert result["inference"]["latency_ms"] >= 0


def test_bedrock_error_no_fallback(bedrock):
    provider, stub = bedrock
    stub.add_client_error("converse", service_error_code="ThrottlingException", http_status_code=429,
                          expected_params=params())
    with pytest.raises(providers.ProviderUnavailable, match="Bedrock inference unavailable"):
        answer("passwords", E, provider, lambda pairs: [1])


def test_ollama_wire_and_metrics(monkeypatch):
    from unittest.mock import MagicMock
    conn = MagicMock()
    response = conn.getresponse.return_value.__enter__.return_value
    response.status = 200
    response.read.return_value = json.dumps({"message": {"content": '{"quotes":[{"id":1,"quote":"Passwords require 14 characters."}]}'},
                                            "prompt_eval_count": 54, "eval_count": 12, "done_reason": "stop"}).encode()
    constructor = MagicMock(return_value=conn)
    monkeypatch.setattr(providers, "HTTPConnection", constructor)
    result = answer("passwords", E, providers.ollama, lambda pairs: [1])
    assert result["status"] == "evidence_found"
    assert result["inference"]["input_tokens"] == 54
    constructor.assert_called_once_with("127.0.0.1", 11434, timeout=60)
    args, kwargs = conn.request.call_args
    assert args == ("POST", "/api/chat")
    assert json.loads(kwargs["body"])["options"]["num_predict"] == 500
    conn.close.assert_called_once()


def test_no_provider_call_with_no_evidence(monkeypatch):
    monkeypatch.setattr("app.grounded.configured_provider", lambda: pytest.fail("unexpected call"))
    assert answer("x", [])["answer"] is None
