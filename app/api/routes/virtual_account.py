from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.schemas.virtual_account import VirtualAccountResponse
from app.services.virtual_account_service import (
    create_virtual_account,
    get_virtual_account
)

router = APIRouter(prefix="/virtual-account", tags=["Virtual Account"])


@router.post("/", response_model=VirtualAccountResponse, status_code=201)
def provision_virtual_account(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return create_virtual_account(db, current_user)


@router.get("/", response_model=VirtualAccountResponse)
def retrieve_virtual_account(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    account = get_virtual_account(db, current_user.id)

    if not account:
        raise HTTPException(
            status_code=404,
            detail="Virtual account has not been created."
        )

    return account
