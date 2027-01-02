from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..auth import require_manager
from ..database import get_db

router = APIRouter(tags=["employees"], dependencies=[Depends(require_manager)])


@router.post("/employee", status_code=201, response_model=schemas.EmployeeOut)
def create_employee(data: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    return crud.create_employee(db, data)


@router.get("/employees", response_model=list[schemas.EmployeeOut])
def list_employees(db: Session = Depends(get_db)):
    return crud.get_employees(db)
