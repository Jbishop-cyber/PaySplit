import httpx

from app.db.database import settings

from uuid import uuid4

def initialize_transaction(email, amount_kobo, reference):
    if not settings.HEPAID_SECRET_KEY:
        raise ValueError("HePaid API key is not configured")

    response = httpx.post(
        f"{settings.HEPAID_BASE_URL.rstrip('/')}/transactions",
        headers={
            "Authorization": f"Bearer {settings.HEPAID_SECRET_KEY}",
            "Content-Type": "application/json",
            "Idempotency-Key": f"paysplit-init-{reference}"
        },
        json={
            "reference": reference,
            "amount": amount_kobo,
            "currency": "NGN",
            "customer": {
                "email": email
            },
            "description": "PaySplit salary payment",
            "callbackUrl": f"{settings.BACKEND_URL.rstrip('/')}/salary-payments/callback"
        },
        timeout=30
    )

    response.raise_for_status()
    result = response.json()

    if not result.get("success") or not result.get("data"):
        raise ValueError("HePaid transaction initialization failed")

    data = result["data"]

    return {
        "reference": data["reference"],
        "authorization_url": data["checkoutUrl"]
    }


def verify_transaction(reference):
    if not settings.HEPAID_SECRET_KEY:
        raise ValueError("HePaid API key is not configured")

    response = httpx.post(
        f"{settings.HEPAID_BASE_URL.rstrip('/')}"
        f"/transactions/{reference}/verify",
        headers={
            "Authorization": f"Bearer {settings.HEPAID_SECRET_KEY}",
            "Idempotency-Key": f"paysplit-verify-{uuid4().hex}"
        },
        timeout=30
    )

    response.raise_for_status()
    result = response.json()

    if not result.get("success") or not result.get("data"):
        raise ValueError("HePaid transaction verification failed")

    data = result["data"]

    return {
        "reference": data["reference"],
        "status": (
            "success" if data["status"] == "Succeeded"
            else data["status"]
        ),
        "amount": data["amount"],
        "amount_paid": data["amountPaid"],
        "currency": data["currency"]
    }
