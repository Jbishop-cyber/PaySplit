import hashlib
import secrets

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models.user import Users
from app.models.email_verification import EmailVerificationToken
from app.integrations.zeptomail import send_verification_email


TOKEN_EXPIRY_MINUTES = 30


def create_verification_token(db: Session, user: Users):
    # Generate a secure random token.
    raw_token = secrets.token_urlsafe(32)

    # Store only its SHA-256 hash.
    token_hash = hashlib.sha256(
        raw_token.encode()
    ).hexdigest()

    now = datetime.now(timezone.utc)

    # Invalidate previous unused tokens.
    db.query(EmailVerificationToken).filter(
        EmailVerificationToken.user_id == user.id,
        EmailVerificationToken.used_at.is_(None)
    ).update(
        {"used_at": now},
        synchronize_session=False
    )

    verification_token = EmailVerificationToken(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=now + timedelta(
            minutes=TOKEN_EXPIRY_MINUTES
        )
    )

    db.add(verification_token)
    db.commit()

    # Send the raw token to the user, never store it.
    try:
        send_verification_email(
            email=user.email,
            first_name=user.first_name,
            token=raw_token
        )
    except Exception:
        raise RuntimeError(
            "Verification email could not be delivered. "
            "Please request another verification email."
        )


def verify_email_token(db: Session, raw_token: str):
    token_hash = hashlib.sha256(
        raw_token.encode()
    ).hexdigest()

    now = datetime.now(timezone.utc)

    verification_token = db.query(
        EmailVerificationToken
    ).filter(
        EmailVerificationToken.token_hash == token_hash,
        EmailVerificationToken.used_at.is_(None),
        EmailVerificationToken.expires_at > now
    ).with_for_update().first()

    if not verification_token:
        return False

    user = db.query(Users).filter(
        Users.id == verification_token.user_id
    ).with_for_update().first()

    if not user or user.is_email_verified:
        return False

    verification_token.used_at = now
    user.is_email_verified = True

    db.commit()

    return True
