from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.schemas.user import (
    UserRegister,
    UserLogin,
    ResendVerificationRequest
)

from app.services.user_service import register_user, login_user

from app.services.email_verification_service import (
    create_verification_token,
    verify_email_token
)

from app.api.deps import get_current_user
from app.models.user import Users
from app.models.email_verification import EmailVerificationToken

from datetime import datetime, timedelta, timezone


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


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
