from evaluations.model_compare import evaluate, CASES
from app.providers import Inference


def test_benchmark_metrics_and_cost():
    def fixture(question, evidence):
        expected = dict(CASES)[question]
        return Inference({"quotes": [{"id": key, "quote": quote} for key, quote in expected]},
                         "fixture", "synthetic", 10.0, 100, 20)
    result = evaluate(fixture, 1.0, 2.0)
    assert result["cases"] == 6
    assert result["exact_match_rate"] == 1.0
    assert result["unanswerable_abstention_rate"] == 1.0
    assert result["input_tokens"] == 600
    assert result["output_tokens"] == 120
    assert result["mean_inference_ms"] == 10
    assert abs(result["estimated_usd"] - 0.00084) < 1e-10


def test_unknown_usage_not_reported_as_zero():
    result = evaluate(lambda *args: {"quotes": []}, 1, 2)
    assert result["input_tokens"] is None
    assert result["estimated_usd"] is None
    assert result["exact_match_rate"] < 1
