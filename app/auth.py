import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from . import models
from .database import get_db

# Without JWT_SECRET a random one is used, so sign-ins end when the server restarts.
JWT_SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
TOKEN_LIFETIME = timedelta(hours=8)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=5)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${_scrypt(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, digest = stored.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)), bytes.fromhex(digest))


_DUMMY_HASH = hash_password(secrets.token_hex(16))


def authenticate(db: Session, email: str, password: str) -> models.Employee | None:
    employee = db.query(models.Employee).filter(models.Employee.email == email.lower()).first()
    # Hash even for unknown emails, so response time does not reveal who has an account.
    valid = verify_password(password, employee.password_hash if employee else _DUMMY_HASH)
    return employee if employee and valid else None


def create_token(employee: models.Employee) -> str:
    expires = datetime.now(timezone.utc) + TOKEN_LIFETIME
    return jwt.encode({"sub": str(employee.id), "exp": expires}, JWT_SECRET, algorithm="HS256")


def current_employee(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.Employee:
    unauthorized = HTTPException(401, "Invalid or expired token", {"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    except jwt.InvalidTokenError:
        raise unauthorized
    employee = db.get(models.Employee, int(claims["sub"]))
    if not employee:
        raise unauthorized
    return employee


def require_manager(employee: models.Employee = Depends(current_employee)) -> models.Employee:
    if employee.role != "manager":
        raise HTTPException(403, "Only a manager can do this")
    return employee


def require_self_or_manager(
    employee_id: int, employee: models.Employee = Depends(current_employee)
) -> models.Employee:
    if employee.id != employee_id and employee.role != "manager":
        raise HTTPException(403, "You can only see your own leave")
    return employee
