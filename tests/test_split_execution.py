import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import Base
from app.models.user import Users
from app.models.wallet import Wallet
from app.models.salary_payment import SalaryPayment
from app.models.split_rule import SplitRule
from app.models.split_execution import SplitExecution
from app.models.split_allocation import SplitAllocation
from app.models.ledger import LedgerTransaction, LedgerEntry

from app.services.split_execution_service import execute_salary_split


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    session = TestingSession()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def payment_setup(db):
    user = Users(
        first_name="Test",
        last_name="User",
        email="test@example.com",
        hashed_password="test_hash"
    )

    db.add(user)
    db.flush()

    wallet1 = Wallet(
        name="Savings",
        user_id=user.id
    )

    wallet2 = Wallet(
        name="Emergency",
        user_id=user.id
    )

    db.add_all([wallet1, wallet2])
    db.flush()

    payment = SalaryPayment(
        user_id=user.id,
        reference="TEST-PAYMENT-001",
        amount_kobo=10000,
        status="confirmed"
    )

    db.add(payment)
    db.commit()

    return user, wallet1, wallet2, payment


def test_complete_salary_split(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add_all([
        SplitRule(
            user_id=user.id,
            destination_type="wallet",
            destination_id=wallet1.id,
            allocation_type="fixed",
            allocation_value=6000,
            priority=1,
            is_enabled=True
        ),
        SplitRule(
            user_id=user.id,
            destination_type="wallet",
            destination_id=wallet2.id,
            allocation_type="percentage",
            allocation_value=20,
            priority=2,
            is_enabled=True
        )
    ])

    db.commit()

    execution = execute_salary_split(
        db, user.id, payment.reference
    )

    assert execution.status == "completed"
    assert execution.total_allocated_kobo == 8000
    assert execution.remaining_balance_kobo == 2000

    allocations = db.query(SplitAllocation).filter(
        SplitAllocation.execution_id == execution.id
    ).all()

    assert len(allocations) == 2
    assert all(a.status == "successful" for a in allocations)


def test_insufficient_and_unsupported_allocations(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add_all([
        SplitRule(
            user_id=user.id,
            destination_type="wallet",
            destination_id=wallet1.id,
            allocation_type="fixed",
            allocation_value=6000,
            priority=1,
            is_enabled=True
        ),
        SplitRule(
            user_id=user.id,
            destination_type="wallet",
            destination_id=wallet2.id,
            allocation_type="fixed",
            allocation_value=5000,
            priority=2,
            is_enabled=True
        ),
        SplitRule(
            user_id=user.id,
            destination_type="beneficiary",
            destination_id=1,
            allocation_type="fixed",
            allocation_value=1000,
            priority=3,
            is_enabled=True
        )
    ])

    db.commit()

    execution = execute_salary_split(
        db, user.id, payment.reference
    )

    assert execution.total_allocated_kobo == 6000
    assert execution.remaining_balance_kobo == 4000

    allocations = db.query(SplitAllocation).filter(
        SplitAllocation.execution_id == execution.id
    ).all()

    assert len(allocations) == 3

    statuses = {a.status for a in allocations}

    assert "successful" in statuses
    assert "skipped" in statuses


def test_missing_wallet_does_not_consume_salary(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add_all([
        SplitRule(
            user_id=user.id,
            destination_type="wallet",
            destination_id=9999,
            allocation_type="fixed",
            allocation_value=6000,
            priority=1,
            is_enabled=True
        ),
        SplitRule(
            user_id=user.id,
            destination_type="wallet",
            destination_id=wallet1.id,
            allocation_type="fixed",
            allocation_value=3000,
            priority=2,
            is_enabled=True
        )
    ])

    db.commit()

    execution = execute_salary_split(
        db, user.id, payment.reference
    )

    assert execution.total_allocated_kobo == 3000
    assert execution.remaining_balance_kobo == 7000


def test_execution_is_idempotent(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add(SplitRule(
        user_id=user.id,
        destination_type="wallet",
        destination_id=wallet1.id,
        allocation_type="fixed",
        allocation_value=5000,
        priority=1,
        is_enabled=True
    ))

    db.commit()

    first = execute_salary_split(
        db, user.id, payment.reference
    )

    second = execute_salary_split(
        db, user.id, payment.reference
    )

    assert first.id == second.id

    assert db.query(SplitExecution).count() == 1
    assert db.query(LedgerTransaction).count() == 1
    assert db.query(LedgerEntry).count() == 2


def test_unconfirmed_payment_cannot_be_split(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    payment.status = "pending"
    db.commit()

    with pytest.raises(ValueError, match="not confirmed"):
        execute_salary_split(
            db, user.id, payment.reference
        )

    assert db.query(SplitExecution).count() == 0


def test_ledger_entries_are_balanced(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add(SplitRule(
        user_id=user.id,
        destination_type="wallet",
        destination_id=wallet1.id,
        allocation_type="fixed",
        allocation_value=4000,
        priority=1,
        is_enabled=True
    ))

    db.commit()

    execute_salary_split(db, user.id, payment.reference)

    entries = db.query(LedgerEntry).all()

    debits = sum(
        entry.amount_kobo
        for entry in entries
        if entry.entry_type == "debit"
    )

    credits = sum(
        entry.amount_kobo
        for entry in entries
        if entry.entry_type == "credit"
    )

    assert debits == credits == 4000

def test_disabled_rule_is_not_executed(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add(SplitRule(
        user_id=user.id,
        destination_type="wallet",
        destination_id=wallet1.id,
        allocation_type="fixed",
        allocation_value=5000,
        priority=1,
        is_enabled=False
    ))

    db.commit()

    execution = execute_salary_split(
        db, user.id, payment.reference
    )

    assert execution.status == "completed"
    assert execution.total_allocated_kobo == 0
    assert execution.remaining_balance_kobo == 10000

    allocations = db.query(SplitAllocation).filter(
        SplitAllocation.execution_id == execution.id
    ).all()

    assert len(allocations) == 0
    assert db.query(LedgerTransaction).count() == 0

def test_unallocated_salary_remains_in_salary_account(db, payment_setup):
    user, wallet1, wallet2, payment = payment_setup

    db.add(SplitRule(
        user_id=user.id,
        destination_type="wallet",
        destination_id=wallet1.id,
        allocation_type="fixed",
        allocation_value=4000,
        priority=1,
        is_enabled=True
    ))

    db.commit()

    execution = execute_salary_split(
        db, user.id, payment.reference
    )

    assert execution.total_allocated_kobo == 4000
    assert execution.remaining_balance_kobo == 6000

    entries = db.query(LedgerEntry).all()

    total_debits = sum(
        entry.amount_kobo
        for entry in entries
        if entry.entry_type == "debit"
    )

    total_credits = sum(
        entry.amount_kobo
        for entry in entries
        if entry.entry_type == "credit"
    )

    assert total_debits == 4000
    assert total_credits == 4000
