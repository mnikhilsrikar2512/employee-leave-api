from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..auth import current_employee, require_manager, require_self_or_manager
from ..database import get_db

router = APIRouter(tags=["leave"])


@router.get("/leave-types", response_model=list[schemas.LeaveTypeOut], dependencies=[Depends(current_employee)])
def leave_types(db: Session = Depends(get_db)):
    return crud.get_leave_types(db)


@router.post("/leave/apply", status_code=201, response_model=schemas.LeaveOut)
def apply_leave(
    data: schemas.LeaveApply,
    employee: models.Employee = Depends(current_employee),
    db: Session = Depends(get_db),
):
    return crud.apply_leave(db, employee, data)


@router.get("/leave", response_model=list[schemas.LeaveOut], dependencies=[Depends(require_manager)])
def all_leaves(
    status: Literal["pending", "approved", "rejected"] | None = None, db: Session = Depends(get_db)
):
    return crud.get_leaves(db, status=status)


@router.get(
    "/leave/{employee_id}",
    response_model=list[schemas.LeaveOut],
    dependencies=[Depends(require_self_or_manager)],
)
def employee_leaves(employee_id: int, db: Session = Depends(get_db)):
    return crud.get_leaves(db, employee_id)


@router.get(
    "/leave/{employee_id}/balance",
    response_model=list[schemas.LeaveBalance],
    dependencies=[Depends(require_self_or_manager)],
)
def leave_balance(
    employee_id: int,
    year: int | None = Query(None, ge=1900, le=9998),
    db: Session = Depends(get_db),
):
    return crud.get_balances(db, employee_id, year or date.today().year)


@router.put("/leave/{leave_id}/status", response_model=schemas.LeaveOut)
def decide_leave(
    leave_id: int,
    decision: schemas.LeaveStatusUpdate,
    manager: models.Employee = Depends(require_manager),
    db: Session = Depends(get_db),
):
    return crud.decide_leave(db, manager, leave_id, decision.status)
