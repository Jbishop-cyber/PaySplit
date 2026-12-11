from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.user import Users
from app.schemas.user import UserRegister
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.schemas.user import UserUpdate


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

def update_user_profile(
    db: Session,
    user: Users,
    update_data: UserUpdate
):
    updates = update_data.model_dump(exclude_unset=True)

    if not updates:
        raise ValueError("No update fields provided")

    for field, value in updates.items():
        if value is not None:
            value = value.strip()

            if not value:
                raise ValueError(f"{field} cannot be empty")

            setattr(user, field, value)

    db.commit()

    updated_user = db.query(Users).filter(
        Users.id == user.id
    ).first()

    return updated_user

def deactivate_user_account(db: Session, user: Users):
    if not user.is_active:
        raise ValueError("Account is already deactivated")

    user.is_active = False

    db.commit()
    db.refresh(user)

    return user

def reactivate_user_account(db: Session, email: str, password: str):
    user = db.query(Users).filter(
        Users.email == email
    ).first()

    if not user or not verify_password(password, user.hashed_password):
        raise ValueError("Invalid credentials or account cannot be reactivated")

    if not user.is_email_verified:
        raise ValueError("Please verify your email address first")

    if user.is_active:
        raise ValueError("Account is already active")

    user.is_active = True

    db.commit()
    db.refresh(user)

    return user
