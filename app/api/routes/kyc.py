from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.schemas.kyc import KYCSubmission
from app.services.kyc_service import verify_kyc

router = APIRouter(prefix="/kyc", tags=["KYC"])


@router.post("/submit")
def submit_kyc(
    data: KYCSubmission,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return verify_kyc(
        db,
        current_user,
        data.identity_type,
        data.test_reference
    )


@router.get("/status")
def get_kyc_status(
    current_user: Users = Depends(get_current_user)
):
    return {
        "status": current_user.kyc_status,
        "simulation": True
    }
