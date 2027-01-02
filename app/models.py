from sqlalchemy import CheckConstraint, Column, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.sql import func

from .database import Base


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (CheckConstraint("role IN ('employee', 'manager')", name="ck_employee_role"),)

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    department = Column(String(100), nullable=False)
    email = Column(String(254), nullable=False, unique=True)
    joining_date = Column(Date, nullable=False)
    role = Column(String(20), nullable=False, default="employee")
    password_hash = Column(String(200), nullable=False)


class LeaveType(Base):
    __tablename__ = "leave_types"

    id = Column(Integer, primary_key=True)
    type_name = Column(String(50), nullable=False, unique=True)
    max_days_per_year = Column(Integer, nullable=False)


class LeaveRequest(Base):
    __tablename__ = "leave_requests"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'approved', 'rejected')", name="ck_leave_status"),
        CheckConstraint("start_date <= end_date", name="ck_leave_dates"),
    )

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    leave_type_id = Column(Integer, ForeignKey("leave_types.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    applied_on = Column(DateTime, server_default=func.now())
    decided_by = Column(Integer, ForeignKey("employees.id"))
