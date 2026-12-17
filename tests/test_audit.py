from app.audit import inspect, verify

def row(i, text):
    return {"id": i, "title": "Policy", "page": 1, "content": text}

def test_different_minimums():
    state = {"evidence": [row(1, "Passwords must contain at least 8 characters."), row(2, "Passwords must contain at least 14 characters.")], "minimum": 12}
    state.update(inspect(state))
    findings = verify(state)["findings"]
    assert {f["kind"] for f in findings} == {"inconsistent_minimums", "below_configured_minimum"}
    assert all(f["review_status"] == "pending" for f in findings)

def test_missing_evidence():
    assert inspect({"evidence": [], "minimum": 12})["findings"][0]["kind"] == "insufficient_evidence"

def test_no_finding():
    assert inspect({"evidence": [row(1, "Passwords must contain 14 characters.")], "minimum": 12})["findings"] == []

def test_forgery():
    state = {"evidence": [row(1, "real")], "findings": [{"evidence": [{"id": 1, "quote": "fake", "page": 1, "title": "Policy"}]}]}
    assert verify(state)["findings"] == []

def test_graph():
    import pytest
    pytest.importorskip("langgraph")
    from app.audit import workflow
    result = workflow().invoke({"evidence": [], "minimum": 12})
    assert result["findings"][0]["review_status"] == "pending"
