from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import Users
from app.schemas.user import UserRegister
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)


def register_user(db: Session, user_data: UserRegister):
    existing_user = db.query(Users).filter(
        Users.email == user_data.email
    ).first()

    if existing_user:
        raise ValueError("Email address is already registered")

    new_user = Users(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        is_email_verified=False
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise ValueError("Email address is already registered")

    return new_user


def login_user(db: Session, email: str, password: str):
    user = db.query(Users).filter(
        Users.email == email
    ).first()

    if not user or not verify_password(password, user.hashed_password):
        return None

    if not user.is_email_verified:
        raise ValueError("Please verify your email address before logging in")

    if not user.is_active:
        return None

    access_token = create_access_token(
        data={"sub": str(user.id)}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
