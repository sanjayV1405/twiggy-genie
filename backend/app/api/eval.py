"""Evaluator token endpoint following the exact competition contract."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.schemas.auth import EvalTokenRequest, EvalTokenResponse
from app.services.auth_service import issue_eval_token

router = APIRouter(prefix="/api/eval", tags=["eval"])


@router.post(
    "/token",
    response_model=EvalTokenResponse,
    summary="Create an isolated evaluator user and return its bearer token",
)
def create_eval_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
) -> EvalTokenResponse:
    return issue_eval_token(db, payload)
