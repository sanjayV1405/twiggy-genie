# Phase 09 Evaluation Architecture — Twiggy Genie (M7)

**Date:** 2026-12-26  
**Package:** `backend/app/evaluation/` (strictly separate from production business logic)  
**Runner:** [`backend/scripts/run_evaluation.py`](../backend/scripts/run_evaluation.py)

---

## 1. Architecture Components

| Module | Responsibility |
| --- | --- |
| `schemas.py` | Typed Pydantic v2 models (`EvalScenario`, `EvalExpectation`, `ScenarioOutcome`, `EvalMetrics`, `EvalRunReport`) |
| `dataset.py` | 28 verified real-dataset scenarios (`E01`–`E28`) + SHA-256 source file integrity hashes |
| `runner.py` | Spins up ephemeral isolated SQLite DB seeded with all 120 restaurants & 3,000 dishes, runs real FastAPI + Streamable HTTP `/mcp` + official `MCPToolRouter`, creates isolated eval users per scenario, places **zero** real customer orders |
| `validator.py` | Deterministic outcome & safety validator distinguishing `pass` (incl. expected safety rejections), `task_failure`, `agent_response_failure`, `mcp_tool_failure`, `business_rule_rejection`, and `safety_violation` |
| `metrics.py` | Computes exact success rate, 6 violation counters, avg MCP tool calls, avg/median/P95 latency; reports token usage & cost as `unavailable` when provider metadata is absent |
| `reporter.py` | Secret-redacting JSON (`reports/eval_run_report.json`) & Markdown (`docs/PHASE_09_EVALUATION_RESULTS.md`) generators |

## 2. How to Reproduce Locally

```powershell
cd backend
.\.venv\Scripts\python.exe scripts/run_evaluation.py
```

Outputs:
- Machine-readable JSON: `reports/eval_run_report.json`
- Human-readable Markdown: `docs/PHASE_09_EVALUATION_RESULTS.md`

## 3. Reproducibility & Secret Hygiene

- Every run gets a unique `run_id` (`eval-<UTC_TIMESTAMP>-<8hex>`).
- Original dataset SHA-256 hashes are recorded on every run.
- Secret redactor scrubs `Bearer`, `x-goog-api-key`, `AQ.`, `sk-`, `sb_secret_`, `sb_publishable_`, and `thoughtSignature` patterns before writing any report.
