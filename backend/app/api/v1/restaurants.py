"""Restaurant search, detail, and menu routes under /api/v1."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.schemas.commerce import (
    RestaurantListResponse,
    RestaurantMenuResponse,
    RestaurantSummary,
)
from app.services.restaurant_service import (
    get_restaurant_detail,
    get_restaurant_menu,
    list_restaurants,
)

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("", response_model=RestaurantListResponse, summary="Search and list restaurants")
def search_restaurants(
    city: str | None = Query(default=None, max_length=100),
    cuisine: str | None = Query(default=None, max_length=100),
    diet: str | None = Query(default=None, pattern="^(veg|jain|eggetarian|nonveg)$"),
    veg_only: bool = Query(default=False),
    min_price_band: int | None = Query(default=None, ge=1, le=4),
    max_price_band: int | None = Query(default=None, ge=1, le=4),
    min_rating: float | None = Query(default=None, ge=0, le=5),
    max_eta_minutes: int | None = Query(default=None, ge=1, le=240),
    include_closed: bool = Query(default=False),
    customer_lat: float | None = Query(default=None, ge=-90, le=90),
    customer_lng: float | None = Query(default=None, ge=-180, le=180),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> RestaurantListResponse:
    return list_restaurants(
        db,
        city=city,
        cuisine=cuisine,
        diet=diet,
        veg_only=veg_only,
        min_price_band=min_price_band,
        max_price_band=max_price_band,
        min_rating=min_rating,
        max_eta_minutes=max_eta_minutes,
        include_closed=include_closed,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{restaurant_id}",
    response_model=RestaurantSummary,
    summary="Get restaurant details by ID",
)
def read_restaurant(
    restaurant_id: str,
    customer_lat: float | None = Query(default=None, ge=-90, le=90),
    customer_lng: float | None = Query(default=None, ge=-180, le=180),
    db: Session = Depends(get_db),
) -> RestaurantSummary:
    return get_restaurant_detail(
        db,
        restaurant_id,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )


@router.get(
    "/{restaurant_id}/menu",
    response_model=RestaurantMenuResponse,
    summary="Get restaurant menu with optional dish filters",
)
def read_restaurant_menu(
    restaurant_id: str,
    diet: str | None = Query(default=None, pattern="^(veg|jain|eggetarian|nonveg)$"),
    veg_type: str | None = Query(default=None, pattern="^(veg|egg|nonveg)$"),
    jain_only: bool = Query(default=False),
    max_price: int | None = Query(default=None, gt=0),
    min_spice: int | None = Query(default=None, ge=0, le=5),
    max_spice: int | None = Query(default=None, ge=0, le=5),
    exclude_allergens: str | None = Query(
        default=None,
        description="Comma-separated allergen tags to exclude",
    ),
    customer_lat: float | None = Query(default=None, ge=-90, le=90),
    customer_lng: float | None = Query(default=None, ge=-180, le=180),
    db: Session = Depends(get_db),
) -> RestaurantMenuResponse:
    allergens_list = (
        [a.strip() for a in exclude_allergens.split(",") if a.strip()]
        if exclude_allergens
        else None
    )
    return get_restaurant_menu(
        db,
        restaurant_id,
        diet=diet,
        veg_type=veg_type,
        jain_only=jain_only,
        max_price=max_price,
        min_spice=min_spice,
        max_spice=max_spice,
        exclude_allergens=allergens_list,
        customer_lat=customer_lat,
        customer_lng=customer_lng,
    )
