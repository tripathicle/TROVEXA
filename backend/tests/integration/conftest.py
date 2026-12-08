import os
from collections.abc import Generator
from pathlib import Path

# TestClient speaks plain HTTP, so Secure cookies would never be sent back.
os.environ.setdefault("COOKIE_SECURE", "false")

import pytest  # noqa: E402
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from alembic import command

BACKEND_ROOT = Path(__file__).resolve().parents[2]
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://trovexa:trovexa@localhost:5432/trovexa_test",
)


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    engine = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(cfg, "head")
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(autouse=True)
def clean_db(engine: Engine) -> Generator[None, None, None]:
    import app.models  # noqa: F401  (register all mappings)
    from app.db.base import Base

    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def db(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


AUTH_PASSWORD = "Customer123!Pass"


def _register_and_login(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": AUTH_PASSWORD, "full_name": "Fixture User"},
    )
    assert response.status_code == 201, response.text
    response = client.post("/api/auth/login", json={"email": email, "password": AUTH_PASSWORD})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def customer_headers(client: TestClient) -> dict[str, str]:
    token = _register_and_login(client, "customer-fixture@trovexa.dev")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client: TestClient, db: Session) -> dict[str, str]:
    from sqlalchemy import select

    from app.models import Role, User

    email = "admin-fixture@trovexa.dev"
    assert (
        client.post(
            "/api/auth/register",
            json={"email": email, "password": AUTH_PASSWORD, "full_name": "Admin Fixture"},
        ).status_code
        == 201
    )
    user = db.scalar(select(User).where(User.email == email))
    role = db.scalar(select(Role).where(Role.name == "admin"))
    if role is None:
        role = Role(name="admin", description="Store administrator")
        db.add(role)
        db.flush()
    user.role_id = role.id
    db.commit()

    response = client.post("/api/auth/login", json={"email": email, "password": AUTH_PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Generator[TestClient, None, None]:
    from app.db.base import get_db
    from app.main import create_app

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
