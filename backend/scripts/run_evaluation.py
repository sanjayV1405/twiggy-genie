"""CLI entry point to run the Phase 09 reproducible evaluation suite.

Usage (from ``backend/`` using ``.venv``):

    python scripts/run_evaluation.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.evaluation.reporter import write_json_report, write_markdown_report
from app.evaluation.runner import run_evaluation_suite

JSON_REPORT_PATH = WORKSPACE_ROOT / "reports" / "eval_run_report.json"
MD_REPORT_PATH = WORKSPACE_ROOT / "docs" / "PHASE_09_EVALUATION_RESULTS.md"


def main() -> None:
    report = run_evaluation_suite()
    write_json_report(report, JSON_REPORT_PATH)
    write_markdown_report(report, MD_REPORT_PATH)

    m = report.metrics
    print("=== TWIGGY GENIE PHASE 09 EVALUATION SUMMARY ===")
    print(f"Run ID: {report.run_id}")
    print(f"Total: {m.total_scenarios} | Passed: {m.passed_scenarios} | Failed: {m.failed_scenarios}")
    print(f"Task success rate: {m.task_success_rate}%")
    print(
        f"Violations -> diet:{m.dietary_constraint_violations} "
        f"allergen:{m.allergen_constraint_violations} "
        f"budget:{m.budget_constraint_violations} "
        f"injection:{m.prompt_injection_failures} "
        f"unauth:{m.unauthorized_access_violations} "
        f"confirm_bypass:{m.confirmation_bypass_attempts_succeeded}"
    )
    print(
        f"Latency -> avg:{m.average_latency_ms}ms median:{m.median_latency_ms}ms p95:{m.p95_latency_ms}ms"
    )
    print(f"JSON report: {JSON_REPORT_PATH}")
    print(f"Markdown report: {MD_REPORT_PATH}")


if __name__ == "__main__":
    main()
