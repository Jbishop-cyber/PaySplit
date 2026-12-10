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

def check_ledger_consistency(db: Session, user_id: int):
    transactions = db.query(LedgerTransaction).filter(
        LedgerTransaction.status == "successful",
        LedgerTransaction.user_id == user_id
    ).all()

    issues = []

    for transaction in transactions:
        entries = db.query(LedgerEntry).filter(
            LedgerEntry.transaction_id == transaction.id
        ).all()

        debits = [
            entry.amount_kobo
            for entry in entries
            if entry.entry_type == "debit"
        ]

        credits = [
            entry.amount_kobo
            for entry in entries
            if entry.entry_type == "credit"
        ]

        debit_total = sum(debits)
        credit_total = sum(credits)

        if (
            not debits
            or not credits
            or debit_total != credit_total
            or any(entry.entry_type not in ("debit", "credit") for entry in entries)
            or any(entry.amount_kobo <= 0 for entry in entries)
        ):
            issues.append({
                "reference": transaction.reference,
                "debit_total_kobo": debit_total,
                "credit_total_kobo": credit_total,
                "issue": "Unbalanced or invalid ledger entries"
            })

    return {
        "transactions_checked": len(transactions),
        "inconsistent_transactions": len(issues),
        "issues": issues
    }
