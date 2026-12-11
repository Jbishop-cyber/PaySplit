from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from sqlalchemy.sql import func
from app.db.database import Base


class VirtualAccount(Base):
    __tablename__ = "virtual_accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)

    account_number = Column(String(20), unique=True, nullable=False)
    account_name = Column(String(200), nullable=False)
    bank_name = Column(String(100), nullable=False)

    provider = Column(String(100), default="PaySplit Demo Provider")
    is_demo = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    