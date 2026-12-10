import hashlib
from datetime import datetime, timedelta, timezone

from app.models.user import Users
from app.models.password_reset import PasswordResetToken
from app.services.password_reset_service import reset_user_password
from app.core.security import hash_password, verify_password


def create_test_user(db):
    user = Users(
        first_name="Test",
        last_name="User",
        email="reset@example.com",
        hashed_password=hash_password("OldPassword123"),
        is_email_verified=True,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def test_successful_password_reset(db):
    user = create_test_user(db)

    raw_token = "valid-reset-token"

    token = PasswordResetToken(
        user_id=user.id,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
    )

    db.add(token)
    db.commit()

    result = reset_user_password(
        db, raw_token, "NewPassword123"
    )

    db.refresh(user)

    assert result is True
    assert verify_password("NewPassword123", user.hashed_password)


def test_expired_password_reset_token(db):
    user = create_test_user(db)

    raw_token = "expired-reset-token"

    token = PasswordResetToken(
        user_id=user.id,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=5),
    )

    db.add(token)
    db.commit()

    result = reset_user_password(
        db, raw_token, "NewPassword123"
    )

    assert result is False


def test_reused_password_reset_token(db):
    user = create_test_user(db)

    raw_token = "used-reset-token"
    now = datetime.now(timezone.utc)

    token = PasswordResetToken(
        user_id=user.id,
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
        expires_at=now + timedelta(minutes=30),
        used_at=now,
    )

    db.add(token)
    db.commit()

    result = reset_user_password(
        db, raw_token, "NewPassword123"
    )

    assert result is False


def test_invalid_password_reset_token(db):
    result = reset_user_password(
        db, "invalid-token", "NewPassword123"
    )

    assert result is False
