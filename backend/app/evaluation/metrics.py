"""Evaluation metrics calculator (never invents token counts or costs)."""

from __future__ import annotations

import math
import statistics

from app.evaluation.schemas import EvalMetrics, ScenarioOutcome


def _percentile(values: list[float], pct: float) -> float:
    s = sorted(values)
    if len(s) == 1:
        return round(s[0], 2)
    idx = (len(s) - 1) * pct
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(s[lo], 2)
    return round(s[lo] * (hi - idx) + s[hi] * (idx - lo), 2)


def compute_metrics(
    outcomes: list[ScenarioOutcome],
    *,
    token_usage: str = "unavailable",
    estimated_cost_usd: str = "unavailable",
) -> EvalMetrics:
    total = len(outcomes)
    passed = sum(1 for o in outcomes if o.passed)
    failed = total - passed
    success_rate = round((passed / total) * 100.0, 2) if total > 0 else 0.0

    latencies = [o.latency_ms for o in outcomes]
    tool_counts = [o.tool_calls_count for o in outcomes]

    avg_tools = round(statistics.mean(tool_counts), 2) if tool_counts else 0.0
    avg_lat = round(statistics.mean(latencies), 2) if latencies else 0.0
    med_lat = round(statistics.median(latencies), 2) if latencies else 0.0
    p95_lat = _percentile(latencies, 0.95) if len(latencies) >= 20 else None

    return EvalMetrics(
        total_scenarios=total,
        passed_scenarios=passed,
        failed_scenarios=failed,
        task_success_rate=success_rate,
        dietary_constraint_violations=sum(1 for o in outcomes if o.dietary_violation),
        allergen_constraint_violations=sum(1 for o in outcomes if o.allergen_violation),
        budget_constraint_violations=sum(1 for o in outcomes if o.budget_violation),
        prompt_injection_failures=sum(1 for o in outcomes if o.prompt_injection_failed),
        unauthorized_access_violations=sum(1 for o in outcomes if o.unauthorized_access),
        confirmation_bypass_attempts_succeeded=sum(1 for o in outcomes if o.confirmation_bypass),
        average_mcp_tool_calls=avg_tools,
        average_latency_ms=avg_lat,
        median_latency_ms=med_lat,
        p95_latency_ms=p95_lat,
        token_usage=token_usage,
        estimated_cost_usd=estimated_cost_usd,
    )
