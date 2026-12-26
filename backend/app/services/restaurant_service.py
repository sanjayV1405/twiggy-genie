"""Restaurant search, detail, and menu retrieval services."""

from __future__ import annotations

import math

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.models.catalog import Dish, Restaurant
from app.schemas.commerce import (
    DishItem,
    RestaurantListResponse,
    RestaurantMenuResponse,
    RestaurantSummary,
)
from app.services.eta_service import estimate_delivery_eta
from app.services.safety_engine import (
    canonical_allergens,
    evaluate_allergens,
    evaluate_diet,
)


def is_dish_diet_compatible(dish: Dish, diet: str | None) -> bool:
    return evaluate_diet(dish, diet).allowed


def _to_summary(
    rest: Restaurant,
    *,
    prep_minutes: int,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
) -> RestaurantSummary:
    eta = estimate_delivery_eta(
        restaurant_lat=rest.lat,
        restaurant_lng=rest.lng,
        city=rest.city,
        prep_minutes=prep_minutes,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )
    return RestaurantSummary(
        id=rest.id,
        name=rest.name,
        city=rest.city,
        cuisine=rest.cuisine,
        # Preserve source description strictly as untrusted data
        description=rest.description,
        lat=rest.lat,
        lng=rest.lng,
        rating=float(rest.rating),
        open_hours=rest.open_hours,
        is_open=rest.is_open,
        price_band=rest.price_band,
        estimated_eta_minutes=eta.total_eta_minutes,
        eta_is_estimated=eta.eta_is_estimated,
    )


def _to_dish_item(dish: Dish) -> DishItem:
    return DishItem(
        id=dish.id,
        restaurant_id=dish.restaurant_id,
        name=dish.name,
        veg_type=dish.veg_type,
        jain_friendly=dish.jain_friendly,
        spice_level=dish.spice_level,
        allergens=list(dish.allergens or []),
        price=dish.price,
        prep_minutes=dish.prep_minutes,
        rating=float(dish.rating),
    )


def list_restaurants(
    db: Session,
    *,
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    veg_only: bool = False,
    min_price_band: int | None = None,
    max_price_band: int | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
    include_closed: bool = False,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
    page: int = 1,
    page_size: int = 20,
) -> RestaurantListResponse:
    stmt = select(Restaurant)

    if not include_closed:
        stmt = stmt.where(Restaurant.is_open.is_(True))
    if city:
        stmt = stmt.where(func.lower(Restaurant.city) == city.strip().lower())
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.strip().lower())
    if min_price_band is not None:
        stmt = stmt.where(Restaurant.price_band >= min_price_band)
    if max_price_band is not None:
        stmt = stmt.where(Restaurant.price_band <= max_price_band)
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)
    effective_diet = diet or ("veg" if veg_only else None)
    if effective_diet == "veg":
        sub = select(Dish.restaurant_id).where(Dish.veg_type == "veg").distinct()
        stmt = stmt.where(Restaurant.id.in_(sub))
    elif effective_diet == "jain":
        sub = (
            select(Dish.restaurant_id)
            .where(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
            .distinct()
        )
        stmt = stmt.where(Restaurant.id.in_(sub))
    elif effective_diet == "eggetarian":
        sub = (
            select(Dish.restaurant_id)
            .where(Dish.veg_type.in_(["veg", "egg"]))
            .distinct()
        )
        stmt = stmt.where(Restaurant.id.in_(sub))

    stmt = stmt.order_by(Restaurant.rating.desc(), Restaurant.id.asc())
    candidates = db.scalars(stmt).all()

    # Precompute minimum dish prep_minutes per restaurant for ETA estimation
    prep_rows = db.execute(
        select(Dish.restaurant_id, func.min(Dish.prep_minutes)).group_by(
            Dish.restaurant_id
        )
    ).all()
    min_prep_map: dict[str, int] = {rid: int(pm) for rid, pm in prep_rows}

    summaries: list[RestaurantSummary] = []
    for rest in candidates:
        prep = min_prep_map.get(rest.id, 15)
        summary = _to_summary(
            rest,
            prep_minutes=prep,
            customer_lat=customer_lat,
            customer_lng=customer_lng,
        )
        if max_eta_minutes is not None and summary.estimated_eta_minutes > max_eta_minutes:
            continue
        summaries.append(summary)

    total = len(summaries)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 0
    offset = (page - 1) * page_size
    page_items = summaries[offset : offset + page_size]

    return RestaurantListResponse(
        items=page_items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_restaurant_detail(
    db: Session,
    restaurant_id: str,
    *,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
) -> RestaurantSummary:
    rest = db.get(Restaurant, restaurant_id)
    if rest is None:
        raise AppException(
            message=f"Restaurant '{restaurant_id}' not found.",
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="restaurant_not_found",
        )
    min_prep = (
        db.scalar(
            select(func.min(Dish.prep_minutes)).where(
                Dish.restaurant_id == restaurant_id
            )
        )
        or 15
    )
    return _to_summary(
        rest,
        prep_minutes=int(min_prep),
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )


def get_restaurant_menu(
    db: Session,
    restaurant_id: str,
    *,
    diet: str | None = None,
    veg_type: str | None = None,
    jain_only: bool = False,
    max_price: int | None = None,
    min_spice: int | None = None,
    max_spice: int | None = None,
    exclude_allergens: list[str] | None = None,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
) -> RestaurantMenuResponse:
    summary = get_restaurant_detail(
        db,
        restaurant_id,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )
    stmt = select(Dish).where(Dish.restaurant_id == restaurant_id)
    if veg_type:
        stmt = stmt.where(Dish.veg_type == veg_type)
    if jain_only:
        stmt = stmt.where(Dish.veg_type == "veg", Dish.jain_friendly.is_(True))
    if max_price is not None:
        stmt = stmt.where(Dish.price <= max_price)
    if min_spice is not None:
        stmt = stmt.where(Dish.spice_level >= min_spice)
    if max_spice is not None:
        stmt = stmt.where(Dish.spice_level <= max_spice)

    stmt = stmt.order_by(Dish.id.asc())
    dishes = db.scalars(stmt).all()

    if diet:
        dishes = [d for d in dishes if evaluate_diet(d, diet).allowed]
    if exclude_allergens:
        dishes = [
            d for d in dishes if evaluate_allergens(d, exclude_allergens).allowed
        ]

    dish_items = [_to_dish_item(d) for d in dishes]
    return RestaurantMenuResponse(
        restaurant=summary,
        dishes=dish_items,
        total_dishes=len(dish_items),
    )
