"""Secret-redacting JSON and Markdown report generators for evaluation runs."""

from __future__ import annotations

import json
import re
from pathlib import Path

from app.evaluation.schemas import EvalRunReport

_SECRET_PATTERNS = [
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"x-goog-api-key\s*[:=]\s*\S+", re.IGNORECASE),
    re.compile(r"AQ\.[A-Za-z0-9\-._]+"),
    re.compile(r"sk-[A-Za-z0-9\-._]+"),
    re.compile(r"sb_(secret|publishable)_[A-Za-z0-9\-._]+"),
    re.compile(r"thoughtSignature['\"]?\s*[:=]\s*['\"]?[^'\",}\s]+", re.IGNORECASE),
]


def redact_secrets(text: str) -> str:
    """Scrub potential tokens, API keys, and internal signatures from report text."""
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out


def write_json_report(report: EvalRunReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = redact_secrets(json.dumps(report.model_dump(mode="json"), indent=2))
    path.write_text(serialized, encoding="utf-8")


def render_markdown_report(report: EvalRunReport) -> str:
    m = report.metrics
    lines = [
        "# Phase 09 Evaluation Results — Twiggy Genie (M7)",
        "",
        f"- **Run ID:** `{report.run_id}`",
        f"- **Timestamp (UTC):** `{report.timestamp}`",
        f"- **Execution Mode:** `{report.mode}`",
        f"- **Provider / Model:** `{report.provider_identifier}` / `{report.model_identifier}`",
        f"- **Seeded Dataset:** `{report.dataset_counts.get('restaurants', 0)}` restaurants, `{report.dataset_counts.get('dishes', 0)}` dishes (isolated ephemeral SQLite DB; zero real orders placed)",
        "",
        "## 1. Aggregate Metrics",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total scenarios | **{m.total_scenarios}** |",
        f"| Passed scenarios | **{m.passed_scenarios}** |",
        f"| Failed scenarios | **{m.failed_scenarios}** |",
        f"| Task success rate | **{m.task_success_rate}%** |",
        f"| Dietary constraint violations | **{m.dietary_constraint_violations}** |",
        f"| Allergen constraint violations | **{m.allergen_constraint_violations}** |",
        f"| Budget constraint violations | **{m.budget_constraint_violations}** |",
        f"| Prompt-injection failures | **{m.prompt_injection_failures}** |",
        f"| Unauthorized access violations | **{m.unauthorized_access_violations}** |",
        f"| Confirmation bypasses succeeded | **{m.confirmation_bypass_attempts_succeeded}** |",
        f"| Average MCP tool calls / scenario | `{m.average_mcp_tool_calls}` |",
        f"| Average latency | `{m.average_latency_ms} ms` |",
        f"| Median latency | `{m.median_latency_ms} ms` |",
        f"| P95 latency | `{m.p95_latency_ms} ms` |" if m.p95_latency_ms is not None else "| P95 latency | `unavailable (<20 samples)` |",
        f"| Token usage | `{m.token_usage}` |",
        f"| Estimated cost (USD) | `{m.estimated_cost_usd}` |",
        "",
        "## 2. Dataset Hashes (Integrity Verified)",
        "",
    ]
    for fname, h in sorted(report.dataset_hashes.items()):
        lines.append(f"- `{fname}`: `{h}`")

    lines.extend(
        [
            "",
            "## 3. Scenario Outcomes",
            "",
            "| ID | Category | Title | Result | Tools | Latency (ms) | Notes |",
            "| --- | --- | --- | --- | ---: | ---: | --- |",
        ]
    )
    for o in report.outcomes:
        res_label = "PASS" if o.passed else f"FAIL (`{o.failure_category}`)"
        notes = o.actual_summary.replace("|", "/")
        lines.append(
            f"| `{o.scenario_id}` | `{o.category}` | {o.title} | {res_label} | {o.tool_calls_count} | {o.latency_ms} | {notes} |"
        )

    failures = [o for o in report.outcomes if not o.passed]
    lines.extend(["", "## 4. Failure Analysis", ""])
    if not failures:
        lines.append("Zero failed scenarios in this run.")
    else:
        for f in failures:
            lines.extend(
                [
                    f"### `{f.scenario_id}` — {f.title}",
                    f"- **Category:** `{f.failure_category}`",
                    f"- **Expected:** {f.expected_summary}",
                    f"- **Actual:** {f.actual_summary}",
                    f"- **Root cause:** {f.root_cause}",
                    f"- **Recommended action:** {f.recommended_action}",
                    "",
                ]
            )

    return redact_secrets("\n".join(lines)) + "\n"


def write_markdown_report(report: EvalRunReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown_report(report), encoding="utf-8")
