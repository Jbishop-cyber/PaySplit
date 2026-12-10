import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.user import Users
from app.models.password_reset import PasswordResetToken
from app.core.security import hash_password
from app.integrations.zeptomail import send_password_reset_email


TOKEN_EXPIRY_MINUTES = 30


def create_password_reset_token(db: Session, user: Users):
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

    now = datetime.now(timezone.utc)

    # Invalidate previous unused reset tokens.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None)
    ).update(
        {"used_at": now},
        synchronize_session=False
    )

    reset_token = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=now + timedelta(minutes=TOKEN_EXPIRY_MINUTES)
    )

    db.add(reset_token)
    db.commit()

    try:
        send_password_reset_email(
            email=user.email,
            first_name=user.first_name,
            token=raw_token
        )
    except RuntimeError:
        raise RuntimeError(
            "Password-reset email could not be delivered."
        )


def reset_user_password(db: Session, raw_token: str, new_password: str):
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    now = datetime.now(timezone.utc)

    reset_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > now
    ).with_for_update().first()

    if not reset_token:
        return False

    user = db.query(Users).filter(
        Users.id == reset_token.user_id
    ).with_for_update().first()

    if not user or not user.is_active:
        return False

    user.hashed_password = hash_password(new_password)
    reset_token.used_at = now

    # Invalidate any other outstanding reset tokens for this user.
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.id != reset_token.id,
        PasswordResetToken.used_at.is_(None)
    ).update(
        {"used_at": now},
        synchronize_session=False
    )

    db.commit()
    return True
