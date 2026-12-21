import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    password_needs_rehash,
    verify_password,
)


def _secret() -> str:
    return get_settings().jwt_secret.get_secret_value()


def _payload(**overrides: object) -> dict[str, object]:
    now = datetime.now(UTC)
    payload: dict[str, object] = {
        "iss": get_settings().jwt_issuer,
        "sub": str(uuid.uuid4()),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    payload.update(overrides)
    return payload


# ---------------- passwords ----------------


def test_password_round_trip() -> None:
    hashed = hash_password("a-good-password")
    assert hashed.startswith("$argon2id$")
    assert verify_password(hashed, "a-good-password")
    assert not verify_password(hashed, "a-bad-password")
    assert not password_needs_rehash(hashed)


def test_same_password_hashes_differently_each_time() -> None:
    assert hash_password("same-password") != hash_password("same-password")


def test_garbage_hash_fails_verification_instead_of_crashing() -> None:
    assert verify_password("not-a-hash", "whatever") is False


# ---------------- access tokens ----------------


def test_access_token_round_trip() -> None:
    user_id = uuid.uuid4()
    token, expires_in = create_access_token(user_id)
    assert expires_in == get_settings().access_token_minutes * 60
    assert decode_access_token(token).user_id == user_id


def test_expired_token_is_reported_as_expired() -> None:
    past = datetime.now(UTC) - timedelta(minutes=5)
    token = jwt.encode(_payload(iat=past, exp=past), _secret(), algorithm="HS256")
    with pytest.raises(TokenError) as error:
        decode_access_token(token)
    assert error.value.code == "token_expired"


def test_token_signed_with_another_secret_is_rejected() -> None:
    token = jwt.encode(_payload(), "x" * 40, algorithm="HS256")
    with pytest.raises(TokenError) as error:
        decode_access_token(token)
    assert error.value.code == "token_invalid"


def test_tampered_payload_is_rejected() -> None:
    first, _ = create_access_token(uuid.uuid4())
    second, _ = create_access_token(uuid.uuid4())
    header, _payload_a, signature = first.split(".")
    forged = ".".join([header, second.split(".")[1], signature])
    with pytest.raises(TokenError):
        decode_access_token(forged)


def test_unsigned_token_is_rejected() -> None:
    token = jwt.encode(_payload(), "", algorithm="none")
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_token_of_the_wrong_type_is_rejected() -> None:
    token = jwt.encode(_payload(type="refresh"), _secret(), algorithm="HS256")
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_token_without_expiry_is_rejected() -> None:
    payload = _payload()
    del payload["exp"]
    token = jwt.encode(payload, _secret(), algorithm="HS256")
    with pytest.raises(TokenError):
        decode_access_token(token)


def test_garbage_is_rejected() -> None:
    with pytest.raises(TokenError):
        decode_access_token("definitely.not.ajwt")


# ---------------- refresh tokens ----------------


def test_refresh_tokens_are_unique_and_hash_stably() -> None:
    first, second = new_refresh_token(), new_refresh_token()
    assert first != second
    assert len(first) >= 40
    assert hash_refresh_token(first) == hash_refresh_token(first)
    assert hash_refresh_token(first) != hash_refresh_token(second)
    assert len(hash_refresh_token(first)) == 64


# ---------------- settings ----------------


def test_short_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least 32"):
        Settings(_env_file=None, db_password="x", jwt_secret="short")


def test_placeholder_jwt_secret_is_rejected_in_production() -> None:
    with pytest.raises(ValidationError, match="placeholder"):
        Settings(
            _env_file=None,
            app_env="production",
            db_password="x",
            jwt_secret="replace-with-a-long-random-string-for-local-only-use",
        )
