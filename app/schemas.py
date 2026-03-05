from pydantic import BaseModel
from datetime import date


class EmployeeCreate(BaseModel):
    name: str
    department: str
    email: str
    joining_date: date


class LeaveApply(BaseModel):
    employee_id: int
    leave_type_id: int
    start_date: date
    end_date: date


class LeaveStatusUpdate(BaseModel):
    status: str