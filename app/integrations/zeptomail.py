import smtplib
import ssl

from email.message import EmailMessage
from html import escape

from app.db.database import settings


def send_verification_email(email: str, first_name: str, token: str):
    verification_url = (
        f"{settings.BACKEND_URL.rstrip('/')}"
        f"/auth/verify-email?token={token}"
    )

    message = EmailMessage()

    message["Subject"] = "Verify your PaySplit email address"
    message["From"] = (
        f"{settings.ZEPTOMAIL_SENDER_NAME} "
        f"<{settings.ZEPTOMAIL_SENDER_EMAIL}>"
    )
    message["To"] = email

    message.set_content(
        f"Hello {first_name}, please verify your PaySplit account: "
        f"{verification_url}"
    )

    message.add_alternative(
        f"""
        <html>
            <body>
                <h2>Welcome to PaySplit, {escape(first_name)}!</h2>
                <p>Please verify your email address to activate
                your PaySplit account.</p>
                <p>
                    <a href="{escape(verification_url, quote=True)}">
                        Verify My Email
                    </a>
                </p>
                <p>This link expires in 30 minutes.</p>
                <p>If you did not create this account,
                you can ignore this email.</p>
            </body>
        </html>
        """,
        subtype="html"
    )

    try:
        context = ssl.create_default_context()

        with smtplib.SMTP_SSL(
            settings.ZEPTOMAIL_SMTP_HOST,
            settings.ZEPTOMAIL_SMTP_PORT,
            context=context,
            timeout=15
        ) as server:

            server.login(
                settings.ZEPTOMAIL_SMTP_USERNAME,
                settings.ZEPTOMAIL_SMTP_PASSWORD
            )

            server.send_message(message)

    except (smtplib.SMTPException, OSError) as error:
        raise RuntimeError(
            "Unable to send verification email"
        ) from error

def send_password_reset_email(email: str, first_name: str, token: str):
    reset_url = (
        f"{settings.BACKEND_URL.rstrip('/')}"
        f"/auth/reset-password?token={token}"
    )

    message = EmailMessage()
    message["Subject"] = "Reset your PaySplit password"
    message["From"] = (
        f"{settings.ZEPTOMAIL_SENDER_NAME} "
        f"<{settings.ZEPTOMAIL_SENDER_EMAIL}>"
    )
    message["To"] = email

    message.set_content(
        f"Hello {first_name}, reset your PaySplit password here: "
        f"{reset_url}. This link expires in 30 minutes."
    )

    message.add_alternative(
        f"""
        <html>
            <body>
                <h2>Password Reset</h2>
                <p>Hello {escape(first_name)},</p>
                <p>Use the link below to reset your PaySplit password.</p>
                <p>
                    <a href="{escape(reset_url, quote=True)}">
                        Reset Password
                    </a>
                </p>
                <p>This link expires in 30 minutes.</p>
                <p>If you did not request this, ignore this email.</p>
            </body>
        </html>
        """,
        subtype="html"
    )

    try:
        context = ssl.create_default_context()

        with smtplib.SMTP_SSL(
            settings.ZEPTOMAIL_SMTP_HOST,
            settings.ZEPTOMAIL_SMTP_PORT,
            context=context,
            timeout=15
        ) as server:
            server.login(
                settings.ZEPTOMAIL_SMTP_USERNAME,
                settings.ZEPTOMAIL_SMTP_PASSWORD
            )
            server.send_message(message)

    except (smtplib.SMTPException, OSError) as error:
        raise RuntimeError(
            "Unable to send password-reset email"
        ) from error
