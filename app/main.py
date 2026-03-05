from fastapi import FastAPI
from .routers import employee, leave

app = FastAPI(title="Employee Leave Management API")

app.include_router(employee.router)
app.include_router(leave.router)