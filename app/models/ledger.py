from sqlalchemy import (
    Column, Integer, String, ForeignKey,
    DateTime, Index
)
from sqlalchemy.sql import func
from app.db.database import Base


class LedgerTransaction(Base):
    __tablename__ = "ledger_transactions"

    id = Column(Integer, primary_key=True, index=True)
    reference = Column(String(100), unique=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    transaction_type = Column(String(50), nullable=False)
    status = Column(String(20), default="pending", nullable=False)
    description = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(
        Integer,
        ForeignKey("ledger_transactions.id"),
        nullable=False
    )
    account_type = Column(String(50), nullable=False)
    entry_type = Column(String(10), nullable=False)
    amount_kobo = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
