# Employee Leave API

[![CI](https://github.com/mnikhilsrikar2512/employee-leave-api/actions/workflows/ci.yml/badge.svg)](https://github.com/mnikhilsrikar2512/employee-leave-api/actions/workflows/ci.yml)

A REST API for leave requests. Employees apply and see what they have left. Managers approve or reject.

Built with FastAPI, SQLAlchemy and Pydantic. Runs on SQL Server, or on SQLite with nothing to install.

## The rules it enforces

- **Allowance:** a request cannot use more days than the leave type has left that year. Pending requests count, so the same days cannot be promised twice.
- **Working days:** only Monday to Friday are counted. Leave across New Year uses each year's own allowance.
- **No overlaps:** an employee cannot hold two requests for the same date. Rejected requests free their dates.
- **Sensible dates:** leave cannot end before it starts, start before the joining date, or cover only a weekend.
- **Final decisions:** a pending request is approved or rejected once, never by the person who asked.
- **Safe under load:** two requests sent at the same moment cannot overspend an allowance.

Public holidays are counted as working days, because there is no holiday calendar yet.

## Who can do what

| Endpoint | Employee | Manager |
| --- | --- | --- |
| `POST /auth/login` | yes | yes |
| `GET /leave-types` | yes | yes |
| `POST /leave/apply` | for themselves | for themselves |
| `GET /leave/{employee_id}` | own only | anyone |
| `GET /leave/{employee_id}/balance?year=2026` | own only | anyone |
| `GET /leave?status=pending` | no | yes |
| `PUT /leave/{leave_id}/status` | no | yes, except their own |
| `POST /employee`, `GET /employees` | no | yes |

Passwords are hashed with scrypt. Sign-in returns a token that lasts eight hours.

## Run it

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m app.setup
uvicorn app.main:app --reload
```

`app.setup` creates the tables, three leave types and the first manager. Open http://127.0.0.1:8000/docs, choose **Authorize** and sign in with the manager's email and password.

To use SQL Server, copy `.env.example` to `.env` and set `DATABASE_URL`. Set `JWT_SECRET` as well when you run it on a server.

## Try it

```bash
TOKEN=$(curl -s localhost:8000/auth/login -d "username=EMAIL&password=PASSWORD" | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")

curl localhost:8000/leave/apply -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"leave_type_id": 1, "start_date": "2027-03-01", "end_date": "2027-03-03"}'

curl "localhost:8000/leave/1/balance?year=2027" -H "Authorization: Bearer $TOKEN"
```

Asking for more than is left returns:

```json
{"detail": "Casual leave has 9 days left in 2027, but 10 were requested"}
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests use a temporary SQLite database and cover every rule above, including simultaneous requests. GitHub runs them on SQLite and on SQL Server.

## Layout

```
app/main.py       application and error handling
app/auth.py       password hashing, tokens and role checks
app/crud.py       leave rules and database work
app/models.py     tables
app/schemas.py    request and response shapes
app/setup.py      first-time setup
app/routers/      endpoints
```
