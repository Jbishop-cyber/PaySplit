def calculate_allocations(salary_amount_kobo, rules):
    if salary_amount_kobo <= 0:
        raise ValueError("Salary amount must be positive")

    remaining_balance = salary_amount_kobo
    allocations = []

    for rule in rules:
        if not rule.is_enabled:
            continue

        if rule.destination_type != "wallet":
            allocations.append({
                "rule_id": rule.id,
                "destination_type": rule.destination_type,
                "destination_id": rule.destination_id,
                "amount_kobo": 0,
                "status": "skipped",
                "reason": "Destination type not yet supported"
            })
            continue

        if rule.allocation_type == "fixed":
            amount = rule.allocation_value

        elif rule.allocation_type == "percentage":
            amount = (
                salary_amount_kobo * rule.allocation_value
            ) // 100

        else:
            raise ValueError("Invalid allocation type")

        if amount <= 0:
            continue

        if amount > remaining_balance:
            allocations.append({
                "rule_id": rule.id,
                "destination_type": rule.destination_type,
                "destination_id": rule.destination_id,
                "amount_kobo": 0,
                "status": "skipped",
                "reason": "Insufficient salary balance"
            })
            continue

        allocations.append({
            "rule_id": rule.id,
            "destination_type": rule.destination_type,
            "destination_id": rule.destination_id,
            "amount_kobo": amount,
            "status": "allocated",
            "reason": None
        })

        remaining_balance -= amount

    return {
        "allocations": allocations,
        "total_allocated_kobo": salary_amount_kobo - remaining_balance,
        "remaining_balance_kobo": remaining_balance
    }
