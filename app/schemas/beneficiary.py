from pydantic import BaseModel, Field


class BeneficiaryCreate(BaseModel):
    account_name: str = Field(min_length=2, max_length=150)
    account_number: str = Field(pattern=r"^\d{10}$")
    bank_name: str = Field(min_length=2, max_length=100)
    bank_code: str = Field(min_length=3, max_length=10)


class BeneficiaryResponse(BaseModel):
    id: int
    account_name: str
    masked_account_number: str
    bank_name: str
    bank_code: str

    class Config:
        from_attributes = True
