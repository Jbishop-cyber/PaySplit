from sqlalchemy.orm import Session
from app.models.wallet import Wallet
from app.schemas.wallet import WalletCreate

from app.models.ledger import LedgerEntry
from app.models.split_rule import SplitRule
from app.models.split_allocation import SplitAllocation

def create_wallet(db: Session, wallet_data: WalletCreate, user_id: int):
    new_wallet = Wallet(
        name=wallet_data.name,
        description=wallet_data.description,
        user_id=user_id
    )

    db.add(new_wallet)
    db.commit()
    db.refresh(new_wallet)

    return new_wallet


def get_user_wallets(db: Session, user_id: int):
    return db.query(Wallet).filter(
        Wallet.user_id == user_id
    ).all()

def get_wallet_by_id(db: Session, wallet_id: int, user_id: int):
    return db.query(Wallet).filter(
        Wallet.id == wallet_id,
        Wallet.user_id == user_id
    ).first()

def delete_wallet(db: Session, wallet_id: int, user_id: int):
    wallet = get_wallet_by_id(db, wallet_id, user_id)

    if wallet is None:
        return None

    has_split_rules = db.query(SplitRule).filter(
        SplitRule.destination_type == "wallet",
        SplitRule.destination_id == wallet_id,
        SplitRule.user_id == user_id
    ).first()

    has_allocations = db.query(SplitAllocation).filter(
        SplitAllocation.destination_type == "wallet",
        SplitAllocation.destination_id == wallet_id
    ).first()

    has_ledger_entries = db.query(LedgerEntry).filter(
        LedgerEntry.account_type == f"wallet:{wallet_id}"
    ).first()

    if has_split_rules or has_allocations or has_ledger_entries:
        raise ValueError(
            "Wallet cannot be deleted because it has financial history or active references."
        )

    db.delete(wallet)
    db.commit()

    return wallet
