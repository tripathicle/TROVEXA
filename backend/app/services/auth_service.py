import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import client_ip
from app.core.security import (
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.models import AuthEvent, RefreshToken, Role, User
from app.schemas.auth import RegisterRequest


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class InvalidRefreshToken(Exception):
    pass


def _user_agent(request: Request) -> str | None:
    value = request.headers.get("user-agent")
    return value[:255] if value else None


def _record_event(
    db: Session,
    request: Request,
    *,
    email: str,
    event_type: str,
    success: bool,
    user_id: int | None = None,
    detail: str | None = None,
) -> None:
    db.add(
        AuthEvent(
            user_id=user_id,
            email=email,
            event_type=event_type,
            success=success,
            ip=client_ip(request),
            user_agent=_user_agent(request),
            detail=detail,
        )
    )


def register_user(db: Session, data: RegisterRequest, request: Request) -> User:
    email = str(data.email).lower()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise EmailAlreadyRegistered()

    role = db.scalar(select(Role).where(Role.name == "customer"))
    if role is None:
        role = Role(name="customer", description="Standard storefront customer")
        db.add(role)
        db.flush()

    user = User(
        email=email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
        role_id=role.id,
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise EmailAlreadyRegistered() from None

    _record_event(db, request, email=email, event_type="register", success=True, user_id=user.id)
    db.commit()
    return user


def authenticate(db: Session, email: str, password: str, request: Request) -> User:
    email = email.lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(password, user.password_hash):
        _record_event(
            db,
            request,
            email=email,
            event_type="login",
            success=False,
            detail="invalid_credentials",
        )
        db.commit()
        raise InvalidCredentials()

    if not user.is_active:
        _record_event(
            db, request, email=email, event_type="login", success=False, detail="inactive"
        )
        db.commit()
        raise InvalidCredentials()

    _record_event(db, request, email=email, event_type="login", success=True, user_id=user.id)
    db.commit()
    return user


def issue_refresh_token(db: Session, user: User, request: Request) -> str:
    raw, token_hash = new_refresh_token()
    settings = get_settings()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=token_hash,
            family_id=str(uuid.uuid4()),
            expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_days),
            user_agent=_user_agent(request),
            ip=client_ip(request),
        )
    )
    db.commit()
    return raw


def _revoke_family(db: Session, family_id: str, now: datetime) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def rotate_refresh_token(db: Session, raw: str, request: Request) -> tuple[User, str]:
    now = datetime.now(UTC)
    token = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    if token is None:
        raise InvalidRefreshToken()

    user = token.user
    if token.revoked_at is not None or token.expires_at <= now:
        _revoke_family(db, token.family_id, now)
        _record_event(
            db,
            request,
            email=user.email,
            event_type="refresh_reuse",
            success=False,
            user_id=user.id,
            detail="revoked_or_expired",
        )
        db.commit()
        raise InvalidRefreshToken()

    if not user.is_active:
        _revoke_family(db, token.family_id, now)
        db.commit()
        raise InvalidRefreshToken()

    new_raw, new_hash = new_refresh_token()
    settings = get_settings()
    replacement = RefreshToken(
        user_id=user.id,
        token_hash=new_hash,
        family_id=token.family_id,
        expires_at=now + timedelta(days=settings.refresh_token_days),
        user_agent=_user_agent(request),
        ip=client_ip(request),
    )
    db.add(replacement)
    db.flush()
    token.revoked_at = now
    token.replaced_by_id = replacement.id
    _record_event(
        db, request, email=user.email, event_type="refresh", success=True, user_id=user.id
    )
    db.commit()
    return user, new_raw


def revoke_refresh_token(db: Session, raw: str) -> None:
    token = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw))
    )
    if token is not None and token.revoked_at is None:
        token.revoked_at = datetime.now(UTC)
        db.commit()


def change_password(
    db: Session, user: User, current_password: str, new_password: str, request: Request
) -> None:
    if not verify_password(current_password, user.password_hash):
        _record_event(
            db,
            request,
            email=user.email,
            event_type="change_password",
            success=False,
            user_id=user.id,
            detail="invalid_current_password",
        )
        db.commit()
        raise InvalidCredentials()

    user.password_hash = hash_password(new_password)
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    _record_event(
        db, request, email=user.email, event_type="change_password", success=True, user_id=user.id
    )
    db.commit()
