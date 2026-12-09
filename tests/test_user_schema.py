from app.schemas.user import UserRegister

user = UserRegister(
    first_name="John",
    last_name="Doe",
    email="john@example.com",
    password="SecurePass123",
    confirm_password="SecurePass123"
)

print(user)
