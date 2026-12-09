import httpx

from app.db.database import settings

BASE_URL = "https://api.paystack.co"


def initialize_transaction(email, amount_kobo, reference):
    if not settings.PAYSTACK_SECRET_KEY:
        raise ValueError("Paystack API key is not configured")

    response = httpx.post(
        f"{BASE_URL}/transaction/initialize",
        headers={
            "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "email": email,
            "amount": amount_kobo,
            "currency": "NGN",
            "reference": reference
        },
        timeout=30
    )

    response.raise_for_status()
    result = response.json()

    if not result.get("status"):
        raise ValueError("Paystack transaction initialization failed")

    return result["data"]


def verify_transaction(reference):
    if not settings.PAYSTACK_SECRET_KEY:
        raise ValueError("Paystack API key is not configured")

    response = httpx.get(
        f"{BASE_URL}/transaction/verify/{reference}",
        headers={
            "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"
        },
        timeout=30
    )

    response.raise_for_status()
    result = response.json()

    if not result.get("status"):
        raise ValueError("Paystack verification failed")

    return result["data"]
