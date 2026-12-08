from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.base import get_db
from app.models import User
from app.schemas.admin import AdminProductResponse, ProductPayload
from app.schemas.product import (
    CategoryResponse,
    ProductDetail,
    ProductListResponse,
    ProductSummary,
)
from app.services import admin_service, catalog_service
from app.services.catalog_service import SortOption

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=ProductListResponse)
def list_products(
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query(max_length=100)] = None,
    category: Annotated[str | None, Query(max_length=80)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 12,
    sort: Annotated[SortOption, Query()] = "name",
) -> ProductListResponse:
    products, total = catalog_service.list_products(
        db, q=q, category=category, page=page, page_size=page_size, sort=sort
    )
    return ProductListResponse(
        items=[ProductSummary.model_validate(product) for product in products],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{product_id}", response_model=ProductDetail)
def get_product(
    product_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> ProductDetail:
    result = catalog_service.get_product(db, product_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )

    product, avg_rating, review_count = result
    return ProductDetail(
        id=product.id,
        name=product.name,
        slug=product.slug,
        price=product.price,
        image_url=product.image_url,
        category=CategoryResponse.model_validate(product.category),
        description=product.description,
        stock=product.inventory.quantity if product.inventory else 0,
        avg_rating=round(avg_rating, 2),
        review_count=review_count,
    )


def _admin_product(product, stock: int) -> AdminProductResponse:
    return AdminProductResponse(
        id=product.id,
        name=product.name,
        slug=product.slug,
        category_id=product.category_id,
        description=product.description,
        price=product.price,
        image_url=product.image_url,
        stock=stock,
    )


def _admin_conflict(exc: admin_service.Conflict) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)


def _admin_not_found(exc: admin_service.NotFound) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.detail)


@router.post("", response_model=AdminProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductPayload,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminProductResponse:
    try:
        product = admin_service.create_product(
            db,
            category_id=payload.category_id,
            name=payload.name,
            slug=payload.slug,
            description=payload.description,
            price=payload.price,
            image_url=payload.image_url,
            stock=payload.stock,
        )
    except admin_service.NotFound as exc:
        raise _admin_not_found(exc) from None
    except admin_service.Conflict as exc:
        raise _admin_conflict(exc) from None
    db.refresh(product)
    return _admin_product(product, payload.stock)


@router.put("/{product_id}", response_model=AdminProductResponse)
def update_product(
    product_id: int,
    payload: ProductPayload,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminProductResponse:
    try:
        product = admin_service.update_product(
            db,
            product_id,
            category_id=payload.category_id,
            name=payload.name,
            slug=payload.slug,
            description=payload.description,
            price=payload.price,
            image_url=payload.image_url,
        )
    except admin_service.NotFound as exc:
        raise _admin_not_found(exc) from None
    except admin_service.Conflict as exc:
        raise _admin_conflict(exc) from None
    try:
        inventory = admin_service.update_inventory(db, product_id, payload.stock)
    except admin_service.Conflict as exc:
        raise _admin_conflict(exc) from None
    return _admin_product(product, inventory.quantity)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    try:
        admin_service.delete_product(db, product_id)
    except admin_service.NotFound as exc:
        raise _admin_not_found(exc) from None
    except admin_service.Conflict as exc:
        raise _admin_conflict(exc) from None
