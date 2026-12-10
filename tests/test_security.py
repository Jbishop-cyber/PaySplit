from app.core.security import hash_password, verify_password


def test_password_is_hashed():
    password = "PaySplitTest123!"

    hashed = hash_password(password)

    assert hashed != password


def test_correct_password_is_verified():
    password = "PaySplitTest123!"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_wrong_password_is_rejected():
    password = "PaySplitTest123!"
    hashed = hash_password(password)

    assert verify_password("WrongPassword", hashed) is False
