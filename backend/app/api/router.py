from fastapi import APIRouter

from app.api.routes import (
    admin,
    auth,
    cart,
    categories,
    orders,
    products,
    reviews,
    security_lab,
    waf_lab,
)

router = APIRouter()
router.include_router(auth.router)
router.include_router(admin.router)
router.include_router(products.router)
router.include_router(reviews.router)
router.include_router(categories.router)
router.include_router(cart.router)
router.include_router(orders.router)
router.include_router(security_lab.router)
router.include_router(waf_lab.router)
