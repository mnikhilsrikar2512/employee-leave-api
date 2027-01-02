from datetime import date, timedelta

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import models, schemas
from .auth import hash_password


class RuleError(Exception):
    """A request that breaks a leave rule."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def create_employee(db: Session, data: schemas.EmployeeCreate):
    employee = models.Employee(
        **data.model_dump(exclude={"password"}), password_hash=hash_password(data.password)
    )
    db.add(employee)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise RuleError("An employee with this email already exists", 409)
    return employee


def get_employees(db: Session):
    return db.query(models.Employee).order_by(models.Employee.id).all()


def get_leave_types(db: Session):
    return db.query(models.LeaveType).order_by(models.LeaveType.id).all()


def working_days(start: date, end: date, year: int) -> int:
    """Count Monday to Friday between two dates, both included, that fall in the year."""
    # shortcut: public holidays count as working days, add a holiday table when they matter
    start, end = max(start, date(year, 1, 1)), min(end, date(year, 12, 31))
    days = (end - start).days + 1
    return sum((start + timedelta(n)).weekday() < 5 for n in range(days))


def _days_used(db: Session, employee_id: int, leave_type_id: int, year: int, status: str) -> int:
    requests = db.query(models.LeaveRequest).filter(
        models.LeaveRequest.employee_id == employee_id,
        models.LeaveRequest.leave_type_id == leave_type_id,
        models.LeaveRequest.status == status,
        models.LeaveRequest.start_date <= date(year, 12, 31),
        models.LeaveRequest.end_date >= date(year, 1, 1),
    )
    return sum(working_days(r.start_date, r.end_date, year) for r in requests)


def get_balances(db: Session, employee_id: int, year: int) -> list[schemas.LeaveBalance]:
    if not db.get(models.Employee, employee_id):
        raise RuleError("Employee not found", 404)
    balances = []
    for leave_type in get_leave_types(db):
        approved = _days_used(db, employee_id, leave_type.id, year, "approved")
        pending = _days_used(db, employee_id, leave_type.id, year, "pending")
        balances.append(
            schemas.LeaveBalance(
                leave_type_id=leave_type.id,
                type_name=leave_type.type_name,
                allowed=leave_type.max_days_per_year,
                approved=approved,
                pending=pending,
                remaining=leave_type.max_days_per_year - approved - pending,
            )
        )
    return balances


def apply_leave(db: Session, employee: models.Employee, data: schemas.LeaveApply):
    if data.start_date > data.end_date:
        raise RuleError("Start date cannot be after end date")
    if (data.end_date - data.start_date).days > 366:
        raise RuleError("A single request cannot be longer than a year")
    if data.start_date < employee.joining_date:
        raise RuleError("Leave cannot start before the joining date")

    # This no-op write locks the employee's row until commit, so two requests sent
    # at the same time cannot both pass the checks below.
    db.execute(
        update(models.Employee)
        .where(models.Employee.id == employee.id)
        .values(name=models.Employee.name)
        .execution_options(synchronize_session=False)
    )

    leave_type = db.get(models.LeaveType, data.leave_type_id)
    if not leave_type:
        raise RuleError("Leave type not found", 404)

    overlap = (
        db.query(models.LeaveRequest)
        .filter(
            models.LeaveRequest.employee_id == employee.id,
            models.LeaveRequest.status != "rejected",
            models.LeaveRequest.start_date <= data.end_date,
            models.LeaveRequest.end_date >= data.start_date,
        )
        .first()
    )
    if overlap:
        raise RuleError(f"These dates overlap leave request {overlap.id}", 409)

    requested = {
        year: working_days(data.start_date, data.end_date, year)
        for year in range(data.start_date.year, data.end_date.year + 1)
    }
    if not sum(requested.values()):
        raise RuleError("These dates contain no working days")
    for year, days in requested.items():
        used = sum(
            _days_used(db, employee.id, leave_type.id, year, status) for status in ("approved", "pending")
        )
        remaining = leave_type.max_days_per_year - used
        if days > remaining:
            raise RuleError(
                f"{leave_type.type_name} leave has {remaining} days left in {year}, but {days} were requested",
                409,
            )

    leave = models.LeaveRequest(employee_id=employee.id, **data.model_dump())
    db.add(leave)
    db.commit()
    return leave


def get_leaves(db: Session, employee_id: int | None = None, status: str | None = None):
    query = db.query(models.LeaveRequest)
    if employee_id is not None:
        query = query.filter(models.LeaveRequest.employee_id == employee_id)
    if status is not None:
        query = query.filter(models.LeaveRequest.status == status)
    return query.order_by(models.LeaveRequest.id).all()


def decide_leave(db: Session, manager: models.Employee, leave_id: int, status: str):
    leave = db.get(models.LeaveRequest, leave_id)
    if not leave:
        raise RuleError("Leave request not found", 404)
    if leave.employee_id == manager.id:
        raise RuleError("You cannot decide your own leave request", 403)

    # Checking the status inside the update lets only one of two managers win.
    decided = db.execute(
        update(models.LeaveRequest)
        .where(models.LeaveRequest.id == leave_id, models.LeaveRequest.status == "pending")
        .values(status=status, decided_by=manager.id)
        .execution_options(synchronize_session=False)
    )
    if not decided.rowcount:
        raise RuleError("This leave request has already been decided", 409)
    db.commit()
    db.refresh(leave)
    return leave
