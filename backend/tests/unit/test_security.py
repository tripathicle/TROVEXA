from datetime import timedelta

import pytest

from app.core.security import (
    TokenError,
    create_access_token,
    decode_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    validate_password_strength,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("CorrectHorse!Battery9")
    assert hashed != "CorrectHorse!Battery9"
    assert verify_password("CorrectHorse!Battery9", hashed)


def test_wrong_password_fails() -> None:
    hashed = hash_password("CorrectHorse!Battery9")
    assert not verify_password("WrongHorse!Battery9", hashed)


@pytest.mark.parametrize(
    "password",
    ["short", "alllowercase123", "ALLUPPERCASE123", "NoDigitsOrSymbols"],
)
def test_password_policy_rejects_weak(password: str) -> None:
    with pytest.raises(ValueError):
        validate_password_strength(password)


def test_password_policy_accepts_strong() -> None:
    validate_password_strength("CorrectHorse!Battery9")


def test_jwt_roundtrip() -> None:
    token = create_access_token("42", "customer")
    claims = decode_token(token)
    assert claims["sub"] == "42"
    assert claims["role"] == "customer"
    assert claims["type"] == "access"


def test_jwt_tamper_is_rejected() -> None:
    token = create_access_token("42", "customer")
    tampered = token[:-2] + ("aa" if not token.endswith("aa") else "bb")
    with pytest.raises(TokenError):
        decode_token(tampered)


def test_expired_token_is_rejected() -> None:
    token = create_access_token("42", "customer", expires_delta=timedelta(seconds=-5))
    with pytest.raises(TokenError):
        decode_token(token)


def test_refresh_token_is_hashed_with_sha256() -> None:
    raw, hashed = new_refresh_token()
    assert raw != hashed
    assert len(hashed) == 64
    assert hash_refresh_token(raw) == hashed
    assert hash_refresh_token(raw) != hash_refresh_token(raw + "x")
