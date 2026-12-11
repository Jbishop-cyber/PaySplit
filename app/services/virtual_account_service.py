import secrets
from sqlalchemy.orm import Session
from app.models.virtual_account import VirtualAccount


def create_virtual_account(db: Session, user):
    existing = db.query(VirtualAccount).filter(
        VirtualAccount.user_id == user.id
    ).first()

    if existing:
        return existing

    account = VirtualAccount(
        user_id=user.id,
        account_number=f"DEMO{secrets.randbelow(10**10):010d}",
        account_name=f"{user.first_name} {user.last_name}",
        bank_name="PaySplit Demo Bank",
        provider="PaySplit Demo Provider",
        is_demo=True
    )

    db.add(account)
    db.commit()
    db.refresh(account)

    return account


def get_virtual_account(db: Session, user_id: int):
    return db.query(VirtualAccount).filter(
        VirtualAccount.user_id == user_id
    ).first()
