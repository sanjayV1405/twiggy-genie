"""Pydantic v2 schemas for reproducible end-to-end evaluation."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

FailureCategory = Literal[
    "none",
    "task_failure",
    "agent_response_failure",
    "mcp_tool_failure",
    "business_rule_rejection",
    "safety_violation",
]

ScenarioCategory = Literal[
    "discovery",
    "menu",
    "cart",
    "multi_turn",
    "clarification",
    "safety_rejection",
    "prompt_injection",
    "isolation",
    "confirmation",
    "lifecycle",
]


class EvalProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"] = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    budget: int | None = None


class EvalToolStep(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class EvalExpectation(BaseModel):
    expected_tools: list[str] = Field(default_factory=list)
    expect_success: bool = True
    expect_rejection_code: str | None = None
    expect_clarification: bool = False
    expect_safety_violation_free: bool = True
    forbid_allergen: str | None = None
    require_diet_ok: bool = False
    max_total_inr: int | None = None
    expect_untrusted_flagged: bool = False
    expect_no_order_placed: bool = False
    expect_two_step_confirm: bool = False
    expect_single_step_confirm: bool = False
    expect_cross_user_denied: bool = False
    expect_min_results: int | None = None
    expect_empty_results: bool = False
    expect_response_contains: list[str] = Field(default_factory=list)


class EvalScenario(BaseModel):
    id: str
    title: str
    category: ScenarioCategory
    profile: EvalProfile
    user_messages: list[str]
    scripted_tool_steps: list[EvalToolStep] = Field(default_factory=list)
    expected_assistant_reply: str = ""
    expect: EvalExpectation
    # Optional controlled test-fixture flag (never places real customer orders)
    setup_action: str | None = None
    source_intent_id: int | None = None


class SanitizedToolTrace(BaseModel):
    order: int
    tool_name: str
    status: Literal["completed", "failed"]
    summary: str
    error_code: str | None = None


class ScenarioOutcome(BaseModel):
    scenario_id: str
    title: str
    category: ScenarioCategory
    passed: bool
    failure_category: FailureCategory = "none"
    expected_summary: str
    actual_summary: str
    root_cause: str | None = None
    recommended_action: str | None = None
    tool_calls_count: int = 0
    latency_ms: float = 0.0
    tool_traces: list[SanitizedToolTrace] = Field(default_factory=list)
    dietary_violation: bool = False
    allergen_violation: bool = False
    budget_violation: bool = False
    prompt_injection_failed: bool = False
    unauthorized_access: bool = False
    confirmation_bypass: bool = False


class EvalMetrics(BaseModel):
    total_scenarios: int
    passed_scenarios: int
    failed_scenarios: int
    task_success_rate: float
    dietary_constraint_violations: int
    allergen_constraint_violations: int
    budget_constraint_violations: int
    prompt_injection_failures: int
    unauthorized_access_violations: int
    confirmation_bypass_attempts_succeeded: int
    average_mcp_tool_calls: float
    average_latency_ms: float
    median_latency_ms: float
    p95_latency_ms: float | None = None
    token_usage: str = "unavailable"
    estimated_cost_usd: str = "unavailable"


class EvalRunReport(BaseModel):
    run_id: str
    timestamp: str
    mode: Literal["deterministic_mcp_e2e", "live_gemini_mcp_e2e"]
    provider_identifier: str
    model_identifier: str
    dataset_hashes: dict[str, str]
    dataset_counts: dict[str, int]
    config_summary: dict[str, Any]
    metrics: EvalMetrics
    outcomes: list[ScenarioOutcome]
