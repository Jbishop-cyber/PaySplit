from sqlalchemy import (
    Column, Integer, String, ForeignKey, DateTime,
    UniqueConstraint
)
from sqlalchemy.sql import func
from app.db.database import Base


class SplitAllocation(Base):
    __tablename__ = "split_allocations"

    __table_args__ = (
        UniqueConstraint(
            "execution_id",
            "rule_id",
            name="uq_execution_rule"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    execution_id = Column(
        Integer,
        ForeignKey("split_executions.id"),
        nullable=False
    )

    rule_id = Column(
        Integer,
        ForeignKey("split_rules.id"),
        nullable=False
    )

    destination_type = Column(String(20), nullable=False)
    destination_id = Column(Integer, nullable=False)

    amount_kobo = Column(Integer, nullable=False)

    status = Column(String(20), nullable=False)
    reason = Column(String(255), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
