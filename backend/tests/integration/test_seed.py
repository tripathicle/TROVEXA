import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import Category, LabItem, LabNote, Product, Role, User


def test_seed_is_idempotent(db: Session) -> None:
    seed_development_data(db)
    seed_development_data(db)

    assert db.scalar(select(func.count()).select_from(Role)) == 2
    assert db.scalar(select(func.count()).select_from(User)) == 3
    assert db.scalar(select(func.count()).select_from(Category)) == 4
    assert db.scalar(select(func.count()).select_from(Product)) == 12
    assert db.scalar(select(func.count()).select_from(LabItem)) == 2
    assert db.scalar(select(func.count()).select_from(LabNote)) == 1

    admin = db.scalar(select(User).where(User.email == "admin@trovexa.dev"))
    assert admin is not None and admin.role.name == "admin"

    customer = db.scalar(select(User).where(User.email == "customer@trovexa.dev"))
    assert customer is not None and customer.role.name == "customer"
    assert customer.cart is not None
    assert len(customer.cart.items) == 1


def test_seed_refuses_production(db: Session) -> None:
    with pytest.raises(RuntimeError):
        seed_development_data(db, environment="production")
