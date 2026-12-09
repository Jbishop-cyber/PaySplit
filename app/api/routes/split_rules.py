from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.user import Users

from app.schemas.split_rule import (
    SplitRuleCreate,
    SplitRuleResponse,
    SplitRuleUpdate,
    SplitRuleReplace
)

from app.services.split_rule_service import (
    create_split_rule,
    get_user_split_rules,
    update_split_rule,
    delete_split_rule,
    replace_split_rule
)

router = APIRouter(
    prefix="/split-rules",
    tags=["Split Rules"]
)


@router.post("/", response_model=SplitRuleResponse,
             status_code=status.HTTP_201_CREATED)
def add_split_rule(
    rule_data: SplitRuleCreate,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        return create_split_rule(db, rule_data, current_user.id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.get("/", response_model=list[SplitRuleResponse])
def list_split_rules(
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    return get_user_split_rules(db, current_user.id)

@router.patch("/{rule_id}", response_model=SplitRuleResponse)
def edit_split_rule(
    rule_id: int,
    update_data: SplitRuleUpdate,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        return update_split_rule(
            db, rule_id, current_user.id, update_data
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

@router.delete("/{rule_id}")
def remove_split_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        return delete_split_rule(db, rule_id, current_user.id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))

@router.put("/{rule_id}", response_model=SplitRuleResponse)
def replace_rule(
    rule_id: int,
    rule_data: SplitRuleReplace,
    db: Session = Depends(get_db),
    current_user: Users = Depends(get_current_user)
):
    try:
        return replace_split_rule(
            db, rule_id, current_user.id, rule_data
        )
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
