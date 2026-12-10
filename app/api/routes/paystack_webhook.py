import hashlib
import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_db
from app.models.salary_payment import SalaryPayment
from app.models.paystack_webhook_event import PaystackWebhookEvent
from app.integrations.paystack_webhook import verify_webhook_signature
from app.services.salary_payment_service import (
    record_salary_payment_confirmation
)
from app.services.split_execution_service import execute_salary_split

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/paystack")
async def paystack_webhook(
    request: Request,
    db: Session = Depends(get_db),
    paystack_signature: str | None = Header(
        default=None,
        alias="Paystack-Signature"
    ),
    legacy_signature: str | None = Header(
        default=None,
        alias="x-paystack-signature"
    )
):
    raw_body = await request.body()

    signature = legacy_signature

    if not verify_webhook_signature(raw_body, signature):
        raise HTTPException(status_code=401, detail="Invalid signature")

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_type = payload.get("event")
    data = payload.get("data") or {}

    if not isinstance(event_type, str) or not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Invalid event payload")

    reference = data.get("reference")

    # Paystack does not provide a universal event ID in this payload.
    # Event type + payment reference gives us a stable idempotency key.
    event_key = hashlib.sha256(
        f"{event_type}:{reference or hashlib.sha256(raw_body).hexdigest()}".encode()
    ).hexdigest()

    try:
        existing = db.query(PaystackWebhookEvent).filter(
            PaystackWebhookEvent.event_key == event_key
        ).first()

        if existing:
            return {"status": "duplicate_ignored"}

        event_record = PaystackWebhookEvent(
            event_key=event_key,
            event_type=event_type,
            reference=reference,
            status="processed"
        )
        db.add(event_record)
        db.flush()

        if event_type in ("charge.failed", "charge.pending"):
            if reference:
                payment = db.query(SalaryPayment).filter(
                    SalaryPayment.reference == reference
                ).with_for_update().first()

                if payment and payment.status == "pending":
                    if event_type == "charge.failed":
                        payment.status = "failed"

            db.commit()
            return {"status": "payment_event_recorded"}

        if event_type != "charge.success":
            db.commit()
            return {"status": "event_ignored"}

        if not reference:
            raise ValueError("Missing payment reference")

        payment = db.query(SalaryPayment).filter(
            SalaryPayment.reference == reference
        ).with_for_update().first()

        if not payment:
            raise ValueError("Salary payment not found")

        if (
            data.get("status") != "success"
            or data.get("amount") != payment.amount_kobo
            or data.get("currency") != "NGN"
            or payment.status not in ("pending", "failed","confirmed")
        ):
            raise ValueError("Payment details do not match")

        if payment.status == "pending":
            record_salary_payment_confirmation(
                db,
                payment,
                commit=False
            )

        execution = execute_salary_split(
            db,
            payment.user_id,
            payment.reference,
            commit=False
        )

        db.commit()

        return {
            "status": "processed",
            "payment_reference": reference,
            "split_execution_id": execution.id
        }

    except IntegrityError:
        db.rollback()

        # A concurrent request may have inserted the same event.
        duplicate = db.query(PaystackWebhookEvent).filter(
            PaystackWebhookEvent.event_key == event_key
        ).first()

        if duplicate:
            return {"status": "duplicate_ignored"}

        raise HTTPException(
            status_code=500,
            detail="Webhook processing failed"
        )

    except ValueError as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Webhook processing failed"
        )
