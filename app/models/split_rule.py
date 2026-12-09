from sqlalchemy import (
    Column, Integer, String, Boolean, ForeignKey, DateTime
)
from sqlalchemy.sql import func
from app.db.database import Base


class SplitRule(Base):
    __tablename__ = "split_rules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    destination_type = Column(String(20), nullable=False)
    destination_id = Column(Integer, nullable=False)

    allocation_type = Column(String(20), nullable=False)
    allocation_value = Column(Integer, nullable=False)

    priority = Column(Integer, nullable=False, default=1)
    is_enabled = Column(Boolean, nullable=False, default=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
