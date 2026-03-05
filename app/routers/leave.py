from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import SessionLocal
from .. import schemas, crud

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/leave/apply")
def apply_leave(data: schemas.LeaveApply, db: Session = Depends(get_db)):

    try:
        return crud.apply_leave(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/leave/{employee_id}")
def employee_leaves(employee_id: int, db: Session = Depends(get_db)):
    return crud.get_employee_leaves(db, employee_id)


@router.put("/leave/{leave_id}/status")
def update_leave_status(
    leave_id: int,
    status: schemas.LeaveStatusUpdate,
    db: Session = Depends(get_db),
):

    leave = crud.update_leave_status(db, leave_id, status.status)

    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")

    return leave