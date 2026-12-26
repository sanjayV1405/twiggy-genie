"""Authentication, profile management, user isolation, and eval token tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.api.dependencies import get_db
from app.core.config import Settings
from app.core.security import hash_access_token
from app.main import create_app
from app.models.auth import AccessToken
from app.models.user import User, UserProfile


@pytest.fixture
def auth_client(test_settings: Settings, sqlite_engine):
    """Isolated TestClient wired to an in-memory SQLite session."""
    session_factory = sessionmaker(
        bind=sqlite_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )

    def _override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app = create_app(settings=test_settings)
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client, session_factory


def test_register_login_and_hash_storage(auth_client) -> None:
    client, session_factory = auth_client
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "display_name": "Alice",
            "password": "StrongPassword!123",
            "diet": "veg",
            "allergens": ["Peanut"],
            "city": "Bengaluru",
            "default_address": "Indiranagar",
            "budget_inr": 450,
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["token_type"] == "bearer"

    # Password and token must NEVER be stored in plaintext
    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == "alice@example.com"))
        assert user is not None
        assert user.password_hash is not None
        assert user.password_hash != "StrongPassword!123"
        assert user.password_hash.startswith("scrypt$")

        tok_row = db.scalar(select(AccessToken).where(AccessToken.user_id == user.id))
        assert tok_row is not None
        assert tok_row.token_hash == hash_access_token(token)
        assert tok_row.token_hash != token

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "display_name": "Alice 2",
            "password": "AnotherPassword!123",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login_ok = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword!123"},
    )
    assert login_ok.status_code == 200
    assert login_ok.json()["access_token"]

    # Wrong password rejected
    login_bad = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword"},
    )
    assert login_bad.status_code == 401


def test_bearer_token_validation_and_expiry(auth_client) -> None:
    client, session_factory = auth_client
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "bob@example.com",
            "display_name": "Bob",
            "password": "StrongPassword!123",
        },
    )
    token = reg.json()["access_token"]

    # Missing header -> 401
    assert client.get("/api/v1/profile").status_code == 401
    # Invalid scheme -> 401
    assert (
        client.get("/api/v1/profile", headers={"Authorization": f"Basic {token}"}).status_code
        == 401
    )
    # Invalid token -> 401
    assert (
        client.get(
            "/api/v1/profile", headers={"Authorization": "Bearer totally-invalid-token-1234"}
        ).status_code
        == 401
    )

    # Valid token -> 200
    ok = client.get("/api/v1/profile", headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200
    assert ok.json()["email"] == "bob@example.com"

    # Expire the token directly in isolated test DB -> 401
    with session_factory() as db:
        tok_row = db.scalar(
            select(AccessToken).where(
                AccessToken.token_hash == hash_access_token(token)
            )
        )
        assert tok_row is not None
        tok_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    expired = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {token}"}
    )
    assert expired.status_code == 401


def test_profile_update_and_user_isolation(auth_client) -> None:
    client, _ = auth_client
    tok_a = client.post(
        "/api/v1/auth/register",
        json={
            "email": "usera@example.com",
            "display_name": "User A",
            "password": "PasswordA!123",
            "diet": "veg",
            "city": "Pune",
        },
    ).json()["access_token"]
    tok_b = client.post(
        "/api/v1/auth/register",
        json={
            "email": "userb@example.com",
            "display_name": "User B",
            "password": "PasswordB!123",
            "diet": "nonveg",
            "city": "Mumbai",
        },
    ).json()["access_token"]

    prof_a = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {tok_a}"}
    ).json()
    prof_b = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {tok_b}"}
    ).json()
    assert prof_a["user_id"] != prof_b["user_id"]

    # Client cannot supply user_id to hijack another user's profile
    spoof = client.patch(
        "/api/v1/profile",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"user_id": prof_b["user_id"], "city": "Delhi"},
    )
    assert spoof.status_code == 422

    # User A updates own profile -> User B remains untouched
    upd = client.patch(
        "/api/v1/profile",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={
            "diet": "jain",
            "allergens": ["gluten", "soy"],
            "city": "Delhi",
            "budget_inr": 600,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["diet"] == "jain"
    assert upd.json()["allergens"] == ["gluten", "soy"]
    assert upd.json()["budget_inr"] == 600

    prof_b_after = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {tok_b}"}
    ).json()
    assert prof_b_after["diet"] == "nonveg"
    assert prof_b_after["city"] == "Mumbai"


@pytest.mark.parametrize("diet", ["veg", "jain", "eggetarian", "nonveg"])
def test_eval_token_exact_contract_and_all_diets(auth_client, diet: str) -> None:
    client, _ = auth_client
    resp = client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "allergens": ["peanuts"],
            "city": "Chennai",
            "budget": 500,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    # Exact response contract: ONLY {"token": "..."}
    assert set(body.keys()) == {"token"}
    assert isinstance(body["token"], str) and len(body["token"]) >= 16

    prof = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {body['token']}"}
    ).json()
    assert prof["role"] == "eval"
    assert prof["diet"] == diet
    assert prof["allergens"] == ["peanuts"]
    assert prof["city"] == "Chennai"
    assert prof["budget_inr"] == 500


def test_eval_token_creates_fresh_isolated_user_each_time(auth_client) -> None:
    client, _ = auth_client
    payload = {
        "diet": "veg",
        "allergens": ["peanuts"],
        "city": "Chennai",
        "budget": 500,
    }
    tok1 = client.post("/api/eval/token", json=payload).json()["token"]
    tok2 = client.post("/api/eval/token", json=payload).json()["token"]
    assert tok1 != tok2

    p1 = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {tok1}"}
    ).json()
    p2 = client.get(
        "/api/v1/profile", headers={"Authorization": f"Bearer {tok2}"}
    ).json()
    assert p1["user_id"] != p2["user_id"]
    assert p1["email"] != p2["email"]


def test_eval_token_rejects_invalid_diet_and_budget(auth_client) -> None:
    client, _ = auth_client
    bad_diet = client.post(
        "/api/eval/token",
        json={"diet": "keto", "allergens": [], "city": "Delhi", "budget": 400},
    )
    assert bad_diet.status_code == 422

    bad_budget_zero = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Delhi", "budget": 0},
    )
    assert bad_budget_zero.status_code == 422

    bad_budget_neg = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Delhi", "budget": -250},
    )
    assert bad_budget_neg.status_code == 422
