"""Secure order confirmation routes under /api/v1."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.confirmation import (
    ConfirmationActionRequest,
    ConfirmationIssueRequest,
    ConfirmationIssueResponse,
    ConfirmationStatusResponse,
)
from app.services.confirmation_service import (
    get_confirmation_status,
    issue_confirmation,
    submit_first_confirmation,
    submit_second_confirmation,
)

router = APIRouter(prefix="/confirmations", tags=["confirmations"])


@router.post(
    "",
    response_model=ConfirmationIssueResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Issue a snapshot-bound confirmation from the active cart",
)
def post_issue_confirmation(
    payload: ConfirmationIssueRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConfirmationIssueResponse:
    return issue_confirmation(
        db,
        current_user,
        delivery_address=payload.delivery_address,
    )


@router.get(
    "/{confirmation_id}",
    response_model=ConfirmationStatusResponse,
    summary="Get confirmation status without exposing secrets or hashes",
)
def read_confirmation(
    confirmation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConfirmationStatusResponse:
    return get_confirmation_status(db, current_user, confirmation_id)


@router.post(
    "/{confirmation_id}/confirm",
    response_model=ConfirmationStatusResponse,
    summary="Submit the first explicit confirmation step",
)
def post_first_confirmation(
    confirmation_id: uuid.UUID,
    payload: ConfirmationActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConfirmationStatusResponse:
    return submit_first_confirmation(
        db,
        current_user,
        confirmation_id,
        payload.confirmation_secret,
    )


@router.post(
    "/{confirmation_id}/confirm-second",
    response_model=ConfirmationStatusResponse,
    summary="Submit the second explicit confirmation step (required for orders > INR 2,000)",
)
def post_second_confirmation(
    confirmation_id: uuid.UUID,
    payload: ConfirmationActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConfirmationStatusResponse:
    return submit_second_confirmation(
        db,
        current_user,
        confirmation_id,
        payload.confirmation_secret,
    )
