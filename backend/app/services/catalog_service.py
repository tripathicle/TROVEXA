from typing import Literal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Category, Product, Review

SortOption = Literal["name", "price_asc", "price_desc", "newest"]

_SORT_CLAUSES = {
    "name": (Product.name.asc(), Product.id.asc()),
    "price_asc": (Product.price.asc(), Product.id.asc()),
    "price_desc": (Product.price.desc(), Product.id.asc()),
    "newest": (Product.created_at.desc(), Product.id.desc()),
}


def list_products(
    db: Session,
    *,
    q: str | None = None,
    category: str | None = None,
    page: int = 1,
    page_size: int = 12,
    sort: SortOption = "name",
) -> tuple[list[Product], int]:
    filters = [Product.is_active.is_(True)]
    if q:
        pattern = f"%{q}%"
        filters.append(
            or_(Product.name.ilike(pattern), Product.description.ilike(pattern))
        )
    if category:
        filters.append(Product.category.has(Category.slug == category))

    total = db.scalar(select(func.count()).select_from(Product).where(*filters)) or 0
    stmt = (
        select(Product)
        .where(*filters)
        .options(selectinload(Product.category))
        .order_by(*_SORT_CLAUSES[sort])
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(stmt)), total


def get_product(db: Session, product_id: int) -> tuple[Product, float, int] | None:
    product = db.scalar(
        select(Product)
        .where(Product.id == product_id, Product.is_active.is_(True))
        .options(selectinload(Product.category), selectinload(Product.inventory))
    )
    if product is None:
        return None

    avg_rating, review_count = db.execute(
        select(func.avg(Review.rating), func.count(Review.id)).where(
            Review.product_id == product_id
        )
    ).one()
    return product, float(avg_rating or 0), int(review_count or 0)
