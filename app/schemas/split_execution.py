from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class SplitExecutionResponse(BaseModel):
    id: int
    salary_payment_id: int
    payment_reference: str
    payment_amount_naira: Decimal
    status: str
    total_allocated_naira: Decimal
    remaining_balance_naira: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
