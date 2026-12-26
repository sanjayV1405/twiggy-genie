"""Comprehensive tests for Phase 04 Commerce API (restaurants, menus, cart, preview, orders, ETA)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.api.dependencies import get_db
from app.core.config import Settings
from app.main import create_app
from app.models.cart import Cart
from app.models.catalog import Dish, Restaurant
from app.models.order import Confirmation
from app.models.user import User
from app.services.eta_service import estimate_delivery_eta
from app.services.order_service import create_order_from_confirmation


@pytest.fixture
def commerce_env(test_settings: Settings, sqlite_engine):
    """Isolated TestClient + seeded small catalog covering open/closed, duplicate names, allergens."""
    session_factory = sessionmaker(
        bind=sqlite_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )

    with session_factory() as db:
        db.add_all(
            [
                Restaurant(
                    id="R001",
                    name="Chaat Hub 1",
                    city="Bengaluru",
                    cuisine="South Indian",
                    description="South Indian favourites in Bengaluru, cooked fresh.",
                    lat=13.04221,
                    lng=77.61355,
                    rating=Decimal("4.7"),
                    open_hours="10:00-23:00",
                    is_open=True,
                    price_band=2,
                ),
                Restaurant(
                    id="R002",
                    name="Royal Corner 2",
                    city="Bengaluru",
                    cuisine="North Indian",
                    description="North Indian classics.",
                    lat=12.9716,
                    lng=77.5946,
                    rating=Decimal("4.1"),
                    open_hours="10:00-23:00",
                    is_open=True,
                    price_band=1,
                ),
                Restaurant(
                    id="R013",
                    name="Spice Junction 13",
                    city="Bengaluru",
                    cuisine="Street Food",
                    description="Closed test restaurant.",
                    lat=12.91177,
                    lng=77.5361,
                    rating=Decimal("3.6"),
                    open_hours="10:00-23:00",
                    is_open=False,
                    price_band=3,
                ),
                Restaurant(
                    id="R003",
                    name="Coastal Spice 3",
                    city="Chennai",
                    cuisine="Seafood",
                    description="Fresh seafood.",
                    lat=13.0827,
                    lng=80.2707,
                    rating=Decimal("4.5"),
                    open_hours="10:00-23:00",
                    is_open=True,
                    price_band=2,
                ),
            ]
        )
        db.add_all(
            [
                # Duplicate names inside R001 with distinct IDs & prices
                Dish(
                    id="D0001",
                    restaurant_id="R001",
                    name="Rava Upma",
                    veg_type="veg",
                    jain_friendly=True,
                    spice_level=1,
                    allergens=[],
                    price=200,
                    prep_minutes=10,
                    rating=Decimal("4.6"),
                ),
                Dish(
                    id="D0002",
                    restaurant_id="R001",
                    name="Rava Upma",
                    veg_type="veg",
                    jain_friendly=True,
                    spice_level=0,
                    allergens=["peanut"],
                    price=250,
                    prep_minutes=15,
                    rating=Decimal("4.0"),
                ),
                Dish(
                    id="D0003",
                    restaurant_id="R001",
                    name="Chicken Dosa",
                    veg_type="nonveg",
                    jain_friendly=False,
                    spice_level=4,
                    allergens=[],
                    price=320,
                    prep_minutes=20,
                    rating=Decimal("4.3"),
                ),
                Dish(
                    id="D0010",
                    restaurant_id="R002",
                    name="Dal Tadka",
                    veg_type="veg",
                    jain_friendly=True,
                    spice_level=2,
                    allergens=[],
                    price=180,
                    prep_minutes=12,
                    rating=Decimal("4.2"),
                ),
                Dish(
                    id="D0020",
                    restaurant_id="R013",
                    name="Closed Pav Bhaji",
                    veg_type="veg",
                    jain_friendly=False,
                    spice_level=3,
                    allergens=[],
                    price=150,
                    prep_minutes=10,
                    rating=Decimal("3.8"),
                ),
                Dish(
                    id="D0030",
                    restaurant_id="R003",
                    name="Prawn Curry",
                    veg_type="nonveg",
                    jain_friendly=False,
                    spice_level=4,
                    allergens=["shellfish"],
                    price=400,
                    prep_minutes=22,
                    rating=Decimal("4.7"),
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


def _make_user_token(client: TestClient, diet: str = "veg", allergens=None, city: str = "Bengaluru", budget: int = 1000) -> str:
    resp = client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "allergens": allergens or [],
            "city": city,
            "budget": budget,
        },
    )
    assert resp.status_code == 200
    return resp.json()["token"]


def test_restaurant_search_filters_and_pagination(commerce_env) -> None:
    client, _ = commerce_env

    # Closed restaurant R013 excluded by default
    blr = client.get("/api/v1/restaurants", params={"city": "Bengaluru"})
    assert blr.status_code == 200
    ids = [r["id"] for r in blr.json()["items"]]
    assert ids == ["R001", "R002"]
    assert "R013" not in ids

    # include_closed=True exposes R013
    blr_all = client.get(
        "/api/v1/restaurants", params={"city": "Bengaluru", "include_closed": True}
    )
    assert "R013" in [r["id"] for r in blr_all.json()["items"]]

    # Combined filters: city + cuisine + min_rating + max_price_band
    filtered = client.get(
        "/api/v1/restaurants",
        params={
            "city": "Bengaluru",
            "cuisine": "South Indian",
            "min_rating": 4.5,
            "max_price_band": 2,
        },
    )
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == "R001"

    # Pagination
    p1 = client.get("/api/v1/restaurants", params={"page": 1, "page_size": 1}).json()
    p2 = client.get("/api/v1/restaurants", params={"page": 2, "page_size": 1}).json()
    assert p1["total"] == 3
    assert p1["total_pages"] == 3
    assert p1["items"][0]["id"] != p2["items"][0]["id"]

    # Unknown restaurant returns 404
    assert client.get("/api/v1/restaurants/R999").status_code == 404


def test_menu_retrieval_duplicate_names_and_filters(commerce_env) -> None:
    client, _ = commerce_env

    menu = client.get("/api/v1/restaurants/R001/menu")
    assert menu.status_code == 200
    dishes = menu.json()["dishes"]
    assert len(dishes) == 3
    # Duplicate dish name "Rava Upma" retained with distinct IDs D0001 and D0002
    upmas = [d for d in dishes if d["name"] == "Rava Upma"]
    assert {d["id"] for d in upmas} == {"D0001", "D0002"}

    # Allergen exclusion (plural alias "peanuts" matches "peanut")
    safe = client.get(
        "/api/v1/restaurants/R001/menu",
        params={"veg_type": "veg", "jain_only": True, "exclude_allergens": "peanuts"},
    )
    assert [d["id"] for d in safe.json()["dishes"]] == ["D0001"]

    # Invalid restaurant returns 404
    assert client.get("/api/v1/restaurants/R999/menu").status_code == 404


def test_cart_operations_security_and_isolation(commerce_env) -> None:
    client, _ = commerce_env
    tok_a = _make_user_token(client)
    tok_b = _make_user_token(client)
    ha = {"Authorization": f"Bearer {tok_a}"}
    hb = {"Authorization": f"Bearer {tok_b}"}

    # Unauthenticated cart access rejected
    assert client.get("/api/v1/cart").status_code == 401

    # Add valid item -> server computes price (200 * 2 = 400)
    added = client.post(
        "/api/v1/cart/items", headers=ha, json={"dish_id": "D0001", "quantity": 2}
    )
    assert added.status_code == 200
    assert added.json()["subtotal_inr"] == 400
    assert added.json()["version"] == 2

    # Price tampering rejected with 422
    tamper = client.post(
        "/api/v1/cart/items",
        headers=ha,
        json={"dish_id": "D0001", "quantity": 1, "unit_price_inr": 1},
    )
    assert tamper.status_code == 422

    # Zero / negative quantity rejected
    assert (
        client.post(
            "/api/v1/cart/items", headers=ha, json={"dish_id": "D0001", "quantity": 0}
        ).status_code
        == 422
    )

    # Invalid dish ID rejected
    assert (
        client.post(
            "/api/v1/cart/items", headers=ha, json={"dish_id": "D9999", "quantity": 1}
        ).status_code
        == 404
    )

    # Closed restaurant dish rejected
    assert (
        client.post(
            "/api/v1/cart/items", headers=ha, json={"dish_id": "D0020", "quantity": 1}
        ).status_code
        == 409
    )

    # Mixed restaurant dish rejected
    assert (
        client.post(
            "/api/v1/cart/items", headers=ha, json={"dish_id": "D0010", "quantity": 1}
        ).status_code
        == 409
    )

    # User B sees empty cart (strict isolation)
    cart_b = client.get("/api/v1/cart", headers=hb).json()
    assert cart_b["items"] == []
    assert cart_b["subtotal_inr"] == 0

    # Update quantity
    upd = client.patch("/api/v1/cart/items/D0001", headers=ha, json={"quantity": 3})
    assert upd.status_code == 200
    assert upd.json()["subtotal_inr"] == 600

    # Remove item -> cart clears cleanly
    rem = client.delete("/api/v1/cart/items/D0001", headers=ha)
    assert rem.status_code == 200
    assert rem.json()["items"] == []


def test_order_preview_price_recalc_allergen_and_closed_checks(commerce_env) -> None:
    client, session_factory = commerce_env
    tok = _make_user_token(client, diet="veg", allergens=["peanuts"], city="Bengaluru")
    h = {"Authorization": f"Bearer {tok}"}

    # Empty cart preview
    empty = client.post("/api/v1/orders/preview", headers=h, json={}).json()
    assert empty["is_orderable"] is False
    assert "Cart is empty." in empty["rejection_reasons"]

    # Add safe dish D0001 first, then update profile to declare peanut? Or test direct rejection:
    tok_no_allergy = _make_user_token(client, diet="veg", allergens=[], city="Bengaluru", budget=1000)
    hn = {"Authorization": f"Bearer {tok_no_allergy}"}
    # Peanut-allergic user is immediately blocked from adding D0002 at cart add
    blocked = client.post("/api/v1/cart/items", headers=h, json={"dish_id": "D0002", "quantity": 1})
    assert blocked.status_code == 422
    assert blocked.json()["error"]["code"] == "ALLERGEN_MATCH"

    # Simulate user adding D0002 first, then updating profile to declare peanut allergy -> preview rejects
    client.post("/api/v1/cart/items", headers=hn, json={"dish_id": "D0002", "quantity": 1})
    client.patch("/api/v1/profile", headers=hn, json={"allergens": ["peanuts"]})
    prev_bad = client.post("/api/v1/orders/preview", headers=hn, json={}).json()
    assert prev_bad["is_orderable"] is False
    assert any("allergen" in r.lower() for r in prev_bad["rejection_reasons"])

    # Replace with safe dish D0001 and simulate DB price update
    client.delete("/api/v1/cart/items/D0002", headers=hn)
    client.post("/api/v1/cart/items", headers=hn, json={"dish_id": "D0001", "quantity": 2})

    with session_factory() as db:
        d = db.get(Dish, "D0001")
        assert d is not None
        d.price = 225
        db.commit()

    prev_ok = client.post("/api/v1/orders/preview", headers=hn, json={}).json()
    assert prev_ok["is_orderable"] is True
    # Server recalculated updated price: 225 * 2 = 450 (not stale 200 * 2 = 400)
    assert prev_ok["subtotal_inr"] == 450
    assert prev_ok["eta"]["eta_is_estimated"] is True
    assert prev_ok["eta"]["coordinate_source"] == "city_centre_fallback"

    # Provide customer coordinates -> eta_is_estimated becomes False
    prev_coords = client.post(
        "/api/v1/orders/preview",
        headers=hn,
        json={"customer_lat": 12.9716, "customer_lng": 77.5946},
    ).json()
    assert prev_coords["eta"]["eta_is_estimated"] is False
    assert prev_coords["eta"]["coordinate_source"] == "customer_coordinates"

    # Close restaurant -> preview rejects orderability without deleting cart item
    with session_factory() as db:
        r = db.get(Restaurant, "R001")
        assert r is not None
        r.is_open = False
        db.commit()

    prev_closed = client.post("/api/v1/orders/preview", headers=hn, json={}).json()
    assert prev_closed["is_orderable"] is False
    assert any("closed" in r.lower() for r in prev_closed["rejection_reasons"])
    assert len(prev_closed["items"]) == 1


def test_order_lifecycle_transitions_cancellation_and_ownership(commerce_env) -> None:
    client, session_factory = commerce_env
    tok_a = _make_user_token(client, diet="veg")
    tok_b = _make_user_token(client, diet="veg")
    ha = {"Authorization": f"Bearer {tok_a}"}
    hb = {"Authorization": f"Bearer {tok_b}"}

    client.post("/api/v1/cart/items", headers=ha, json={"dish_id": "D0001", "quantity": 2})

    # Create order foundation record using an explicit Confirmation row
    with session_factory() as db:
        user_a = db.scalar(select(User).where(User.role == "eval"))
        assert user_a is not None
        cart_a = db.scalar(select(Cart).where(Cart.user_id == user_a.id, Cart.status == "active"))
        assert cart_a is not None
        conf = Confirmation(
            user_id=user_a.id,
            cart_id=cart_a.id,
            cart_version=cart_a.version,
            cart_snapshot_hash="test-hash",
            total_inr=400,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        )
        db.add(conf)
        db.flush()
        created = create_order_from_confirmation(
            db,
            user=user_a,
            cart=cart_a,
            confirmation=conf,
            idempotency_key="idem-phase4-1",
            delivery_address="MG Road, Bengaluru",
        )
        order_id = str(created.id)
        assert created.status == "placed"
        assert created.total_inr == 400
        assert created.items[0].dish_name_snapshot == "Rava Upma"

    # Cross-user access denied (404)
    assert client.get(f"/api/v1/orders/{order_id}", headers=hb).status_code == 404
    assert client.post(f"/api/v1/orders/{order_id}/cancel", headers=hb, json={}).status_code == 404

    # Invalid jump placed -> delivered rejected (409)
    assert (
        client.patch(
            f"/api/v1/orders/{order_id}/status",
            headers=ha,
            json={"status": "delivered"},
        ).status_code
        == 409
    )

    # Valid lifecycle chain: placed -> accepted -> preparing -> out_for_delivery -> delivered
    for next_status in ("accepted", "preparing", "out_for_delivery", "delivered"):
        r = client.patch(
            f"/api/v1/orders/{order_id}/status",
            headers=ha,
            json={"status": next_status},
        )
        assert r.status_code == 200
        assert r.json()["status"] == next_status
        if next_status == "preparing":
            # Cannot cancel once preparing
            assert (
                client.post(
                    f"/api/v1/orders/{order_id}/cancel", headers=ha, json={}
                ).status_code
                == 409
            )

    # Terminal state rejects further transitions
    assert (
        client.patch(
            f"/api/v1/orders/{order_id}/status",
            headers=ha,
            json={"status": "cancelled"},
        ).status_code
        == 409
    )


def test_eta_estimator_units_and_fallbacks() -> None:
    est_fallback = estimate_delivery_eta(
        restaurant_lat=13.04221,
        restaurant_lng=77.61355,
        city="Bengaluru",
        prep_minutes=15,
    )
    assert est_fallback.eta_is_estimated is True
    assert est_fallback.coordinate_source == "city_centre_fallback"
    assert (
        est_fallback.total_eta_minutes
        == est_fallback.prep_minutes + est_fallback.travel_minutes + est_fallback.buffer_minutes
    )

    est_exact = estimate_delivery_eta(
        restaurant_lat=13.04221,
        restaurant_lng=77.61355,
        city="Bengaluru",
        prep_minutes=15,
        customer_lat=13.04221,
        customer_lng=77.61355,
    )
    assert est_exact.eta_is_estimated is False
    assert est_exact.coordinate_source == "customer_coordinates"
    assert est_exact.distance_km == 0.0
    assert est_exact.travel_minutes == 5
