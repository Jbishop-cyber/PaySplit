from uuid import uuid4
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.salary_payment import SalaryPayment
from app.models.ledger import LedgerTransaction, LedgerEntry
from app.integrations.paystack import (
    initialize_transaction,
    verify_transaction
)


def initialize_salary_payment(db: Session, user, amount_kobo: int):
    if amount_kobo <= 0:
        raise ValueError("Invalid payment amount")

    reference = f"PS-{uuid4().hex}"

    result = initialize_transaction(
        email=user.email,
        amount_kobo=amount_kobo,
        reference=reference
    )

    payment = SalaryPayment(
        user_id=user.id,
        reference=reference,
        provider_reference=result["reference"],
        amount_kobo=amount_kobo,
        status="pending"
    )

    db.add(payment)
    db.commit()

    return payment, result


def record_salary_payment_confirmation(
    db: Session,
    payment: SalaryPayment,
    commit: bool = True
):
    if payment.status == "confirmed":
        return payment

    if payment.status not in ("pending", "failed"):
        raise ValueError("Payment cannot be confirmed")

    payment.status = "confirmed"
    payment.confirmed_at = datetime.now(timezone.utc)

    transaction = LedgerTransaction(
        reference=f"SALARY-{payment.reference}",
        user_id=payment.user_id,
        transaction_type="salary_receipt",
        status="successful",
        description="Confirmed salary payment"
    )

    db.add(transaction)
    db.flush()

    db.add_all([
        LedgerEntry(
            transaction_id=transaction.id,
            account_type="payment_clearing",
            entry_type="debit",
            amount_kobo=payment.amount_kobo
        ),
        LedgerEntry(
            transaction_id=transaction.id,
            account_type=f"salary:{payment.user_id}",
            entry_type="credit",
            amount_kobo=payment.amount_kobo
        )
    ])

    if commit:
        db.commit()
        db.refresh(payment)

    return payment


def verify_salary_payment(
    db: Session,
    user_id: int,
    reference: str,
    commit: bool = True
):
    payment = db.query(SalaryPayment).filter(
        SalaryPayment.reference == reference,
        SalaryPayment.user_id == user_id
    ).with_for_update().first()

    if not payment:
        raise ValueError("Payment not found")

    if payment.status == "confirmed":
        return payment

    if payment.status not in ("pending", "failed"):
        raise ValueError("Payment cannot be verified")

    result = verify_transaction(reference)

    if (
        result.get("status") != "success"
        or result.get("reference") != reference
        or result.get("amount") != payment.amount_kobo
        or result.get("currency") != "NGN"
        # or result.get("amount_paid") != payment.amount_kobo
    ):
        raise ValueError("Payment verification failed")

    return record_salary_payment_confirmation(
    db, payment, commit=commit
)
