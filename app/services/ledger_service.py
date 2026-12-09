from sqlalchemy.orm import Session
from sqlalchemy import func, case
from app.models.ledger import LedgerTransaction, LedgerEntry


def create_ledger_transaction(
    db: Session,
    user_id: int,
    reference: str,
    transaction_type: str,
    description: str,
    debit_account: str,
    credit_account: str,
    amount_kobo: int
):
    if amount_kobo <= 0:
        raise ValueError("Transaction amount must be positive")

    existing = db.query(LedgerTransaction).filter(
        LedgerTransaction.reference == reference
    ).first()

    if existing:
        raise ValueError("Duplicate transaction reference")

    try:
        transaction = LedgerTransaction(
            reference=reference,
            user_id=user_id,
            transaction_type=transaction_type,
            status="successful",
            description=description
        )

        db.add(transaction)
        db.flush()

        entries = [
            LedgerEntry(
                transaction_id=transaction.id,
                account_type=debit_account,
                entry_type="debit",
                amount_kobo=amount_kobo
            ),
            LedgerEntry(
                transaction_id=transaction.id,
                account_type=credit_account,
                entry_type="credit",
                amount_kobo=amount_kobo
            )
        ]

        db.add_all(entries)
        db.commit()
        db.refresh(transaction)

        return transaction

    except Exception:
        db.rollback()
        raise

def get_account_balance(
    db: Session,
    user_id: int,
    account_type: str
):
    result = db.query(
    func.coalesce(
        func.sum(
            LedgerEntry.amount_kobo * case(
                (LedgerEntry.entry_type == "credit", 1),
                else_=-1
            )
        ),
        0
    )
    ).join(
        LedgerTransaction,
        LedgerEntry.transaction_id == LedgerTransaction.id
    ).filter(
        LedgerTransaction.user_id == user_id,
        LedgerTransaction.status == "successful",
        LedgerEntry.account_type == account_type
    ).scalar()

    return result
