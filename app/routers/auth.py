from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import auth, schemas
from ..database import get_db

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=schemas.Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Sign in with your email in the username field."""
    employee = auth.authenticate(db, form.username, form.password)
    if not employee:
        raise HTTPException(401, "Wrong email or password", {"WWW-Authenticate": "Bearer"})
    return schemas.Token(access_token=auth.create_token(employee))
