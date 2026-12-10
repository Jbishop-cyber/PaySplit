import pytest

from app.models.user import Users
from app.models.wallet import Wallet
from app.models.beneficiary import Beneficiary

from app.schemas.split_rule import (
    SplitRuleCreate,
    SplitRuleReplace
)

from app.services.split_rule_service import (
    create_split_rule,
    replace_split_rule
)


def create_test_user(db):
    user = Users(
        first_name="Test",
        last_name="User",
        email="rules@example.com",
        hashed_password="test-password",
        is_active=True,
        is_email_verified=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def create_test_wallet(db, user_id, name="Savings"):
    wallet = Wallet(
        name=name,
        description="Test wallet",
        currency="NGN",
        user_id=user_id
    )

    db.add(wallet)
    db.commit()
    db.refresh(wallet)

    return wallet


def create_test_beneficiary(db, user_id):
    beneficiary = Beneficiary(
        account_name="Test Beneficiary",
        account_number="0123456789",
        bank_name="Test Bank",
        bank_code="001",
        user_id=user_id
    )

    db.add(beneficiary)
    db.commit()
    db.refresh(beneficiary)

    return beneficiary


def make_rule(destination_type, destination_id):
    return SplitRuleCreate(
        destination_type=destination_type,
        destination_id=destination_id,
        allocation_type="fixed",
        allocation_value=5000,
        priority=1,
        is_enabled=True
    )


def test_duplicate_wallet_rule_rejected(db):
    user = create_test_user(db)
    wallet = create_test_wallet(db, user.id)

    rule = make_rule("wallet", wallet.id)

    create_split_rule(db, rule, user.id)

    with pytest.raises(ValueError, match="already exists"):
        create_split_rule(db, rule, user.id)


def test_duplicate_beneficiary_rule_rejected(db):
    user = create_test_user(db)
    beneficiary = create_test_beneficiary(db, user.id)

    rule = make_rule("beneficiary", beneficiary.id)

    create_split_rule(db, rule, user.id)

    with pytest.raises(ValueError, match="already exists"):
        create_split_rule(db, rule, user.id)


def test_different_destinations_can_have_separate_rules(db):
    user = create_test_user(db)

    wallet = create_test_wallet(db, user.id)
    beneficiary = create_test_beneficiary(db, user.id)

    wallet_rule = create_split_rule(
        db,
        make_rule("wallet", wallet.id),
        user.id
    )

    beneficiary_rule = create_split_rule(
        db,
        make_rule("beneficiary", beneficiary.id),
        user.id
    )

    assert wallet_rule.id != beneficiary_rule.id


def test_replacing_rule_with_existing_destination_rejected(db):
    user = create_test_user(db)

    wallet_one = create_test_wallet(db, user.id, "Savings")
    wallet_two = create_test_wallet(db, user.id, "Emergency")

    create_split_rule(
        db,
        make_rule("wallet", wallet_one.id),
        user.id
    )

    second_rule = create_split_rule(
        db,
        make_rule("wallet", wallet_two.id),
        user.id
    )

    replacement = SplitRuleReplace(
        destination_type="wallet",
        destination_id=wallet_one.id,
        allocation_type="fixed",
        allocation_value=10000,
        priority=2,
        is_enabled=True
    )

    with pytest.raises(ValueError, match="already exists"):
        replace_split_rule(
            db,
            second_rule.id,
            user.id,
            replacement
        )


def test_replacing_rule_with_available_destination_succeeds(db):
    user = create_test_user(db)

    wallet_one = create_test_wallet(db, user.id, "Savings")
    wallet_two = create_test_wallet(db, user.id, "Emergency")

    rule = create_split_rule(
        db,
        make_rule("wallet", wallet_one.id),
        user.id
    )

    replacement = SplitRuleReplace(
        destination_type="wallet",
        destination_id=wallet_two.id,
        allocation_type="percentage",
        allocation_value=20,
        priority=2,
        is_enabled=True
    )

    updated_rule = replace_split_rule(
        db,
        rule.id,
        user.id,
        replacement
    )

    assert updated_rule.destination_id == wallet_two.id
    assert updated_rule.destination_type == "wallet"
    assert updated_rule.allocation_type == "percentage"
