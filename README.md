# PaySplit

PaySplit is a Nigerian salary management backend API built with FastAPI. It enables users to manage salary payments, create purpose-based wallets, configure allocation rules, and automatically distribute confirmed salary payments.

## Technology Stack

- Python 3.12
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Pydantic
- JWT Authentication
- Paystack API (Test Mode)
- ZeptoMail SMTP
- Pytest

## Features

### Authentication and Account Management

- User registration and login.
- JWT-based authentication.
- Email verification.
- Password reset with expiring tokens.
- Profile updates.
- Account deactivation (soft delete).
- Account reactivation using registered credentials.

### KYC and Virtual Accounts

- Simulated BVN/NIN verification workflow.
- KYC status tracking.
- Simulated dedicated virtual salary account provisioning.
- Prevention of duplicate virtual account creation.

**Important:** KYC verification and virtual account provisioning are simulated demonstrations. They do not perform real identity verification or create actual bank accounts.

### Wallet Management

- Wallet creation and management.
- Purpose-based wallet allocation.
- Wallet balance tracking.

### Beneficiary Management

- External beneficiary records.
- Masked account number handling.

### Salary Splitting

- Configurable split rules.
- Fixed-amount and percentage-based allocations.
- Split rule creation, retrieval, updating and deletion.
- Automatic allocation following verified salary payments.

### Payment Integration

- Paystack test payment initialization.
- Payment verification.
- Webhook signature verification.
- Duplicate payment protection.

### Financial Ledger

- Double-entry ledger architecture.
- Debit and credit entries.
- Transaction history and retrieval.
- Ledger consistency auditing.
- Salary allocation records.

## Project Structure

```text
PaySplit/
├── alembic/
├── app/
│   ├── api/
│   │   └── routes/
│   ├── core/
│   ├── db/
│   ├── integrations/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
├── .gitignore
├── alembic.ini
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Jbishop-cyber/PaySplit.git
cd PaySplit
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
pip install pytest
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Configure the following variables:

```env
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/paysplit

JWT_SECRET_KEY=your_secure_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

PAYSTACK_SECRET_KEY=your_paystack_test_secret_key

ZEPTOMAIL_SMTP_HOST=smtp.zeptomail.com
ZEPTOMAIL_SMTP_PORT=465
ZEPTOMAIL_SMTP_USERNAME=emailapikey
ZEPTOMAIL_SMTP_PASSWORD=your_zeptomail_password
ZEPTOMAIL_SENDER_EMAIL=your_verified_sender_email

FRONTEND_URL=http://localhost:3000
BACKEND_URL=https://paysplit-9q6r.onrender.com/docs
```

Use your own PostgreSQL credentials and test API credentials.

Never commit `.env` files or expose secret keys publicly.

### 5. Set up the database

Create the PostgreSQL database, then run:

```bash
alembic upgrade head
```

### 6. Start the application

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- **Base URL:** http://127.0.0.1:8000
- **Interactive API Documentation (Swagger):** http://127.0.0.1:8000/docs
- **Alternative API Documentation (ReDoc):** http://127.0.0.1:8000/redoc


## Running Tests

Run the automated test suite:

```bash
python3 -m pytest -q
```

Current test result: **57 tests passed.**

## Financial Design

- Monetary values are represented internally in integer kobo.
- Salary allocations are calculated from verified payments.
- Wallet balances are derived from ledger entries.
- Financial transactions use debit and credit entries.
- Split execution records are associated with salary payments.

## Current Limitations

- Paystack integration currently operates in test mode.
- Virtual salary accounts are simulated and are not connected to a banking provider.
- KYC verification is simulated and does not validate real BVN/NIN records.
- External beneficiary bank transfers are not yet implemented.
- Administrative controls, downloadable statements and notifications remain future improvements.

## Project Status

PaySplit is an actively developed backend engineering project demonstrating REST API development, authentication, database management, payment integration, financial transaction handling and automated testing.
