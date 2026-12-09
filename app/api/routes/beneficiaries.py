from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.schemas.beneficiary import BeneficiaryCreate
from app.services.beneficiary_service import (
    create_beneficiary,
    get_user_beneficiaries
)

router = APIRouter(
    prefix="/beneficiaries",
    tags=["Beneficiaries"]
)


def mask_account_number(account_number: str) -> str:
    return "*" * 6 + account_number[-4:]


@router.post("/", status_code=status.HTTP_201_CREATED)
def add_beneficiary(
    beneficiary_data: BeneficiaryCreate,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    beneficiary = create_beneficiary(
        db, beneficiary_data, current_user.id
    )

    return {
        "id": beneficiary.id,
        "account_name": beneficiary.account_name,
        "masked_account_number": mask_account_number(
            beneficiary.account_number
        ),
        "bank_name": beneficiary.bank_name,
        "bank_code": beneficiary.bank_code
    }


@router.get("/")
def list_beneficiaries(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    beneficiaries = get_user_beneficiaries(db, current_user.id)

    return [
        {
            "id": item.id,
            "account_name": item.account_name,
            "masked_account_number": mask_account_number(
                item.account_number
            ),
            "bank_name": item.bank_name,
            "bank_code": item.bank_code
        }
        for item in beneficiaries
    ]
