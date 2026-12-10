from types import SimpleNamespace

import pytest

from app.services.split_engine import calculate_allocations


def rule(
    rule_id=1,
    priority=1,
    destination_type="wallet",
    destination_id=1,
    allocation_type="fixed",
    allocation_value=1000,
    is_enabled=True
):
    return SimpleNamespace(
        id=rule_id,
        priority=priority,
        destination_type=destination_type,
        destination_id=destination_id,
        allocation_type=allocation_type,
        allocation_value=allocation_value,
        is_enabled=is_enabled
    )


def test_fixed_allocation():
    result = calculate_allocations(
        100000,
        [rule(allocation_value=25000)]
    )

    assert result["total_allocated_kobo"] == 25000
    assert result["remaining_balance_kobo"] == 75000


def test_percentage_allocation_uses_original_salary():
    rules = [
        rule(rule_id=1, allocation_type="percentage",
             allocation_value=20),
        rule(rule_id=2, allocation_type="percentage",
             allocation_value=30)
    ]

    result = calculate_allocations(100000, rules)

    assert result["total_allocated_kobo"] == 50000
    assert result["remaining_balance_kobo"] == 50000


def test_percentage_rounds_down_to_nearest_kobo():
    result = calculate_allocations(
        101,
        [rule(allocation_type="percentage", allocation_value=50)]
    )

    assert result["allocations"][0]["amount_kobo"] == 50
    assert result["remaining_balance_kobo"] == 51


def test_priority_is_respected():
    rules = [
        rule(rule_id=2, priority=2, allocation_value=7000),
        rule(rule_id=1, priority=1, allocation_value=3000)
    ]

    result = calculate_allocations(10000, rules)

    assert result["allocations"][0]["rule_id"] == 1
    assert result["allocations"][1]["rule_id"] == 2
    assert result["total_allocated_kobo"] == 10000


def test_insufficient_allocation_is_skipped():
    result = calculate_allocations(
        5000,
        [rule(allocation_value=6000)]
    )

    assert result["allocations"][0]["status"] == "skipped"
    assert result["total_allocated_kobo"] == 0
    assert result["remaining_balance_kobo"] == 5000


def test_skipped_allocation_does_not_consume_balance():
    rules = [
        rule(rule_id=1, allocation_value=6000),
        rule(rule_id=2, allocation_value=3000, priority=2)
    ]

    result = calculate_allocations(5000, rules)

    assert result["allocations"][0]["status"] == "skipped"
    assert result["allocations"][1]["status"] == "allocated"
    assert result["total_allocated_kobo"] == 3000
    assert result["remaining_balance_kobo"] == 2000


def test_disabled_rule_is_ignored():
    result = calculate_allocations(
        5000,
        [rule(is_enabled=False)]
    )

    assert result["allocations"] == []
    assert result["remaining_balance_kobo"] == 5000


def test_unsupported_beneficiary_is_skipped():
    result = calculate_allocations(
        5000,
        [rule(destination_type="beneficiary")]
    )

    assert result["allocations"][0]["status"] == "skipped"
    assert result["total_allocated_kobo"] == 0


def test_missing_wallet_does_not_consume_balance():
    rules = [
        rule(rule_id=1, destination_id=99, allocation_value=4000),
        rule(rule_id=2, destination_id=1, allocation_value=3000,
             priority=2)
    ]

    result = calculate_allocations(
        5000,
        rules,
        valid_wallet_ids={1}
    )

    assert result["allocations"][0]["status"] == "skipped"
    assert result["allocations"][1]["status"] == "allocated"
    assert result["total_allocated_kobo"] == 3000
    assert result["remaining_balance_kobo"] == 2000


@pytest.mark.parametrize("amount", [0, -100, 1.5, True])
def test_invalid_salary_amount_is_rejected(amount):
    with pytest.raises(ValueError):
        calculate_allocations(amount, [])


def test_negative_allocation_is_rejected():
    with pytest.raises(ValueError):
        calculate_allocations(
            5000,
            [rule(allocation_value=-100)]
        )


def test_percentage_above_100_is_rejected():
    with pytest.raises(ValueError):
        calculate_allocations(
            5000,
            [rule(allocation_type="percentage",
                  allocation_value=101)]
        )


def test_allocation_never_exceeds_salary():
    rules = [
        rule(rule_id=1, allocation_value=6000),
        rule(rule_id=2, allocation_value=5000, priority=2)
    ]

    result = calculate_allocations(10000, rules)

    assert result["total_allocated_kobo"] <= 10000
    assert result["remaining_balance_kobo"] >= 0
