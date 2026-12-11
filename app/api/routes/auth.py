from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse

from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user

from app.schemas.user import (
    UserRegister,
    UserLogin,
    UserUpdate,
    ResendVerificationRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest
)

from app.services.user_service import (
    register_user,
    login_user,
    update_user_profile,
    deactivate_user_account,
    reactivate_user_account
)

from app.services.email_verification_service import (
    create_verification_token,
    verify_email_token
)

from app.services.password_reset_service import (
    create_password_reset_token,
    reset_user_password
)
from app.models.password_reset import PasswordResetToken

from app.models.user import Users
from app.models.email_verification import EmailVerificationToken

from datetime import datetime, timedelta, timezone

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):
    try:
        new_user = register_user(db, user_data)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

    try:
        create_verification_token(db, new_user)
        email_sent = True

    except RuntimeError:
        email_sent = False

    return {
        "message": (
            "Registration successful. Please check your email "
            "to verify your account."
            if email_sent else
            "Account created, but the verification email could not "
            "be sent. Please request another verification email."
        ),
        "user_id": new_user.id,
        "email": new_user.email,
        "email_sent": email_sent
    }


@router.post("/login")
def login(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        result = login_user(
            db,
            user_data.email,
            user_data.password
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(error)
        )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return result


@router.get("/verify-email")
def verify_email(
    token: str,
    db: Session = Depends(get_db)
):
    verified = verify_email_token(db, token)

    if not verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already used verification link"
        )

    return {
        "message": "Email address successfully verified. You can now log in."
    }


@router.post("/resend-verification")
def resend_verification(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.email == request.email
    ).first()

    # Do not reveal whether an email is registered.
    if not user or user.is_email_verified:
        return {
            "message": "If the account exists and requires verification, "
                       "a verification email will be sent."
        }

    # Prevent repeated email requests within 60 seconds.
    cooldown = datetime.now(timezone.utc) - timedelta(seconds=60)

    recent_token = db.query(EmailVerificationToken).filter(
        EmailVerificationToken.user_id == user.id,
        EmailVerificationToken.created_at >= cooldown
    ).first()

    if recent_token:
        return {
            "message": "Please wait before requesting another verification email."
        }

    try:
        create_verification_token(db, user)

    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to send verification email. Please try again later."
        )

    return {
        "message": "If the account exists and requires verification, "
                   "a verification email will be sent."
    }

@router.post("/forgot-password")
def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    user = db.query(Users).filter(
        Users.email == request.email
    ).first()

    # Always return a generic response.
    if not user or not user.is_active:
        return {
            "message": "If the account exists, a password-reset email will be sent."
        }

    # Prevent repeated requests within 60 seconds.
    cooldown = datetime.now(timezone.utc) - timedelta(seconds=60)

    recent_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.created_at >= cooldown
    ).first()

    if recent_token:
        return {
            "message": "If the account exists, a password-reset email will be sent."
        }

    try:
        create_password_reset_token(db, user)
    except RuntimeError:
        # Do not reveal whether the account exists.
        pass

    return {
        "message": "If the account exists, a password-reset email will be sent."
    }

@router.get("/reset-password", response_class=HTMLResponse)
def reset_password_page():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Reset Password | PaySplit</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #f4f6f9;
                display: flex;
                justify-content: center;
                align-items: center;
                min-height: 100vh;
                margin: 0;
            }
            .container {
                background: white;
                padding: 30px;
                border-radius: 12px;
                width: 90%;
                max-width: 400px;
                box-shadow: 0 4px 15px rgba(0,0,0,0.08);
            }
            h2 { text-align: center; }
            input, button {
                width: 100%;
                padding: 12px;
                margin-top: 12px;
                box-sizing: border-box;
                border-radius: 6px;
            }
            input { border: 1px solid #ccc; }
            button {
                background: #2563eb;
                color: white;
                border: none;
                cursor: pointer;
            }
            #message {
                margin-top: 15px;
                text-align: center;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Reset Your Password</h2>
            <p>Enter your new password below.</p>

            <form id="resetForm">
                <input
                    type="password"
                    id="password"
                    placeholder="New password"
                    minlength="6"
                    required
                >

                <input
                    type="password"
                    id="confirmPassword"
                    placeholder="Confirm new password"
                    minlength="6"
                    required
                >

                <button type="submit">Reset Password</button>
            </form>

            <p id="message"></p>
        </div>

        <script>
            const form = document.getElementById("resetForm");
            const message = document.getElementById("message");

            const token = new URLSearchParams(
                window.location.search
            ).get("token");

            form.addEventListener("submit", async (event) => {
                event.preventDefault();

                const password =
                    document.getElementById("password").value;

                const confirmation =
                    document.getElementById("confirmPassword").value;

                if (!token) {
                    message.textContent = "Invalid reset link.";
                    return;
                }

                if (password !== confirmation) {
                    message.textContent = "Passwords do not match.";
                    return;
                }

                try {
                    const response = await fetch(
                        "/auth/reset-password",
                        {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                token: token,
                                new_password: password
                            })
                        }
                    );

                    const result = await response.json();

                    if (response.ok) {
                        message.textContent =
                            "Password reset successfully. You can now log in.";

                        form.reset();
                        form.querySelector("button").disabled = true;
                    } else {
                        message.textContent =
                            result.detail || "Password reset failed.";
                    }

                } catch (error) {
                    message.textContent =
                        "Unable to connect. Please try again.";
                }
            });
        </script>
    </body>
    </html>
    """

@router.post("/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    success = reset_user_password(
        db,
        request.token,
        request.new_password
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already used reset token."
        )

    return {
        "message": "Password successfully reset. You can now log in."
    }

@router.get("/me")
def get_profile(
    current_user: Users = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "first_name": current_user.first_name,
        "last_name": current_user.last_name,
        "email": current_user.email
    }

@router.patch("/me")
def update_profile(
    update_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        updated_user = update_user_profile(
            db,
            current_user,
            update_data
        )

        return {
            "message": "Profile updated successfully",
            "user": {
                "id": updated_user.id,
                "first_name": updated_user.first_name,
                "last_name": updated_user.last_name,
                "email": updated_user.email
            }
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.delete("/me")
def deactivate_account(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        deactivate_user_account(db, current_user)

        return {
            "message": "Account successfully deactivated"
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post("/reactivate")
def reactivate_account(
    user_data: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        reactivate_user_account(
            db,
            user_data.email,
            user_data.password
        )

        return {
            "message": "Account successfully reactivated. Please log in."
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
