import pytest
from pydantic import ValidationError

from app.schemas.user import UserRegister


def test_user_registration_with_valid_data():
    user = UserRegister(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        password="SecurePass123",
        confirm_password="SecurePass123"
    )

    assert user.email == "john@example.com"


def test_user_registration_rejects_mismatched_passwords():
    with pytest.raises(ValidationError):
        UserRegister(
            first_name="John",
            last_name="Doe",
            email="john@example.com",
            password="SecurePass123",
            confirm_password="DifferentPass123"
        )
