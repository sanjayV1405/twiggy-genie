"""Phase 06 Secure Order Confirmation lifecycle, replay, concurrency & snapshot tests."""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_db
from app.core.config import Settings
from app.core.security import hash_access_token
from app.main import create_app
from app.models.catalog import Dish, Restaurant
from app.models.order import Confirmation, Order
from app.models.user import User


@pytest.fixture
def conf_env(test_settings: Settings, sqlite_engine):
    session_factory = sessionmaker(
        bind=sqlite_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    with session_factory() as db:
        db.add(
            Restaurant(
                id="R001",
                name="Chaat Hub 1",
                city="Bengaluru",
                cuisine="South Indian",
                description="Clean restaurant.",
                lat=13.04,
                lng=77.61,
                rating=Decimal("4.7"),
                open_hours="10:00-23:00",
                is_open=True,
                price_band=2,
            )
        )
        db.add_all(
            [
                Dish(
                    id="D0001",
                    restaurant_id="R001",
                    name="Standard Meal",
                    veg_type="veg",
                    jain_friendly=True,
                    spice_level=2,
                    allergens=[],
                    price=500,
                    prep_minutes=15,
                    rating=Decimal("4.5"),
                ),
                Dish(
                    id="D0002",
                    restaurant_id="R001",
                    name="Boundary Single Rupee",
                    veg_type="veg",
                    jain_friendly=True,
                    spice_level=1,
                    allergens=[],
                    price=1,
                    prep_minutes=5,
                    rating=Decimal("4.0"),
                ),
                Dish(
                    id="D0003",
                    restaurant_id="R001",
                    name="Peanut Snack",
                    veg_type="veg",
                    jain_friendly=False,
                    spice_level=2,
                    allergens=["peanut"],
                    price=200,
                    prep_minutes=10,
                    rating=Decimal("4.1"),
                ),
            ]
        )
        db.commit()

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


def _new_user_headers(
    client: TestClient, *, diet: str = "veg", allergens=None, budget: int = 5000
) -> dict[str, str]:
    tok = client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "allergens": allergens or [],
            "city": "Bengaluru",
            "budget": budget,
        },
    ).json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def test_normal_confirmation_and_exact_2000_boundary(conf_env) -> None:
    client, session_factory = conf_env
    h = _new_user_headers(client, budget=3000)

    # 4 * 500 = EXACTLY INR 2,000 -> requires ONLY ONE confirmation
    client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 4})
    issued = client.post(
        "/api/v1/confirmations",
        headers=h,
        json={"delivery_address": "123 MG Road, Bengaluru"},
    )
    assert issued.status_code == 201
    body = issued.json()
    assert body["total_inr"] == 2000
    assert body["requires_double_confirm"] is False
    assert body["required_confirmations"] == 1
    cid = body["confirmation_id"]
    secret = body["confirmation_secret"]

    # Stored secret must be hashed, never plaintext
    with session_factory() as db:
        row = db.get(Confirmation, uuid.UUID(cid))
        assert row is not None
        assert row.secret_hash == hash_access_token(secret)
        assert row.secret_hash != secret

    # GET status never exposes secret or secret_hash
    st = client.get(f"/api/v1/confirmations/{cid}", headers=h).json()
    assert "confirmation_secret" not in st
    assert "secret_hash" not in st

    # Cannot place order before confirming
    assert (
        client.post(
            "/api/v1/orders",
            headers=h,
            json={"confirmation_id": cid, "confirmation_secret": secret},
        ).status_code
        == 409
    )

    # One explicit confirmation -> ready_to_place
    c1 = client.post(
        f"/api/v1/confirmations/{cid}/confirm",
        headers=h,
        json={"confirmation_secret": secret},
    )
    assert c1.status_code == 200
    assert c1.json()["status"] == "ready_to_place"
    assert c1.json()["confirmation_count"] == 1

    # Place order succeeds
    order_resp = client.post(
        "/api/v1/orders",
        headers=h,
        json={"confirmation_id": cid, "confirmation_secret": secret},
    )
    assert order_resp.status_code == 201
    order = order_resp.json()
    assert order["status"] == "placed"
    assert order["total_inr"] == 2000
    assert order["items"][0]["dish_name_snapshot"] == "Standard Meal"

    # Reusing consumed confirmation fails (replay protection)
    replay = client.post(
        "/api/v1/orders",
        headers=h,
        json={"confirmation_id": cid, "confirmation_secret": secret},
    )
    assert replay.status_code == 409

    # Confirming GET status shows consumed + linked order_id
    st_after = client.get(f"/api/v1/confirmations/{cid}", headers=h).json()
    assert st_after["status"] == "consumed"
    assert st_after["order_id"] == order["id"]


def test_high_value_2001_requires_two_distinct_confirmations(conf_env) -> None:
    client, _ = conf_env
    h = _new_user_headers(client, budget=5000)

    # 4 * 500 + 1 * 1 = INR 2,001 -> requires TWO confirmations
    client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 4})
    client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0002", "quantity": 1})

    issued = client.post(
        "/api/v1/confirmations",
        headers=h,
        json={"delivery_address": "Indiranagar, Bengaluru"},
    ).json()
    assert issued["total_inr"] == 2001
    assert issued["requires_double_confirm"] is True
    assert issued["required_confirmations"] == 2
    cid = issued["confirmation_id"]
    secret = issued["confirmation_secret"]

    # First confirmation moves to first_confirmed (NOT ready_to_place)
    c1 = client.post(
        f"/api/v1/confirmations/{cid}/confirm",
        headers=h,
        json={"confirmation_secret": secret},
    )
    assert c1.status_code == 200
    assert c1.json()["status"] == "first_confirmed"

    # Repeating first confirmation cannot count as second
    c1_dup = client.post(
        f"/api/v1/confirmations/{cid}/confirm",
        headers=h,
        json={"confirmation_secret": secret},
    )
    assert c1_dup.status_code == 409

    # First step alone cannot place order
    assert (
        client.post(
            "/api/v1/orders",
            headers=h,
            json={"confirmation_id": cid, "confirmation_secret": secret},
        ).status_code
        == 409
    )

    # Second explicit confirmation unlocks placement
    c2 = client.post(
        f"/api/v1/confirmations/{cid}/confirm-second",
        headers=h,
        json={"confirmation_secret": secret},
    )
    assert c2.status_code == 200
    assert c2.json()["status"] == "ready_to_place"
    assert c2.json()["confirmation_count"] == 2

    placed = client.post(
        "/api/v1/orders",
        headers=h,
        json={"confirmation_id": cid, "confirmation_secret": secret},
    )
    assert placed.status_code == 201
    assert placed.json()["total_inr"] == 2001


def test_expiry_unknown_ownership_and_client_shortcuts_rejected(conf_env) -> None:
    client, session_factory = conf_env
    ha = _new_user_headers(client)
    hb = _new_user_headers(client)

    client.post("/api/v1/cart/items", headers=ha, json={"dish_id": "D0001", "quantity": 1})
    issued = client.post(
        "/api/v1/confirmations",
        headers=ha,
        json={"delivery_address": "MG Road"},
    ).json()
    cid = issued["confirmation_id"]
    secret = issued["confirmation_secret"]

    # Another user cannot inspect, confirm, or place order with User A's confirmation
    assert client.get(f"/api/v1/confirmations/{cid}", headers=hb).status_code == 404
    assert (
        client.post(
            f"/api/v1/confirmations/{cid}/confirm",
            headers=hb,
            json={"confirmation_secret": secret},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/v1/orders",
            headers=hb,
            json={"confirmation_id": cid, "confirmation_secret": secret},
        ).status_code
        == 404
    )

    # Unknown confirmation -> 404
    assert (
        client.get(f"/api/v1/confirmations/{uuid.uuid4()}", headers=ha).status_code == 404
    )

    # Boolean confirmed=true / client-supplied price rejected (422)
    assert (
        client.post("/api/v1/orders", headers=ha, json={"confirmed": True, "total_inr": 1}).status_code
        == 422
    )

    # Expire confirmation -> 409
    with session_factory() as db:
        row = db.get(Confirmation, uuid.UUID(cid))
        assert row is not None
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
        db.commit()

    exp = client.post(
        f"/api/v1/confirmations/{cid}/confirm",
        headers=ha,
        json={"confirmation_secret": secret},
    )
    assert exp.status_code == 409


def test_snapshot_invalidation_on_cart_price_profile_and_closed_restaurant(conf_env) -> None:
    client, session_factory = conf_env
    h = _new_user_headers(client, budget=3000)

    # 1. Cart mutation invalidates open confirmation
    client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 1})
    issued1 = client.post(
        "/api/v1/confirmations", headers=h, json={"delivery_address": "MG Road"}
    ).json()
    client.patch("/api/v1/cart/items/D0001", headers=h, json={"quantity": 2})
    assert (
        client.post(
            f"/api/v1/confirmations/{issued1['confirmation_id']}/confirm",
            headers=h,
            json={"confirmation_secret": issued1["confirmation_secret"]},
        ).status_code
        == 409
    )

    # 2. DB price change invalidates confirmation
    issued2 = client.post(
        "/api/v1/confirmations", headers=h, json={"delivery_address": "MG Road"}
    ).json()
    with session_factory() as db:
        d = db.get(Dish, "D0001")
        assert d is not None
        d.price = 550
        db.commit()
    assert (
        client.post(
            f"/api/v1/confirmations/{issued2['confirmation_id']}/confirm",
            headers=h,
            json={"confirmation_secret": issued2["confirmation_secret"]},
        ).status_code
        == 409
    )

    # 3. Profile allergen change after adding Peanut Snack invalidates confirmation (422)
    client.delete("/api/v1/cart/items/D0001", headers=h)
    client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0003", "quantity": 1})
    issued3 = client.post(
        "/api/v1/confirmations", headers=h, json={"delivery_address": "MG Road"}
    ).json()
    client.post(
        f"/api/v1/confirmations/{issued3['confirmation_id']}/confirm",
        headers=h,
        json={"confirmation_secret": issued3["confirmation_secret"]},
    )
    client.patch("/api/v1/profile", headers=h, json={"allergens": ["peanuts"]})
    assert (
        client.post(
            "/api/v1/orders",
            headers=h,
            json={
                "confirmation_id": issued3["confirmation_id"],
                "confirmation_secret": issued3["confirmation_secret"],
            },
        ).status_code
        == 422
    )

    # 4. Closing restaurant before placement prevents order AND does NOT consume confirmation
    client.patch("/api/v1/profile", headers=h, json={"allergens": []})
    issued4 = client.post(
        "/api/v1/confirmations", headers=h, json={"delivery_address": "MG Road"}
    ).json()
    client.post(
        f"/api/v1/confirmations/{issued4['confirmation_id']}/confirm",
        headers=h,
        json={"confirmation_secret": issued4["confirmation_secret"]},
    )
    with session_factory() as db:
        r = db.get(Restaurant, "R001")
        assert r is not None
        r.is_open = False
        db.commit()

    closed_resp = client.post(
        "/api/v1/orders",
        headers=h,
        json={
            "confirmation_id": issued4["confirmation_id"],
            "confirmation_secret": issued4["confirmation_secret"],
        },
    )
    assert closed_resp.status_code == 422
    st4 = client.get(f"/api/v1/confirmations/{issued4['confirmation_id']}", headers=h).json()
    assert st4["consumed_at"] is None
    assert st4["status"] == "invalidated"


def test_concurrent_placement_creates_at_most_one_order(test_settings: Settings, tmp_path) -> None:
    from sqlalchemy import create_engine
    from app.database.base import Base

    db_file = tmp_path / "concurrent_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 15},
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(
        bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
    )
    with session_factory() as db:
        db.add(
            Restaurant(
                id="R001",
                name="Chaat Hub 1",
                city="Bengaluru",
                cuisine="South Indian",
                description="Clean restaurant.",
                lat=13.04,
                lng=77.61,
                rating=Decimal("4.7"),
                open_hours="10:00-23:00",
                is_open=True,
                price_band=2,
            )
        )
        db.add(
            Dish(
                id="D0001",
                restaurant_id="R001",
                name="Standard Meal",
                veg_type="veg",
                jain_friendly=True,
                spice_level=2,
                allergens=[],
                price=500,
                prep_minutes=15,
                rating=Decimal("4.5"),
            )
        )
        db.commit()

    def _override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app = create_app(settings=test_settings)
    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as client:
        h = _new_user_headers(client, budget=3000)
        client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0001", "quantity": 1})
        issued = client.post(
            "/api/v1/confirmations", headers=h, json={"delivery_address": "MG Road"}
        ).json()
        cid = issued["confirmation_id"]
        secret = issued["confirmation_secret"]
        client.post(
            f"/api/v1/confirmations/{cid}/confirm",
            headers=h,
            json={"confirmation_secret": secret},
        )

        results: list[int] = []
        lock = threading.Lock()
        barrier = threading.Barrier(2)

        def _place():
            barrier.wait()
            resp = client.post(
                "/api/v1/orders",
                headers=h,
                json={"confirmation_id": cid, "confirmation_secret": secret},
            )
            with lock:
                results.append(resp.status_code)

        t1 = threading.Thread(target=_place)
        t2 = threading.Thread(target=_place)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

    assert sorted(results) == [201, 409]
    with session_factory() as db:
        assert db.scalar(select(func.count(Order.id))) == 1
    engine.dispose()
