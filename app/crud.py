from sqlalchemy.orm import Session
from . import models, schemas


def create_employee(db: Session, emp: schemas.EmployeeCreate):
    employee = models.Employee(**emp.dict())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


def get_employees(db: Session):
    return db.query(models.Employee).all()


def apply_leave(db: Session, data: schemas.LeaveApply):

    if data.start_date > data.end_date:
        raise ValueError("Start date cannot be after end date")

    leave_type = (
        db.query(models.LeaveType)
        .filter(models.LeaveType.id == data.leave_type_id)
        .first()
    )

    if not leave_type:
        raise ValueError("Leave type not found")

    leave = models.LeaveRequest(
        employee_id=data.employee_id,
        leave_type_id=data.leave_type_id,
        start_date=data.start_date,
        end_date=data.end_date,
        status="pending",
    )

    db.add(leave)
    db.commit()
    db.refresh(leave)

    return leave


def get_employee_leaves(db: Session, employee_id: int):

    return (
        db.query(models.LeaveRequest)
        .filter(models.LeaveRequest.employee_id == employee_id)
        .all()
    )


def update_leave_status(db: Session, leave_id: int, status: str):

    leave = (
        db.query(models.LeaveRequest)
        .filter(models.LeaveRequest.id == leave_id)
        .first()
    )

    if not leave:
        return None

    leave.status = status
    db.commit()
    db.refresh(leave)

    return leave