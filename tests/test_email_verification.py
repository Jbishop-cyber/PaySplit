import hashlib
from datetime import datetime, timedelta, timezone

import pytest

from app.models.user import Users
from app.models.email_verification import EmailVerificationToken
from app.services.email_verification_service import (
    create_verification_token,
    verify_email_token,
)
from app.services.user_service import login_user
from app.core.security import hash_password


def create_test_user(db, verified=False):
    user = Users(
        first_name="Test",
        last_name="User",
        email="test@example.com",
        hashed_password=hash_password("TestPassword123"),
        is_email_verified=verified,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def test_successful_email_verification(db, monkeypatch):
    user = create_test_user(db)

    captured = {}

    def mock_send_email(email, first_name, token):
        captured["token"] = token

    monkeypatch.setattr(
        "app.services.email_verification_service.send_verification_email",
        mock_send_email,
    )

    create_verification_token(db, user)

    result = verify_email_token(db, captured["token"])

    db.refresh(user)

    assert result is True
    assert user.is_email_verified is True


def test_invalid_verification_token(db):
    result = verify_email_token(db, "invalid-token")

    assert result is False


def test_expired_verification_token(db):
    user = create_test_user(db)

    raw_token = "expired-test-token"
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    expired_token = EmailVerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
    )

    db.add(expired_token)
    db.commit()

    result = verify_email_token(db, raw_token)

    assert result is False


def test_used_verification_token(db):
    user = create_test_user(db)

    raw_token = "used-test-token"
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    now = datetime.now(timezone.utc)

    used_token = EmailVerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=now + timedelta(minutes=30),
        used_at=now,
    )

    db.add(used_token)
    db.commit()

    result = verify_email_token(db, raw_token)

    assert result is False


def test_unverified_user_cannot_login(db):
    user = create_test_user(db)

    with pytest.raises(ValueError, match="verify your email"):
        login_user(db, user.email, "TestPassword123")


def test_verified_user_can_login(db, monkeypatch):
    user = create_test_user(db, verified=True)

    monkeypatch.setattr(
        "app.services.user_service.create_access_token",
        lambda data: "test-access-token",
    )

    result = login_user(db, user.email, "TestPassword123")

    assert result == {
        "access_token": "test-access-token",
        "token_type": "bearer",
    }
