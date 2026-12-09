from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.sql import func
from app.db.database import Base


class SplitExecution(Base):
    __tablename__ = "split_executions"

    id = Column(Integer, primary_key=True, index=True)

    salary_payment_id = Column(
        Integer,
        ForeignKey("salary_payments.id"),
        nullable=False,
        unique=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    status = Column(String(20), default="processing", nullable=False)

    total_allocated_kobo = Column(Integer, default=0, nullable=False)

    remaining_balance_kobo = Column(Integer, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
