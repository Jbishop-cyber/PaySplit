from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func

from app.db.database import Base


class PaystackWebhookEvent(Base):
    __tablename__ = "paystack_webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    event_key = Column(String(64), unique=True, nullable=False)
    event_type = Column(String(100), nullable=False)
    reference = Column(String(100), nullable=True)
    status = Column(String(20), default="processed", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
