from sqlalchemy.orm import Session

from app.models.split_rule import SplitRule
from app.models.wallet import Wallet
from app.models.beneficiary import Beneficiary
from app.schemas.split_rule import (
    SplitRuleCreate,
    SplitRuleUpdate,
    SplitRuleReplace
)

def create_split_rule(
    db: Session,
    rule_data: SplitRuleCreate,
    user_id: int
):
    # Verify destination belongs to the authenticated user.
    if rule_data.destination_type == "wallet":
        destination = db.query(Wallet).filter(
            Wallet.id == rule_data.destination_id,
            Wallet.user_id == user_id
        ).first()
    else:
        destination = db.query(Beneficiary).filter(
            Beneficiary.id == rule_data.destination_id,
            Beneficiary.user_id == user_id
        ).first()

    if not destination:
        raise ValueError("Destination not found or does not belong to you")

    new_rule = SplitRule(
        user_id=user_id,
        destination_type=rule_data.destination_type,
        destination_id=rule_data.destination_id,
        allocation_type=rule_data.allocation_type,
        allocation_value=rule_data.allocation_value,
        priority=rule_data.priority,
        is_enabled=rule_data.is_enabled
    )

    db.add(new_rule)
    db.commit()
    db.refresh(new_rule)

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

    updates = rule_data.model_dump()

    # Verify the new destination belongs to this user.
    if updates["destination_type"] == "wallet":
        destination = db.query(Wallet).filter(
            Wallet.id == updates["destination_id"],
            Wallet.user_id == user_id
        ).first()
    else:
        destination = db.query(Beneficiary).filter(
            Beneficiary.id == updates["destination_id"],
            Beneficiary.user_id == user_id
        ).first()

    if not destination:
        raise ValueError("Destination not found or does not belong to you")

    for field, value in updates.items():
        setattr(rule, field, value)

    db.commit()
    db.refresh(rule)

    return rule
