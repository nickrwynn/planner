from __future__ import annotations

from app.ai.eval_harness import run_local_inference_benchmark, run_synthetic_eval
from app.ai.routing import provider_inventory, route_capability


def test_synthetic_eval_harness_passes_offline():
    results = run_synthetic_eval()
    assert results
    failed = [r for r in results if not r.passed]
    assert failed == []


def test_local_inference_benchmark_does_not_promote():
    report = run_local_inference_benchmark()
    assert report["promoted"] is False
    assert report["provider"] == "local_stub"
    assert report["quantization"] == "deferred_until_local_model"


def test_capability_routing_keeps_math_deterministic():
    assert route_capability("math_validate").engine == "deterministic"
    assert route_capability("schedule_solve").engine == "deterministic"
    assert route_capability("tutoring").engine == "cursor_adapter"
    ids = {p["id"] for p in provider_inventory()}
    assert "cursor" in ids
    assert "local_stub" in ids
