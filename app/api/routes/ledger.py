from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.models.ledger import LedgerTransaction, LedgerEntry
from app. services.ledger_service import check_ledger_consistency

router = APIRouter(
    prefix="/ledger",
    tags=["Ledger"]
)


@router.get("/transactions/{reference}")
def get_transaction_detail(
    reference: str,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    transaction = db.query(LedgerTransaction).filter(
        LedgerTransaction.reference == reference,
        LedgerTransaction.user_id == current_user.id
    ).first()

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    entries = db.query(LedgerEntry).filter(
        LedgerEntry.transaction_id == transaction.id
    ).order_by(LedgerEntry.id).all()

    return {
        "id": transaction.id,
        "reference": transaction.reference,
        "transaction_type": transaction.transaction_type,
        "status": transaction.status,
        "description": transaction.description,
        "created_at": transaction.created_at,
        "entries": [
            {
                "account_type": entry.account_type,
                "entry_type": entry.entry_type,
                "amount_kobo": entry.amount_kobo,
                "amount_naira": (
                    Decimal(entry.amount_kobo) / 100
                )
            }
            for entry in entries
        ]
    }

@router.get("/consistency")
def verify_ledger(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return check_ledger_consistency(db, current_user.id)
