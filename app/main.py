from fastapi import FastAPI

from app.models.virtual_account import VirtualAccount

from app.api.routes.auth import router as auth_router
from app.api.routes.wallets import router as wallet_router
from app.api.routes.beneficiaries import router as beneficiary_router
from app.api.routes.split_rules import router as split_rule_router
from app.api.routes.salary_payment import router as salary_payment_router
from app.api.routes.split_executions import router as split_execution_router
from app.api.routes.ledger import router as ledger_router
from app.api.routes.paystack_webhook import router as paystack_webhook_router
from app.api.routes.kyc import router as kyc_router
from app.api.routes.virtual_account import router as virtual_account_router

app = FastAPI(
    title="PaySplit API",
    description="Backend API for automated salary allocations and savings.",
    version="1.0.0",
    swagger_ui_parameters={"persistAuthorization": True}
)

app.include_router(auth_router)
app.include_router(wallet_router)
app.include_router(beneficiary_router)
app.include_router(split_rule_router)
app.include_router(salary_payment_router)
app.include_router(split_execution_router)
app.include_router(paystack_webhook_router)
app.include_router(ledger_router)
app.include_router(kyc_router)
app.include_router(virtual_account_router)

def root():
    return {
        "massage": "Welcome to PaySplit API",
        "status": "running"
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
