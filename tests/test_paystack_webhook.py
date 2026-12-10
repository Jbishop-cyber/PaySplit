import hashlib
import hmac
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from sqlalchemy import func

from app.db.database import settings, Base
from app.main import app
from app.api.deps import get_db

from app.models.user import Users
from app.models.salary_payment import SalaryPayment
from app.models.paystack_webhook_event import PaystackWebhookEvent
from app.models.ledger import LedgerTransaction

from app.integrations.paystack_webhook import verify_webhook_signature

import app.api.routes.paystack_webhook as webhook_module


# --------------------------------------------------
# Signature verification tests
# --------------------------------------------------

def test_valid_signature(monkeypatch):
    secret = "test_secret"
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", secret)

    body = b'{"event":"charge.success"}'

    signature = hmac.new(
        secret.encode(),
        body,
        hashlib.sha512
    ).hexdigest()

    assert verify_webhook_signature(body, signature)


def test_invalid_signature(monkeypatch):
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", "test_secret")

    assert not verify_webhook_signature(
        b'{"event":"charge.success"}',
        "invalid_signature"
    )


def test_missing_signature(monkeypatch):
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", "test_secret")

    assert not verify_webhook_signature(
        b'{"event":"charge.success"}',
        None
    )


def test_missing_secret(monkeypatch):
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", None)

    assert not verify_webhook_signature(
        b'{"event":"charge.success"}',
        "some_signature"
    )


# --------------------------------------------------
# Endpoint test fixtures and helpers
# --------------------------------------------------

@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def payment(db):
    user = Users(
        first_name="Test",
        last_name="User",
        email="webhook@example.com",
        hashed_password="test_hash",
        is_active=True,
        is_email_verified=True
    )

    db.add(user)
    db.flush()

    salary_payment = SalaryPayment(
        user_id=user.id,
        reference="PS-TEST-001",
        amount_kobo=100000,
        status="pending"
    )

    db.add(salary_payment)
    db.commit()

    return salary_payment


def send_webhook(client, payload, secret):
    body = json.dumps(payload).encode()

    signature = hmac.new(
        secret.encode(),
        body,
        hashlib.sha512
    ).hexdigest()

    return client.post(
        "/webhooks/paystack",
        content=body,
        headers={
            "Content-Type": "application/json",
            "x-paystack-signature": signature
        }
    )


def mock_split_execution(monkeypatch):
    calls = []

    def fake_execute(db, user_id, payment_reference, commit=True):
        calls.append(payment_reference)
        return SimpleNamespace(id=123)

    monkeypatch.setattr(
        webhook_module,
        "execute_salary_split",
        fake_execute
    )

    return calls


# --------------------------------------------------
# Webhook endpoint tests
# --------------------------------------------------

def test_successful_payment_confirms_salary(
    client, db, payment, monkeypatch
):
    secret = "test_secret"
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", secret)

    calls = mock_split_execution(monkeypatch)

    payload = {
        "event": "charge.success",
        "data": {
            "reference": payment.reference,
            "status": "success",
            "amount": payment.amount_kobo,
            "currency": "NGN"
        }
    }

    response = send_webhook(client, payload, secret)

    assert response.status_code == 200
    assert response.json()["status"] == "processed"

    db.refresh(payment)

    assert payment.status == "confirmed"
    assert len(calls) == 1

    transaction_count = db.query(LedgerTransaction).filter(
        LedgerTransaction.reference == f"SALARY-{payment.reference}"
    ).count()

    assert transaction_count == 1


def test_duplicate_webhook_is_ignored(
    client, db, payment, monkeypatch
):
    secret = "test_secret"
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", secret)

    calls = mock_split_execution(monkeypatch)

    payload = {
        "event": "charge.success",
        "data": {
            "reference": payment.reference,
            "status": "success",
            "amount": payment.amount_kobo,
            "currency": "NGN"
        }
    }

    first_response = send_webhook(client, payload, secret)
    second_response = send_webhook(client, payload, secret)

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert first_response.json()["status"] == "processed"
    assert second_response.json()["status"] == "duplicate_ignored"

    assert len(calls) == 1

    event_count = db.query(PaystackWebhookEvent).count()
    assert event_count == 1


def test_failed_payment_does_not_execute_split(
    client, db, payment, monkeypatch
):
    secret = "test_secret"
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", secret)

    calls = mock_split_execution(monkeypatch)

    payload = {
        "event": "charge.failed",
        "data": {
            "reference": payment.reference,
            "status": "failed"
        }
    }

    response = send_webhook(client, payload, secret)

    assert response.status_code == 200
    assert response.json()["status"] == "payment_event_recorded"

    db.refresh(payment)

    assert payment.status == "failed"
    assert len(calls) == 0


def test_pending_payment_does_not_execute_split(
    client, db, payment, monkeypatch
):
    secret = "test_secret"
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", secret)

    calls = mock_split_execution(monkeypatch)

    payload = {
        "event": "charge.pending",
        "data": {
            "reference": payment.reference,
            "status": "pending"
        }
    }

    response = send_webhook(client, payload, secret)

    assert response.status_code == 200

    db.refresh(payment)

    assert payment.status == "pending"
    assert len(calls) == 0


def test_invalid_signature_rejected(client, monkeypatch):
    monkeypatch.setattr(settings, "PAYSTACK_SECRET_KEY", "test_secret")

    response = client.post(
        "/webhooks/paystack",
        json={"event": "charge.success", "data": {}},
        headers={"x-paystack-signature": "invalid"}
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid signature"
