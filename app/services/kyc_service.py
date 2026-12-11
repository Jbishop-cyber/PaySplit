from sqlalchemy.orm import Session
from app.models.user import Users


def verify_kyc(
    db: Session,
    user: Users,
    identity_type: str,
    test_reference: str
):
    # Simulated provider response.
    if test_reference.isdigit():
        user.kyc_status = "verified"
        message = "Simulated identity verification successful."

    elif test_reference.isalpha():
        user.kyc_status = "rejected"
        message = "Simulated identity verification rejected."

    else:
        user.kyc_status = "pending"
        message = "Identity verification is pending."

    db.commit()
    db.refresh(user)

    return {
        "status": user.kyc_status,
        "message": message,
        "identity_type": identity_type,
        "simulation": True
    }
