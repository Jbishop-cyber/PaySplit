from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.schemas.wallet import WalletCreate, WalletResponse
from app.services.wallet_service import (
    create_wallet,
    get_user_wallets,
    get_wallet_by_id,
    delete_wallet
)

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

@router.get("/{wallet_id}", response_model=WalletResponse)
def get_wallet(
    wallet_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    wallet = get_wallet_by_id(db, wallet_id, current_user.id)

    if wallet is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )

    return wallet

@router.delete("/{wallet_id}")
def remove_wallet(
    wallet_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        wallet = delete_wallet(db, wallet_id, current_user.id)

        if wallet is None:
            raise HTTPException(
                status_code=404,
                detail="Wallet not found"
            )

        return {"message": "Wallet deleted successfully"}

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )
