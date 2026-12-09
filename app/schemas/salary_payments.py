from pydantic import BaseModel


class SalaryPaymentResponse(BaseModel):
    id: int
    reference: str
    amount_kobo: int
    status: str

    class Config:
        from_attributes = True
