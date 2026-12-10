import hashlib
import hmac

from app.db.database import settings


def verify_webhook_signature(
    raw_body: bytes,
    signature: str | None
) -> bool:
    if not signature or not settings.PAYSTACK_SECRET_KEY:
        return False

    expected_signature = hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
        raw_body,
        hashlib.sha512
    ).hexdigest()

    return hmac.compare_digest(expected_signature, signature)
