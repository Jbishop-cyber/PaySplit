from sqlalchemy.orm import Session

from app.models.salary_payment import SalaryPayment
from app.models.split_execution import SplitExecution
from app.models.split_allocation import SplitAllocation
from app.models.split_rule import SplitRule
from app.models.wallet import Wallet
from app.models.ledger import LedgerTransaction, LedgerEntry

from app.services.split_engine import calculate_allocations


def execute_salary_split(
    db: Session,
    user_id: int,
    payment_reference: str
):
    try:
        # Lock the payment to prevent concurrent execution.
        payment = db.query(SalaryPayment).filter(
            SalaryPayment.reference == payment_reference,
            SalaryPayment.user_id == user_id
        ).with_for_update().first()

        if not payment:
            raise ValueError("Salary payment not found")

        if payment.status != "confirmed":
            raise ValueError("Salary payment is not confirmed")

        # Prevent duplicate executions.
        existing = db.query(SplitExecution).filter(
            SplitExecution.salary_payment_id == payment.id
        ).first()

        if existing:
            return existing

        rules = db.query(SplitRule).filter(
            SplitRule.user_id == user_id,
            SplitRule.is_enabled.is_(True)
        ).order_by(
            SplitRule.priority.asc(),
            SplitRule.created_at.asc(),
            SplitRule.id.asc()
        ).all()

        # Fetch wallets belonging to this user.
        wallet_ids = [
            rule.destination_id
            for rule in rules
            if rule.destination_type == "wallet"
        ]

        valid_wallet_ids = set()

        if wallet_ids:
            valid_wallet_ids = {
                row[0]
                for row in db.query(Wallet.id).filter(
                    Wallet.user_id == user_id,
                    Wallet.id.in_(wallet_ids)
                ).all()
            }

        # Calculate allocations without allowing invalid wallets
        # to consume the available salary.
        result = calculate_allocations(
            payment.amount_kobo,
            rules,
            valid_wallet_ids
        )

        execution = SplitExecution(
            salary_payment_id=payment.id,
            user_id=user_id,
            status="processing",
            total_allocated_kobo=0,
            remaining_balance_kobo=payment.amount_kobo
        )

        db.add(execution)
        db.flush()

        for allocation in result["allocations"]:

            if allocation["status"] == "skipped":
                db.add(SplitAllocation(
                    execution_id=execution.id,
                    rule_id=allocation["rule_id"],
                    destination_type=allocation["destination_type"],
                    destination_id=allocation["destination_id"],
                    amount_kobo=0,
                    status="skipped",
                    reason=allocation["reason"]
                ))
                continue

            amount = allocation["amount_kobo"]

            if amount <= 0:
                raise ValueError("Invalid allocation amount")

            wallet_id = allocation["destination_id"]

            # This wallet was already checked during calculation.
            wallet = db.query(Wallet).filter(
                Wallet.id == wallet_id,
                Wallet.user_id == user_id
            ).first()

            if not wallet:
                raise ValueError(
                    "Wallet ownership changed during execution"
                )

            transaction = LedgerTransaction(
                reference=(
                    f"SPLIT-{payment.reference}-"
                    f"{allocation['rule_id']}"
                ),
                user_id=user_id,
                transaction_type="wallet_allocation",
                status="successful",
                description=f"Salary allocation to {wallet.name}"
            )

            db.add(transaction)
            db.flush()

            # Double-entry ledger:
            # Debit salary account, credit destination wallet.
            db.add_all([
                LedgerEntry(
                    transaction_id=transaction.id,
                    account_type=f"salary:{user_id}",
                    entry_type="debit",
                    amount_kobo=amount
                ),
                LedgerEntry(
                    transaction_id=transaction.id,
                    account_type=f"wallet:{wallet.id}",
                    entry_type="credit",
                    amount_kobo=amount
                )
            ])

            db.add(SplitAllocation(
                execution_id=execution.id,
                rule_id=allocation["rule_id"],
                destination_type="wallet",
                destination_id=wallet.id,
                amount_kobo=amount,
                status="successful"
            ))

        execution.total_allocated_kobo = (
            result["total_allocated_kobo"]
        )

        execution.remaining_balance_kobo = (
            result["remaining_balance_kobo"]
        )

        execution.status = "completed"

        # All execution records and ledger entries commit together.
        db.commit()
        db.refresh(execution)

        return execution

    except Exception:
        db.rollback()
        raise
