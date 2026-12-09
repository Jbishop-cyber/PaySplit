from pydantic import BaseModel, Field


class WalletCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None


class WalletResponse(BaseModel):
    id: int
    name: str
    description: str | None
    currency: str

    class Config:
        from_attributes = True
