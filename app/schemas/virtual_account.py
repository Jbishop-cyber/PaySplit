from pydantic import BaseModel
from datetime import datetime


class VirtualAccountResponse(BaseModel):
    account_number: str
    account_name: str
    bank_name: str
    provider: str
    is_demo: bool
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
