from sqlalchemy.orm import Session

from app.models.beneficiary import Beneficiary
from app.schemas.beneficiary import BeneficiaryCreate


def create_beneficiary(
    db: Session,
    beneficiary_data: BeneficiaryCreate,
    user_id: int
):
    new_beneficiary = Beneficiary(
        account_name=beneficiary_data.account_name,
        account_number=beneficiary_data.account_number,
        bank_name=beneficiary_data.bank_name,
        bank_code=beneficiary_data.bank_code,
        user_id=user_id
    )

    db.add(new_beneficiary)
    db.commit()
    db.refresh(new_beneficiary)

    return new_beneficiary


def get_user_beneficiaries(db: Session, user_id: int):
    return db.query(Beneficiary).filter(
        Beneficiary.user_id == user_id
    ).all()
