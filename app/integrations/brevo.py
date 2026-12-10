import httpx
from html import escape

from app.db.database import settings


BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_verification_email(email: str, first_name: str, token: str):
    verification_url = (
        f"{settings.BACKEND_URL.rstrip('/')}"
        f"/auth/verify-email?token={token}"
    )

    payload = {
        "sender": {
            "name": settings.BREVO_SENDER_NAME,
            "email": settings.BREVO_SENDER_EMAIL
        },
        "to": [
            {
                "email": email,
                "name": first_name
            }
        ],
        "subject": "Verify your PaySplit email address",
        "htmlContent": f"""
            <html>
                <body>
                    <h2>Welcome to PaySplit, {escape(first_name)}!</h2>

                    <p>Please verify your email address to activate
                    your PaySplit account.</p>

                    <p>
                        <a href="{verification_url}">
                            Verify My Email
                        </a>
                    </p>

                    <p>This link expires in 30 minutes.</p>

                    <p>If you did not create this account,
                    you can ignore this email.</p>
                </body>
            </html>
        """
    }

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json"
    }

    try:
        response = httpx.post(
            BREVO_API_URL,
            json=payload,
            headers=headers,
            timeout=15.0
        )
        response.raise_for_status()

    except httpx.HTTPError as error:
        raise RuntimeError(
            "Unable to send verification email"
        ) from error
