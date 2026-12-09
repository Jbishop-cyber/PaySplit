from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.schemas.wallet import WalletCreate, WalletResponse
from app.services.wallet_service import create_wallet, get_user_wallets

router = APIRouter(
    prefix="/wallets",
    tags=["Wallets"]
)


@router.post("/", response_model=WalletResponse, status_code=status.HTTP_201_CREATED)
def create_new_wallet(
    wallet_data: WalletCreate,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return create_wallet(db, wallet_data, current_user.id)


@router.get("/", response_model=list[WalletResponse])
def list_wallets(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return get_user_wallets(db, current_user.id)
