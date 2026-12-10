from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.split_rule import SplitRule
from app.models.wallet import Wallet
from app.models.beneficiary import Beneficiary

from app.schemas.split_rule import (
    SplitRuleCreate,
    SplitRuleUpdate,
    SplitRuleReplace
)


def get_destination(db, destination_type, destination_id, user_id):
    if destination_type == "wallet":
        return db.query(Wallet).filter(
            Wallet.id == destination_id,
            Wallet.user_id == user_id
        ).first()

    if destination_type == "beneficiary":
        return db.query(Beneficiary).filter(
            Beneficiary.id == destination_id,
            Beneficiary.user_id == user_id
        ).first()

    return None


def check_duplicate_rule(
    db,
    user_id,
    destination_type,
    destination_id,
    exclude_rule_id=None
):
    query = db.query(SplitRule).filter(
        SplitRule.user_id == user_id,
        SplitRule.destination_type == destination_type,
        SplitRule.destination_id == destination_id
    )

    if exclude_rule_id is not None:
        query = query.filter(SplitRule.id != exclude_rule_id)

    return query.first() is not None


def create_split_rule(
    db: Session,
    rule_data: SplitRuleCreate,
    user_id: int
):
    destination = get_destination(
        db,
        rule_data.destination_type,
        rule_data.destination_id,
        user_id
    )

    if not destination:
        raise ValueError(
            "Destination not found or does not belong to you"
        )

    if check_duplicate_rule(
        db,
        user_id,
        rule_data.destination_type,
        rule_data.destination_id
    ):
        raise ValueError(
            "A split rule already exists for this destination"
        )

    new_rule = SplitRule(
        user_id=user_id,
        destination_type=rule_data.destination_type,
        destination_id=rule_data.destination_id,
        allocation_type=rule_data.allocation_type,
        allocation_value=rule_data.allocation_value,
        priority=rule_data.priority,
        is_enabled=rule_data.is_enabled
    )

    try:
        db.add(new_rule)
        db.commit()
        db.refresh(new_rule)

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "A split rule already exists for this destination"
        )

    return new_rule


def get_user_split_rules(db: Session, user_id: int):
    return db.query(SplitRule).filter(
        SplitRule.user_id == user_id
    ).order_by(
        SplitRule.priority.asc(),
        SplitRule.created_at.asc()
    ).all()


def update_split_rule(
    db: Session,
    rule_id: int,
    user_id: int,
    update_data: SplitRuleUpdate
):
    rule = db.query(SplitRule).filter(
        SplitRule.id == rule_id,
        SplitRule.user_id == user_id
    ).first()

    if not rule:
        raise ValueError("Split rule not found")

    updates = update_data.model_dump(exclude_unset=True)

    if not updates:
        raise ValueError("No update fields provided")

    for field, value in updates.items():
        setattr(rule, field, value)

    db.commit()
    db.refresh(rule)

    return rule


def delete_split_rule(db: Session, rule_id: int, user_id: int):
    rule = db.query(SplitRule).filter(
        SplitRule.id == rule_id,
        SplitRule.user_id == user_id
    ).first()

    if not rule:
        raise ValueError("Split rule not found")

    rule.is_enabled = False
    db.commit()

    return {"message": "Split rule deleted successfully"}


def replace_split_rule(
    db: Session,
    rule_id: int,
    user_id: int,
    rule_data: SplitRuleReplace
):
    rule = db.query(SplitRule).filter(
        SplitRule.id == rule_id,
        SplitRule.user_id == user_id
    ).first()

    if not rule:
        raise ValueError("Split rule not found")

    destination = get_destination(
        db,
        rule_data.destination_type,
        rule_data.destination_id,
        user_id
    )

    if not destination:
        raise ValueError(
            "Destination not found or does not belong to you"
        )

    if check_duplicate_rule(
        db,
        user_id,
        rule_data.destination_type,
        rule_data.destination_id,
        exclude_rule_id=rule.id
    ):
        raise ValueError(
            "A split rule already exists for this destination"
        )

    updates = rule_data.model_dump()

    for field, value in updates.items():
        setattr(rule, field, value)

    try:
        db.commit()
        db.refresh(rule)

    except IntegrityError:
        db.rollback()
        raise ValueError(
            "A split rule already exists for this destination"
        )

    return rule
