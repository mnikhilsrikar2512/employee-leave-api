"""Create the tables, the leave types and the first manager: python -m app.setup"""

import getpass
import os
from datetime import date

from . import crud, models, schemas
from .database import Base, SessionLocal, engine

LEAVE_TYPES = {"Casual": 12, "Sick": 10, "Earned": 15}


def setup(email: str, password: str) -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if not db.query(models.LeaveType).first():
            db.add_all(models.LeaveType(type_name=n, max_days_per_year=d) for n, d in LEAVE_TYPES.items())
            db.commit()
        manager = schemas.EmployeeCreate(
            name="First Manager",
            department="Management",
            email=email,
            joining_date=date.today(),
            password=password,
            role="manager",
        )
        crud.create_employee(db, manager)


if __name__ == "__main__":
    try:
        setup(
            os.getenv("MANAGER_EMAIL") or input("Manager email: "),
            os.getenv("MANAGER_PASSWORD") or getpass.getpass("Manager password (8+ characters): "),
        )
    except (crud.RuleError, ValueError) as error:
        raise SystemExit(f"Setup failed: {error}")
    print("Ready. Start the API with: uvicorn app.main:app --reload")
