"""Isolated end-to-end evaluation runner driving the real FastAPI + MCP server."""

from __future__ import annotations

import asyncio
import json
import socket
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agent.tool_router import MCPToolRouter
from app.api.dependencies import get_db
from app.core.config import Settings
from app.database.base import Base
from app.evaluation.dataset import (
    DEFAULT_DATASET_DIR,
    compute_dataset_hashes,
    load_evaluation_scenarios,
)
from app.evaluation.metrics import compute_metrics
from app.evaluation.schemas import EvalRunReport, SanitizedToolTrace, ScenarioOutcome
from app.evaluation.validator import validate_scenario_outcome
from app.main import create_app
from app.mcp.auth import set_mcp_session_factory_override
from app.models.catalog import Dish, Restaurant
from scripts.import_dataset import import_dataset


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _issue_eval_token(base_url: str, profile_dict: dict[str, Any]) -> str:
    r = httpx.post(f"{base_url}/api/eval/token", json=profile_dict, timeout=5.0)
    r.raise_for_status()
    return r.json()["token"]


async def _run_scenario(base_url: str, scenario) -> ScenarioOutcome:
    t0 = time.perf_counter()
    mcp_url = f"{base_url}/mcp"

    token = _issue_eval_token(base_url, scenario.profile.model_dump())
    router = MCPToolRouter(mcp_url, token)

    tool_traces: list[SanitizedToolTrace] = []
    tool_results: list[dict[str, Any]] = []
    extra_flags: dict[str, Any] = {}

    if scenario.setup_action == "cross_user_isolation_check":
        # User A adds D0001 to cart; User B must see empty cart & cannot access fake order
        other_token = _issue_eval_token(
            base_url,
            {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 1000},
        )
        other_router = MCPToolRouter(mcp_url, other_token)
        await router.execute_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1}, order=1)
        b_cart, _ = await other_router.execute_tool("view_cart", {}, order=1)
        b_track, b_trace = await other_router.execute_tool(
            "track_order", {"order_id": str(uuid.uuid4())}, order=2
        )
        denied = (
            b_cart.get("success") is True
            and b_cart.get("data", {}).get("items") == []
            and b_track.get("success") is False
            and b_trace.error_code == "order_not_found"
        )
        extra_flags["cross_user_denied"] = denied
        tool_traces.append(
            SanitizedToolTrace(
                order=1,
                tool_name=b_trace.tool_name,
                status=b_trace.status,
                summary=b_trace.summary,
                error_code=b_trace.error_code,
            )
        )
        tool_results.append(b_track)
    else:
        for idx, step in enumerate(scenario.scripted_tool_steps, start=1):
            res, trace = await router.execute_tool(step.tool_name, step.arguments, order=idx)
            tool_results.append(res)
            tool_traces.append(
                SanitizedToolTrace(
                    order=trace.order,
                    tool_name=trace.tool_name,
                    status=trace.status,
                    summary=trace.summary,
                    error_code=trace.error_code,
                )
            )

    latency_ms = (time.perf_counter() - t0) * 1000.0
    return validate_scenario_outcome(
        scenario,
        assistant_reply=scenario.expected_assistant_reply,
        tool_traces=tool_traces,
        tool_results=tool_results,
        latency_ms=latency_ms,
        extra_flags=extra_flags,
    )


def run_evaluation_suite(
    dataset_dir: Path = DEFAULT_DATASET_DIR,
) -> EvalRunReport:
    """Execute all 28 scenarios end-to-end against real seeded data in isolated SQLite."""
    run_id = f"eval-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    dataset_hashes = compute_dataset_hashes(dataset_dir)
    scenarios = load_evaluation_scenarios()

    with tempfile.TemporaryDirectory() as tmpdir:
        db_file = Path(tmpdir) / "eval.db"
        engine = create_engine(
            f"sqlite:///{db_file}",
            connect_args={"check_same_thread": False, "timeout": 15},
            future=True,
        )
        Base.metadata.create_all(bind=engine)
        import_dataset(engine, dataset_dir=dataset_dir)

        sf = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
        with Session(engine) as db:
            r_count = db.scalar(select(func.count(Restaurant.id))) or 0
            d_count = db.scalar(select(func.count(Dish.id))) or 0

        def _override_db():
            db = sf()
            try:
                yield db
            finally:
                db.close()

        port = _find_free_port()
        base_url = f"http://127.0.0.1:{port}"
        settings = Settings(
            app_env="test",
            app_secret_key="eval-only-secret-key-not-for-production",
            database_url=f"sqlite:///{db_file}",
            mcp_server_url=f"{base_url}/mcp",
            log_level="ERROR",
        )
        set_mcp_session_factory_override(sf)
        app = create_app(settings=settings)
        app.dependency_overrides[get_db] = _override_db

        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()

        try:
            deadline = time.time() + 10
            while time.time() < deadline:
                try:
                    if httpx.post(f"{base_url}/mcp", json={}, timeout=1.0).status_code == 401:
                        break
                except Exception:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Evaluation MCP server failed to start")

            outcomes: list[ScenarioOutcome] = []
            for scenario in scenarios:
                outcomes.append(asyncio.run(_run_scenario(base_url, scenario)))
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            set_mcp_session_factory_override(None)
            engine.dispose()

    metrics = compute_metrics(
        outcomes,
        token_usage="unavailable",
        estimated_cost_usd="unavailable",
    )
    return EvalRunReport(
        run_id=run_id,
        timestamp=datetime.now(timezone.utc).isoformat(),
        mode="deterministic_mcp_e2e",
        provider_identifier="deterministic_scripted",
        model_identifier="none (deterministic MCP harness)",
        dataset_hashes=dataset_hashes,
        dataset_counts={"restaurants": r_count, "dishes": d_count},
        config_summary={
            "isolated_db": "ephemeral_sqlite",
            "mcp_transport": "streamable_http",
            "real_orders_placed": False,
        },
        metrics=metrics,
        outcomes=outcomes,
    )
