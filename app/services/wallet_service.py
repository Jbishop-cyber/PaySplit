from sqlalchemy.orm import Session
from app.models.wallet import Wallet
from app.schemas.wallet import WalletCreate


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
