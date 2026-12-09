from decimal import Decimal
from pydantic import BaseModel, Field


class SalaryPaymentCreate(BaseModel):
    amount_naira: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2
    )


class SalaryPaymentResponse(BaseModel):
    reference: str
    authorization_url: str
    amount_naira: Decimal


class SalaryPaymentVerification(BaseModel):
    reference: str
    amount_naira: Decimal
    status: str
