from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .crud import RuleError
from .routers import auth, employee, leave

app = FastAPI(title="Employee Leave Management API")


@app.exception_handler(RuleError)
def rule_error(_request: Request, error: RuleError):
    return JSONResponse({"detail": str(error)}, status_code=error.status_code)


app.include_router(auth.router)
app.include_router(employee.router)
app.include_router(leave.router)
