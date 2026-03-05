# Employee Leave Management API

A RESTful API built using **FastAPI** and **SQL Server** to manage employees and their leave requests.
The application allows organizations to track employee leave applications, approvals, and leave balances efficiently.

---

# Tech Stack

* **Backend Framework:** FastAPI
* **Database:** Microsoft SQL Server
* **ORM:** SQLAlchemy
* **Validation:** Pydantic
* **Containerization:** Docker
* **Database Client:** Azure Data Studio
* **Language:** Python

---

# Features

* Create and manage employees
* Apply for leave
* Approve or reject leave requests
* View leave history for employees
* Leave validation rules
* Auto-generated API documentation with Swagger

---

# Project Structure

```
employee-leave-api
│
├── app
│   ├── main.py              # FastAPI application entry point
│   ├── database.py          # Database connection configuration
│   ├── models.py            # SQLAlchemy database models
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── crud.py              # Database operations
│   │
│   └── routers
│       ├── employee.py      # Employee endpoints
│       └── leave.py         # Leave management endpoints
│
├── requirements.txt
└── README.md
```

---

# Database Schema

## Employees Table

| Column       | Type    | Description           |
| ------------ | ------- | --------------------- |
| id           | INT     | Primary Key           |
| name         | VARCHAR | Employee name         |
| department   | VARCHAR | Department name       |
| email        | VARCHAR | Unique email          |
| joining_date | DATE    | Employee joining date |

## Leave Types Table

| Column            | Type    |
| ----------------- | ------- |
| id                | INT     |
| type_name         | VARCHAR |
| max_days_per_year | INT     |

## Leave Requests Table

| Column        | Type     |
| ------------- | -------- |
| id            | INT      |
| employee_id   | INT      |
| leave_type_id | INT      |
| start_date    | DATE     |
| end_date      | DATE     |
| status        | VARCHAR  |
| applied_on    | DATETIME |

---

# API Endpoints

## Employee APIs

### Create Employee

```
POST /employee
```

Example Request

```json
{
"name": "Rahul Sharma",
"department": "Engineering",
"email": "rahul@test.com",
"joining_date": "2024-01-10"
}
```

---

### Get All Employees

```
GET /employees
```

---

## Leave APIs

### Apply Leave

```
POST /leave/apply
```

Example Request

```json
{
"employee_id": 1,
"leave_type_id": 1,
"start_date": "2024-06-10",
"end_date": "2024-06-12"
}
```

---

### Get Employee Leaves

```
GET /leave/{employee_id}
```

---

### Approve or Reject Leave

```
PUT /leave/{leave_id}/status
```

Example Request

```json
{
"status": "approved"
}
```

---

# Business Rules Implemented

* Leave start date must not be after end date
* Leave type must exist before applying
* Leave requests default to **pending status**
* Leave status can be updated to **approved** or **rejected**

---

# Setup Instructions

## 1. Clone the Repository

```
git clone https://github.com/yourusername/employee-leave-api.git
cd employee-leave-api
```

---

## 2. Create Virtual Environment

```
python3 -m venv venv
source venv/bin/activate
```

---

## 3. Install Dependencies

```
pip install -r requirements.txt
```

---

## 4. Start SQL Server with Docker

```
docker run -e "ACCEPT_EULA=Y" \
-e "SA_PASSWORD=StrongPass@123" \
-p 1433:1433 \
--name sqlserver \
-d mcr.microsoft.com/mssql/server:2022-latest
```

---

## 5. Create Database

Using Azure Data Studio:

```
CREATE DATABASE LeaveManagement;
```

Create the required tables and insert leave types.

---

## 6. Run the API

```
uvicorn app.main:app --reload
```

---

# API Documentation

FastAPI automatically generates interactive API documentation.

Swagger UI:

```
http://127.0.0.1:8000/docs
```

---

# Example Workflow

1. Create an employee
2. Apply for leave
3. View employee leave history
4. Approve or reject the leave request

---

# Testing Database Changes

Open Azure Data Studio and run:

```
SELECT * FROM employees;
SELECT * FROM leave_requests;
```

---

# Future Improvements

* Leave balance calculation
* Pagination for employee list
* Filtering leaves by status
* Authentication and authorization
* Unit and integration tests
* Dockerized API deployment

---

# Author

Nikhil Srikar Mangalampalli
FastAPI + SQL Server API Project
