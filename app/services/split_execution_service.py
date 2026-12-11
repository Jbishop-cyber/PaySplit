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
    payment_reference: str,
    commit: bool = True
):
    try:
        # 1. Retrieve and lock the salary payment.
        payment = (
            db.query(SalaryPayment)
            .filter(
                SalaryPayment.reference == payment_reference,
                SalaryPayment.user_id == user_id
            )
            .with_for_update()
            .first()
        )

        if not payment:
            raise ValueError("Salary payment not found")

        if payment.status != "confirmed":
            raise ValueError("Salary payment is not confirmed")

        # 2. Prevent duplicate split execution.
        existing_execution = (
            db.query(SplitExecution)
            .filter(
                SplitExecution.salary_payment_id == payment.id
            )
            .first()
        )

        if existing_execution:
            return existing_execution

        # 3. Retrieve enabled rules in priority order.
        rules = (
            db.query(SplitRule)
            .filter(
                SplitRule.user_id == user_id,
                SplitRule.is_enabled.is_(True)
            )
            .order_by(
                SplitRule.priority.asc(),
                SplitRule.created_at.asc(),
                SplitRule.id.asc()
            )
            .all()
        )

        # 4. Retrieve wallets belonging to the user.
        wallets = (
            db.query(Wallet)
            .filter(Wallet.user_id == user_id)
            .all()
        )

        valid_wallet_ids = {wallet.id for wallet in wallets}

        # 5. Calculate allocations.
        result = calculate_allocations(
            payment.amount_kobo,
            rules,
            valid_wallet_ids
        )

        # 6. Create the split execution.
        execution = SplitExecution(
            salary_payment_id=payment.id,
            user_id=user_id,
            status="processing",
            total_allocated_kobo=0,
            remaining_balance_kobo=payment.amount_kobo
        )

        db.add(execution)
        db.flush()

        total_allocated = 0

        # 7. Process each allocation.
        for allocation in result["allocations"]:

            rule_id = allocation["rule_id"]
            destination_type = allocation["destination_type"]
            destination_id = allocation["destination_id"]
            amount = allocation["amount_kobo"]
            if allocation["status"] != "skipped" and amount <= 0:
                raise ValueError("Invalid allocation amount")

            # Record allocations already marked as skipped.
            if allocation["status"] == "skipped":
                db.add(
                    SplitAllocation(
                        execution_id=execution.id,
                        rule_id=rule_id,
                        destination_type=destination_type,
                        destination_id=destination_id,
                        amount_kobo=0,
                        status="skipped",
                        reason=allocation.get("reason")
                    )
                )
                continue

            # Beneficiary transfers are not supported yet.
            if destination_type != "wallet":
                db.add(
                    SplitAllocation(
                        execution_id=execution.id,
                        rule_id=rule_id,
                        destination_type=destination_type,
                        destination_id=destination_id,
                        amount_kobo=0,
                        status="skipped",
                        reason="Destination type not yet supported"
                    )
                )
                continue

            # 8. Verify wallet ownership.
            wallet = (
                db.query(Wallet)
                .filter(
                    Wallet.id == destination_id,
                    Wallet.user_id == user_id
                )
                .first()
            )

            if not wallet:
                db.add(
                    SplitAllocation(
                        execution_id=execution.id,
                        rule_id=rule_id,
                        destination_type=destination_type,
                        destination_id=destination_id,
                        amount_kobo=0,
                        status="skipped",
                        reason="Wallet not found or not owned by user"
                    )
                )
                continue

            # 9. Create the ledger transaction.
            transaction = LedgerTransaction(
                reference=f"SPLIT-{payment.reference}-{rule_id}",
                user_id=user_id,
                transaction_type="wallet_allocation",
                status="successful",
                description="Salary split wallet allocation"
            )

            db.add(transaction)
            db.flush()

            # 10. Record double-entry ledger entries.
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

            # 11. Record successful allocation.
            db.add(
                SplitAllocation(
                    execution_id=execution.id,
                    rule_id=rule_id,
                    destination_type=destination_type,
                    destination_id=destination_id,
                    amount_kobo=amount,
                    status="successful"
                )
            )

            total_allocated += amount

        # 12. Update execution totals and status.
        execution.total_allocated_kobo = total_allocated
        execution.remaining_balance_kobo = (
            payment.amount_kobo - total_allocated
        )
        execution.status = "completed"

        # 13. Commit only when requested.
        if commit:
            db.commit()
            db.refresh(execution)
        else:
            db.flush()

        return execution

    except Exception:
        db.rollback()
        raise

from decimal import Decimal


def get_user_split_executions(db: Session, user_id: int):
    executions = (
        db.query(SplitExecution, SalaryPayment)
        .join(
            SalaryPayment,
            SplitExecution.salary_payment_id == SalaryPayment.id
        )
        .filter(
            SplitExecution.user_id == user_id,
            SalaryPayment.user_id == user_id
        )
        .order_by(SplitExecution.created_at.desc())
        .all()
    )

    return [
        {
            "id": execution.id,
            "salary_payment_id": payment.id,
            "payment_reference": payment.reference,
            "payment_amount_naira": (
                Decimal(payment.amount_kobo) / 100
            ),
            "status": execution.status,
            "total_allocated_naira": (
                Decimal(execution.total_allocated_kobo) / 100
            ),
            "remaining_balance_naira": (
                Decimal(execution.remaining_balance_kobo) / 100
            ),
            "created_at": execution.created_at
        }
        for execution, payment in executions
    ]
