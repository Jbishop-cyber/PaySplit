from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users
from app.services.split_execution_service import (
    execute_salary_split,
    get_user_split_executions
)

from app.schemas.split_execution import SplitExecutionResponse

router = APIRouter(
    prefix="/split-executions",
    tags=["Split Executions"]
)

@router.get("/", response_model=list[SplitExecutionResponse])
def get_split_execution_history(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return get_user_split_executions(db, current_user.id)

@router.post("/{payment_reference}/execute")
def execute_split(
    payment_reference: str,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        execution = execute_salary_split(
            db,
            current_user.id,
            payment_reference
        )

        return {
            "execution_id": execution.id,
            "status": execution.status,
            "total_allocated_naira": (
                Decimal(execution.total_allocated_kobo) / 100
            ),
            "remaining_balance_naira": (
                Decimal(execution.remaining_balance_kobo) / 100
            )
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
