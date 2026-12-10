from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.schemas.salary_payment import (
    SalaryPaymentCreate,
    SalaryPaymentVerification
)
from app.services.salary_payment_service import (
    initialize_salary_payment,
    verify_salary_payment
)

from app.models.salary_payment import SalaryPayment
from app.services.split_execution_service import execute_salary_split

router = APIRouter(
    prefix="/salary-payments",
    tags=["Salary Payments"]
)


@router.post("/initialize")
def initialize_payment(
    data: SalaryPaymentCreate,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    amount_kobo = int(data.amount_naira * 100)

    try:
        payment, result = initialize_salary_payment(
            db, current_user, amount_kobo
        )

        return {
            "reference": payment.reference,
            "amount_naira": data.amount_naira,
            "authorization_url": result["authorization_url"]
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/{reference}/verify",
             response_model=SalaryPaymentVerification)
def verify_payment(
    reference: str,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        payment = verify_salary_payment(
            db, current_user.id, reference
        )

        return {
            "reference": payment.reference,
            "amount_naira": Decimal(payment.amount_kobo) / 100,
            "status": payment.status
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

@router.get("/callback")
def payment_callback(
    reference: str,
    db: Session = Depends(get_db)
):
    payment = db.query(SalaryPayment).filter(
        SalaryPayment.reference == reference
    ).first()

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Payment not found"
        )

    try:
        # Verify payment directly with HePaid.
        verified_payment = verify_salary_payment(
            db,
            payment.user_id,
            reference,
            commit=False
        )

        # Execute the salary split.
        execution = execute_salary_split(
            db,
            payment.user_id,
            reference,
            commit=False
        )

        # Commit both operations together.
        db.commit()
        db.refresh(verified_payment)

        return {
            "message": "Payment verified and salary split completed",
            "reference": reference,
            "payment_status": verified_payment.status,
            "split_status": execution.status
        }

    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail="Payment processing failed. Please try verification again."
        )
