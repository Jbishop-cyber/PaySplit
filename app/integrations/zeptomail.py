import httpx

from html import escape
from app.db.database import settings


BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def _send_email(email: str, subject: str, text: str, html: str):
    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json",
    }

    payload = {
        "sender": {
            "name": settings.BREVO_SENDER_NAME,
            "email": settings.BREVO_SENDER_EMAIL,
        },
        "to": [{"email": email}],
        "subject": subject,
        "textContent": text,
        "htmlContent": html,
    }

    try:
        response = httpx.post(
            BREVO_API_URL,
            headers=headers,
            json=payload,
            timeout=15,
        )
        response.raise_for_status()

    except httpx.HTTPStatusError as error:
        print(
            f"Brevo API error: "
            f"{error.response.status_code} - "
            f"{error.response.text}"
        )
        raise RuntimeError(
            "Unable to send email through Brevo"
        ) from error

    except httpx.RequestError as error:
        print(f"Brevo connection error: {type(error).__name__}")
        raise RuntimeError(
            "Unable to connect to Brevo"
        ) from error


def send_verification_email(email: str, first_name: str, token: str):
    verification_url = (
        f"{settings.BACKEND_URL.rstrip('/')}"
        f"/auth/verify-email?token={token}"
    )

    safe_name = escape(first_name)
    safe_url = escape(verification_url, quote=True)

    text = (
        f"Hello {first_name}, please verify your PaySplit account: "
        f"{verification_url}"
    )

    html = f"""
    <html>
        <body>
            <h2>Welcome to PaySplit, {safe_name}!</h2>
            <p>Please verify your email address to activate
            your PaySplit account.</p>
            <p>
                <a href="{safe_url}">Verify My Email</a>
            </p>
            <p>This link expires in 30 minutes.</p>
            <p>If you did not create this account,
            you can ignore this email.</p>
        </body>
    </html>
    """

    _send_email(
        email,
        "Verify your PaySplit email address",
        text,
        html,
    )


def send_password_reset_email(email: str, first_name: str, token: str):
    reset_url = (
        f"{settings.BACKEND_URL.rstrip('/')}"
        f"/auth/reset-password?token={token}"
    )

    safe_name = escape(first_name)
    safe_url = escape(reset_url, quote=True)

    text = (
        f"Hello {first_name}, reset your PaySplit password here: "
        f"{reset_url}. This link expires in 30 minutes."
    )

    html = f"""
    <html>
        <body>
            <h2>Password Reset</h2>
            <p>Hello {safe_name},</p>
            <p>Use the link below to reset your PaySplit password.</p>
            <p>
                <a href="{safe_url}">Reset Password</a>
            </p>
            <p>This link expires in 30 minutes.</p>
            <p>If you did not request this, ignore this email.</p>
        </body>
    </html>
    """

    _send_email(
        email,
        "Reset your PaySplit password",
        text,
        html,
    )
