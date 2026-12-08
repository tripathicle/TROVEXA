from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Product, Review, User
from app.schemas.review import CreateReviewRequest


class AlreadyReviewed(Exception):
    pass


def product_exists(db: Session, product_id: int) -> bool:
    return (
        db.scalar(
            select(Product.id).where(
                Product.id == product_id, Product.is_active.is_(True)
            )
        )
        is not None
    )


def list_reviews(
    db: Session, product_id: int, page: int, page_size: int
) -> tuple[list[Review], int]:
    total = (
        db.scalar(
            select(func.count())
            .select_from(Review)
            .where(Review.product_id == product_id)
        )
        or 0
    )
    reviews = list(
        db.scalars(
            select(Review)
            .where(Review.product_id == product_id)
            .options(selectinload(Review.user))
            .order_by(Review.created_at.desc(), Review.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    return reviews, total


def create_review(
    db: Session, user: User, product_id: int, payload: CreateReviewRequest
) -> Review:
    duplicate = db.scalar(
        select(Review.id).where(
            Review.user_id == user.id, Review.product_id == product_id
        )
    )
    if duplicate is not None:
        raise AlreadyReviewed()

    review = Review(
        user_id=user.id,
        product_id=product_id,
        rating=payload.rating,
        title=payload.title,
        body=payload.body,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review
