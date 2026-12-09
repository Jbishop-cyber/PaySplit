# PaySplit

PaySplit is a Nigerian salary management backend API that allows users to allocate confirmed salary payments automatically across savings wallets using configurable split rules.

## Technology Stack

- Python 3.12
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- JWT Authentication
- Paystack Test API
- Pytest

## Implemented Features

- User registration and authentication.
- JWT-protected API endpoints.
- Wallet creation and management.
- Beneficiary management with masked account numbers.
- Configurable salary split rules.
- Fixed-amount and percentage-based allocations.
- Split rule CRUD operations.
- Paystack test payment initialization and verification.
- Double-entry financial ledger.
- Salary split execution and allocation records.
- Database migrations with Alembic.

## Project Structure

```text
app/
├── api/
│   └── routes/
├── core/
├── db/
├── integrations/
├── models/
├── schemas/
└── services/

alembic/
tests/

## Installation
Clone the repository:
git clone https://github.com/Jbishop-cyber/PaySplit.git
cd PaySplit

Create a virtual environment:
python3 -m venv venv
source venv/bin/activate

Install dependencies:
pip install -r requirements.txt

Environment Configuration
Create a .env file in the project root.

Configure the following variables:
DATABASE_URL=
JWT_SECRET_KEY=
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
PAYSTACK_SECRET_KEY=

Use your own PostgreSQL credentials and Paystack test credentials. Never commit .env to GitHub.
Database Setup
Create the PostgreSQL database and configure its connection string.

Run migrations:
alembic upgrade head

Run the Application
uvicorn app.main:app --reload

API documentation:
http://127.0.0.1:8000/docs

Payment Integration
PaySplit currently integrates with Paystack's test transaction initialization and verification endpoints.

The current implementation uses test checkout payments. Dedicated salary virtual accounts and live payment processing are not yet implemented.

Financial Design
- Monetary amounts are represented internally in integer kobo.
- Salary allocations are calculated using confirmed salary payments.
- Wallet balances are derived from ledger entries.
- Salary allocation uses debit and credit ledger entries.
- Split execution records are associated with salary payments.

Current Limitations
The following features remain under development:
- Email verification.
- BVN/NIN identity verification.
- Dedicated salary virtual accounts.
- External beneficiary transfers.
- Payment webhooks.
- Administrative controls.
- Transaction statements and notifications.
Project Status
PaySplit is an actively developed backend engineering project.