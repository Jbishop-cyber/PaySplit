from app.models.ledger import LedgerTransaction, LedgerEntry
from app.services.ledger_service import check_ledger_consistency


def create_transaction(db, reference, entries):
    transaction = LedgerTransaction(
        reference=reference,
        user_id=1,
        transaction_type="test",
        status="successful"
    )

    db.add(transaction)
    db.flush()

    for entry_type, amount in entries:
        db.add(LedgerEntry(
            transaction_id=transaction.id,
            account_type="test_account",
            entry_type=entry_type,
            amount_kobo=amount
        ))

    db.flush()
    return transaction


def test_balanced_transaction(db):
    create_transaction(
        db,
        "TEST-BALANCED",
        [("debit", 10000), ("credit", 10000)]
    )

    result = check_ledger_consistency(db, 1)

    assert result["inconsistent_transactions"] == 0


def test_unbalanced_transaction(db):
    create_transaction(
        db,
        "TEST-UNBALANCED",
        [("debit", 10000), ("credit", 5000)]
    )

    result = check_ledger_consistency(db, 1)

    assert result["inconsistent_transactions"] == 1


def test_missing_credit_entry(db):
    create_transaction(
        db,
        "TEST-MISSING",
        [("debit", 10000)]
    )

    result = check_ledger_consistency(db, 1)

    assert result["inconsistent_transactions"] == 1
