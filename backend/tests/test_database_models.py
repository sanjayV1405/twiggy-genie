"""SQLAlchemy metadata, constraints, relationships, and PostgreSQL DDL tests."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateIndex, CreateTable

from app.core.security import hash_access_token, verify_token_hash
from app.database.base import Base
from app.models import (
    AccessToken,
    Cart,
    CartItem,
    Confirmation,
    ConversationSession,
    Dish,
    Order,
    OrderEvent,
    OrderItem,
    Restaurant,
    User,
    UserProfile,
)

REQUIRED_TABLES = {
    "users",
    "user_profiles",
    "restaurants",
    "dishes",
    "conversation_sessions",
    "carts",
    "cart_items",
    "confirmations",
    "orders",
    "order_items",
    "order_events",
    "access_tokens",
}


def test_all_required_tables_present_in_metadata() -> None:
    actual = set(Base.metadata.tables.keys())
    assert REQUIRED_TABLES.issubset(actual)
    assert len(actual) == 12


def test_postgresql_ddl_compiles_with_native_types_and_gin_index() -> None:
    pg_dialect = postgresql.dialect()
    dishes_ddl = str(CreateTable(Dish.__table__).compile(dialect=pg_dialect))
    assert "TEXT[]" in dishes_ddl
    assert "spice_level >= 0 AND spice_level <= 5" in dishes_ddl

    events_ddl = str(CreateTable(OrderEvent.__table__).compile(dialect=pg_dialect))
    assert "JSONB" in events_ddl
    assert "BIGSERIAL" in events_ddl or "BIGINT" in events_ddl

    gin_index = next(
        idx for idx in Dish.__table__.indexes if idx.name == "ix_dishes_allergens_gin"
    )
    gin_ddl = str(CreateIndex(gin_index).compile(dialect=pg_dialect))
    assert "USING gin" in gin_ddl

    users_ddl = str(CreateTable(User.__table__).compile(dialect=pg_dialect))
    assert "UUID" in users_ddl


def test_preserved_ids_and_spice_zero_allowed(sqlite_engine) -> None:
    with Session(sqlite_engine) as db:
        rest = Restaurant(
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
        )
        dish = Dish(
            id="D0013",
            restaurant_id="R001",
            name="Idli Sambar (Regular)",
            veg_type="veg",
            jain_friendly=True,
            spice_level=0,
            allergens=[],
            price=286,
            prep_minutes=12,
            rating=Decimal("4.2"),
        )
        db.add_all([rest, dish])
        db.commit()

        loaded = db.get(Dish, "D0013")
        assert loaded is not None
        assert loaded.restaurant.id == "R001"
        assert loaded.spice_level == 0


def test_jain_implies_veg_constraint_enforced(sqlite_engine) -> None:
    with Session(sqlite_engine) as db:
        rest = Restaurant(
            id="R002",
            name="Test Diner",
            city="Mumbai",
            cuisine="North Indian",
            description="Test",
            lat=19.0,
            lng=72.8,
            rating=Decimal("4.0"),
            open_hours="10:00-23:00",
            is_open=True,
            price_band=2,
        )
        bad_dish = Dish(
            id="D9999",
            restaurant_id="R002",
            name="Invalid Jain Chicken",
            veg_type="nonveg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=300,
            prep_minutes=15,
            rating=Decimal("4.0"),
        )
        db.add_all([rest, bad_dish])
        with pytest.raises(IntegrityError):
            db.commit()


def test_end_to_end_relationships_and_uniqueness_constraints(sqlite_engine) -> None:
    now = datetime.now(timezone.utc)
    with Session(sqlite_engine) as db:
        user = User(email="alice@example.com", display_name="Alice", role="customer")
        db.add(user)
        db.flush()

        profile = UserProfile(
            user_id=user.id, diet="veg", allergens=["peanut"], city="Bengaluru"
        )
        token_hash = hash_access_token("sample-raw-token")
        assert verify_token_hash("sample-raw-token", token_hash)
        token = AccessToken(
            user_id=user.id,
            token_hash=token_hash,
            label="test",
            expires_at=now + timedelta(hours=1),
        )
        session = ConversationSession(user_id=user.id, title="Lunch", model_used="gemini")
        rest = Restaurant(
            id="R001",
            name="Chaat Hub 1",
            city="Bengaluru",
            cuisine="South Indian",
            description="Test",
            lat=13.04,
            lng=77.61,
            rating=Decimal("4.7"),
            open_hours="10:00-23:00",
            is_open=True,
            price_band=2,
        )
        dish = Dish(
            id="D0001",
            restaurant_id="R001",
            name="Mysore Masala Dosa",
            veg_type="veg",
            jain_friendly=False,
            spice_level=4,
            allergens=[],
            price=343,
            prep_minutes=10,
            rating=Decimal("4.1"),
        )
        db.add_all([profile, token, session, rest, dish])
        db.flush()

        cart = Cart(user_id=user.id, restaurant_id="R001", session_id=session.id)
        db.add(cart)
        db.flush()

        item = CartItem(
            cart_id=cart.id, dish_id="D0001", quantity=1, unit_price_snapshot=343
        )
        confirm = Confirmation(
            user_id=user.id,
            cart_id=cart.id,
            cart_version=1,
            cart_snapshot_hash="abc123",
            total_inr=343,
            expires_at=now + timedelta(minutes=5),
        )
        db.add_all([item, confirm])
        db.flush()

        order = Order(
            user_id=user.id,
            restaurant_id="R001",
            confirmation_id=confirm.id,
            idempotency_key="idem-001",
            subtotal_inr=343,
            total_inr=343,
            delivery_address="Indiranagar, Bengaluru",
            estimated_eta_minutes=25,
            eta_is_estimated=True,
        )
        db.add(order)
        db.flush()

        order_item = OrderItem(
            order_id=order.id,
            dish_id="D0001",
            dish_name_snapshot="Mysore Masala Dosa",
            quantity=1,
            unit_price_inr=343,
            line_total_inr=343,
        )
        event = OrderEvent(
            order_id=order.id,
            user_id=user.id,
            event_type="order_placed",
            payload={"total_inr": 343},
        )
        db.add_all([order_item, event])
        db.commit()

        # Verify confirmation_id uniqueness prevents replay orders
        duplicate_order = Order(
            user_id=user.id,
            restaurant_id="R001",
            confirmation_id=confirm.id,
            idempotency_key="idem-002",
            subtotal_inr=343,
            total_inr=343,
            delivery_address="Indiranagar, Bengaluru",
        )
        db.add(duplicate_order)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        # Verify single active cart per user
        second_active_cart = Cart(user_id=user.id, restaurant_id="R001")
        db.add(second_active_cart)
        with pytest.raises(IntegrityError):
            db.commit()
