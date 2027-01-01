from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

# Emails are stored in lower case so sign-in does not depend on how they were typed.
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class EmployeeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)
    email: Email
    joining_date: date
    password: str = Field(min_length=8, max_length=128)
    role: Literal["employee", "manager"] = "employee"


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    department: str
    email: str
    joining_date: date
    role: str


class LeaveTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type_name: str
    max_days_per_year: int


class LeaveApply(BaseModel):
    # Reject employee_id from older clients instead of silently ignoring it.
    model_config = ConfigDict(extra="forbid")

    leave_type_id: int
    start_date: date
    end_date: date


class LeaveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type_id: int
    start_date: date
    end_date: date
    status: str
    applied_on: datetime
    decided_by: int | None


class LeaveStatusUpdate(BaseModel):
    status: Literal["approved", "rejected"]


class LeaveBalance(BaseModel):
    leave_type_id: int
    type_name: str
    allowed: int
    approved: int
    pending: int
    remaining: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
