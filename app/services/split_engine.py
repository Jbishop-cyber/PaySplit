def calculate_allocations(
    salary_amount_kobo,
    rules,
    valid_wallet_ids=None
):
    if (
        not isinstance(salary_amount_kobo, int)
        or isinstance(salary_amount_kobo, bool)
        or salary_amount_kobo <= 0
    ):
        raise ValueError("Salary amount must be a positive integer in kobo")

    remaining_balance = salary_amount_kobo
    allocations = []

    # Lower priority number executes first.
    # Python's stable sort preserves the original order for equal priorities.
    ordered_rules = sorted(
        rules,
        key=lambda rule: rule.priority
    )

    for rule in ordered_rules:
        if not rule.is_enabled:
            continue

        if rule.allocation_type not in ("fixed", "percentage"):
            raise ValueError("Invalid allocation type")

        if (
            not isinstance(rule.allocation_value, int)
            or isinstance(rule.allocation_value, bool)
            or rule.allocation_value <= 0
        ):
            raise ValueError("Allocation value must be a positive integer")

        if rule.allocation_type == "percentage":
            if rule.allocation_value > 100:
                raise ValueError("Percentage cannot exceed 100")

            # Always calculate against the original salary.
            # Integer division rounds down to the nearest kobo.
            amount = (
                salary_amount_kobo * rule.allocation_value
            ) // 100

        else:
            # Fixed allocations are already stored in kobo.
            amount = rule.allocation_value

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

        # A wallet that does not belong to the user must not consume salary.
        if (
            valid_wallet_ids is not None
            and rule.destination_id not in valid_wallet_ids
        ):
            allocations.append({
                "rule_id": rule.id,
                "destination_type": rule.destination_type,
                "destination_id": rule.destination_id,
                "amount_kobo": 0,
                "status": "skipped",
                "reason": "Wallet not found or not owned by user"
            })
            continue

        if amount <= 0:
            allocations.append({
                "rule_id": rule.id,
                "destination_type": rule.destination_type,
                "destination_id": rule.destination_id,
                "amount_kobo": 0,
                "status": "skipped",
                "reason": "Calculated allocation is zero"
            })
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

    total_allocated = salary_amount_kobo - remaining_balance

    return {
        "allocations": allocations,
        "total_allocated_kobo": total_allocated,
        "remaining_balance_kobo": remaining_balance
    }
