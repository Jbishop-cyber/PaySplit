from pydantic import BaseModel, Field, model_validator


class SplitRuleCreate(BaseModel):
    destination_type: str
    destination_id: int = Field(gt=0)

    allocation_type: str
    allocation_value: int = Field(gt=0)

    priority: int = Field(default=1, ge=1, le=10)
    is_enabled: bool = True

    @model_validator(mode="after")
    def validate_rule(self):
        if self.destination_type not in ["wallet", "beneficiary"]:
            raise ValueError("Destination must be wallet or beneficiary")

        if self.allocation_type not in ["fixed", "percentage"]:
            raise ValueError("Allocation must be fixed or percentage")

        if self.allocation_type == "percentage" and self.allocation_value > 100:
            raise ValueError("Percentage cannot exceed 100")

        return self

class SplitRuleUpdate(BaseModel):
    is_enabled: bool | None = None
    priority: int | None = Field(default=None, ge=1, le=10)

class SplitRuleResponse(BaseModel):
    id: int
    destination_type: str
    destination_id: int
    allocation_type: str
    allocation_value: int
    priority: int
    is_enabled: bool

    class Config:
        from_attributes = True

class SplitRuleReplace(SplitRuleCreate):
    pass
