from pydantic import BaseModel, Field
from typing import Literal


class KYCSubmission(BaseModel):
    identity_type: Literal["BVN", "NIN"]
    test_reference: str = Field(
        min_length=11,
        max_length=11,
        pattern=r"^[A-Za-z0-9]{11}$"
    )
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "identity_type": "BVN",
                "test_reference": "12345678901"
            }
        }
    }


class KYCResponse(BaseModel):
    status: str
    message: str
