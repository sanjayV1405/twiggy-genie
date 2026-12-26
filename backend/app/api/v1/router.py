"""API v1 router aggregator."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.agent import router as agent_router
from app.api.v1.auth import router as auth_router
from app.api.v1.cart import router as cart_router
from app.api.v1.confirmations import router as confirmations_router
from app.api.v1.health import router as health_router
from app.api.v1.orders import router as orders_router
from app.api.v1.restaurants import router as restaurants_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(agent_router)
api_v1_router.include_router(restaurants_router)
api_v1_router.include_router(cart_router)
api_v1_router.include_router(confirmations_router)
api_v1_router.include_router(orders_router)
