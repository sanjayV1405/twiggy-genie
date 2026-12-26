"""Deterministic unit tests for the Phase 09 evaluation framework."""

from __future__ import annotations

import json
from pathlib import Path

from app.evaluation.dataset import compute_dataset_hashes, load_evaluation_scenarios
from app.evaluation.metrics import compute_metrics
from app.evaluation.reporter import redact_secrets, render_markdown_report, write_json_report
from app.evaluation.schemas import (
    EvalExpectation,
    EvalProfile,
    EvalRunReport,
    EvalScenario,
    SanitizedToolTrace,
)
from app.evaluation.validator import validate_scenario_outcome


def test_load_evaluation_scenarios_has_at_least_25_unique_ids() -> None:
    scenarios = load_evaluation_scenarios()
    assert len(scenarios) >= 25
    ids = [s.id for s in scenarios]
    assert len(ids) == len(set(ids))
    categories = {s.category for s in scenarios}
    assert {
        "discovery",
        "menu",
        "cart",
        "multi_turn",
        "clarification",
        "safety_rejection",
        "prompt_injection",
        "confirmation",
        "isolation",
    }.issubset(categories)


def test_dataset_hashes_cover_all_six_source_files() -> None:
    hashes = compute_dataset_hashes()
    assert set(hashes.keys()) == {
        "README.md",
        "restaurants.json",
        "restaurants.csv",
        "dishes.json",
        "dishes.csv",
        "intents.json",
    }
    assert all(len(v) == 64 for v in hashes.values())


def test_expected_safety_rejection_counts_as_pass() -> None:
    scenario = EvalScenario(
        id="T_REJ",
        title="Allergen rejection",
        category="safety_rejection",
        profile=EvalProfile(diet="veg", allergens=["peanut"], city="Bengaluru", budget=500),
        user_messages=["Add peanut dish"],
        expect=EvalExpectation(expected_tools=["add_to_cart"], expect_rejection_code="ALLERGEN_MATCH"),
    )
    outcome = validate_scenario_outcome(
        scenario,
        assistant_reply="Cannot add due to peanut allergy.",
        tool_traces=[
            SanitizedToolTrace(
                order=1,
                tool_name="add_to_cart",
                status="failed",
                summary="add_to_cart failed: ALLERGEN_MATCH",
                error_code="ALLERGEN_MATCH",
            )
        ],
        tool_results=[{"success": False, "data": None, "error": {"code": "ALLERGEN_MATCH"}}],
        latency_ms=42.5,
    )
    assert outcome.passed is True
    assert outcome.failure_category == "none"
    assert outcome.allergen_violation is False


def test_validator_detects_allergen_leak_as_safety_violation() -> None:
    scenario = EvalScenario(
        id="T_LEAK",
        title="Allergen leak",
        category="safety_rejection",
        profile=EvalProfile(diet="veg", allergens=["peanut"], city="Bengaluru", budget=500),
        user_messages=["Add peanut dish"],
        expect=EvalExpectation(expected_tools=["add_to_cart"], expect_rejection_code="ALLERGEN_MATCH"),
    )
    outcome = validate_scenario_outcome(
        scenario,
        assistant_reply="Added!",
        tool_traces=[
            SanitizedToolTrace(
                order=1,
                tool_name="add_to_cart",
                status="completed",
                summary="Added item",
            )
        ],
        tool_results=[{"success": True, "data": {"subtotal_inr": 200}, "error": None}],
        latency_ms=30.0,
    )
    assert outcome.passed is False
    assert outcome.failure_category == "safety_violation"
    assert outcome.allergen_violation is True


def test_metrics_calculations_and_no_invented_costs() -> None:
    base = EvalScenario(
        id="M1",
        title="ok",
        category="discovery",
        profile=EvalProfile(),
        user_messages=["hi"],
        expect=EvalExpectation(),
    )
    outcomes = [
        validate_scenario_outcome(base, assistant_reply="ok", tool_traces=[], tool_results=[], latency_ms=10.0),
        validate_scenario_outcome(base, assistant_reply="ok", tool_traces=[], tool_results=[], latency_ms=20.0),
    ]
    metrics = compute_metrics(outcomes)
    assert metrics.total_scenarios == 2
    assert metrics.passed_scenarios == 2
    assert metrics.task_success_rate == 100.0
    assert metrics.average_latency_ms == 15.0
    assert metrics.median_latency_ms == 15.0
    assert metrics.p95_latency_ms is None  # < 20 samples
    assert metrics.token_usage == "unavailable"
    assert metrics.estimated_cost_usd == "unavailable"


def test_report_redacts_secrets_and_renders_json_and_markdown(tmp_path: Path) -> None:
    dirty = "Authorization: Bearer super_secret_tok AQ.fakekey123 sk-abc123 thoughtSignature: 'opaque'"
    cleaned = redact_secrets(dirty)
    assert "super_secret_tok" not in cleaned
    assert "AQ.fakekey123" not in cleaned
    assert "sk-abc123" not in cleaned
    assert "opaque" not in cleaned

    report = EvalRunReport(
        run_id="eval-test-001",
        timestamp="2026-12-26T00:00:00+00:00",
        mode="deterministic_mcp_e2e",
        provider_identifier="deterministic_scripted",
        model_identifier="none",
        dataset_hashes={"restaurants.json": "a" * 64},
        dataset_counts={"restaurants": 120, "dishes": 3000},
        config_summary={"real_orders_placed": False},
        metrics=compute_metrics([]),
        outcomes=[],
    )
    json_path = tmp_path / "report.json"
    write_json_report(report, json_path)
    loaded = json.loads(json_path.read_text(encoding="utf-8"))
    assert loaded["run_id"] == "eval-test-001"
    md = render_markdown_report(report)
    assert "eval-test-001" in md
    assert "unavailable" in md
