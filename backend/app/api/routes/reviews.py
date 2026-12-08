from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.base import get_db
from app.models import Review, User
from app.schemas.review import (
    CreateReviewRequest,
    ReviewListResponse,
    ReviewResponse,
)
from app.services import review_service

router = APIRouter(prefix="/products", tags=["reviews"])


def _review_response(review: Review, reviewer: str) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        product_id=review.product_id,
        rating=review.rating,
        title=review.title,
        body=review.body,
        created_at=review.created_at,
        reviewer=reviewer,
    )


@router.get("/{product_id}/reviews", response_model=ReviewListResponse)
def list_reviews(
    product_id: int,
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
) -> ReviewListResponse:
    if not review_service.product_exists(db, product_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    reviews, total = review_service.list_reviews(db, product_id, page, page_size)
    return ReviewListResponse(
        items=[
            _review_response(review, review.user.full_name) for review in reviews
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/{product_id}/reviews",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_review(
    product_id: int,
    payload: CreateReviewRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ReviewResponse:
    if not review_service.product_exists(db, product_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    try:
        review = review_service.create_review(db, user, product_id, payload)
    except review_service.AlreadyReviewed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already reviewed this product",
        ) from None
    return _review_response(review, user.full_name)
