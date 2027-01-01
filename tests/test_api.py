import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app import auth, models
from app.database import Base, get_db
from app.main import app

PASSWORD = "correct-horse"
# Hashed once, because password hashing is slow on purpose.
PASSWORD_HASH = auth.hash_password(PASSWORD)


@pytest.fixture
def client(tmp_path):
    # TEST_DATABASE_URL must point at a throwaway database: its tables are dropped.
    engine = create_engine(os.getenv("TEST_DATABASE_URL") or f"sqlite:///{tmp_path}/test.db")
    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", lambda c, _: c.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False)
    with session() as db:
        db.add(models.LeaveType(type_name="Sick", max_days_per_year=5))
        db.commit()
        for name, role in [("boss", "manager"), ("asha", "employee"), ("ravi", "employee")]:
            db.add(
                models.Employee(
                    name=name,
                    department="IT",
                    email=f"{name}@example.com",
                    joining_date=date(2025, 1, 6),
                    password_hash=PASSWORD_HASH,
                    role=role,
                )
            )
            db.commit()

    def override():
        with session() as db:
            yield db

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


def sign_in(client, name):
    response = client.post("/auth/login", data={"username": f"{name}@example.com", "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def apply(client, who, start, end, leave_type_id=1):
    body = {"leave_type_id": leave_type_id, "start_date": start, "end_date": end}
    return client.post("/leave/apply", json=body, headers=sign_in(client, who))


def decide(client, who, leave_id, status):
    return client.put(f"/leave/{leave_id}/status", json={"status": status}, headers=sign_in(client, who))


def balance(client, year=2026):
    return client.get(f"/leave/2/balance?year={year}", headers=sign_in(client, "asha")).json()[0]


@pytest.mark.parametrize("path", ["/employees", "/leave", "/leave/2", "/leave/2/balance", "/leave-types"])
def test_reading_needs_sign_in(client, path):
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_wrong_password_and_unknown_email_look_the_same(client):
    wrong = client.post("/auth/login", data={"username": "asha@example.com", "password": "nope"})
    unknown = client.post("/auth/login", data={"username": "x@example.com", "password": "nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_employee_cannot_use_manager_routes(client):
    headers = sign_in(client, "asha")
    assert client.get("/employees", headers=headers).status_code == 403
    assert client.get("/leave", headers=headers).status_code == 403
    assert client.post("/employee", json={}, headers=headers).status_code == 403
    leave_id = apply(client, "ravi", "2026-03-02", "2026-03-02").json()["id"]
    assert decide(client, "asha", leave_id, "approved").status_code == 403


def test_employee_sees_only_their_own_leave(client):
    headers = sign_in(client, "asha")
    assert client.get("/leave/2", headers=headers).status_code == 200
    assert client.get("/leave/3", headers=headers).status_code == 403
    assert client.get("/leave/3/balance", headers=headers).status_code == 403


def test_manager_creates_employee_without_exposing_password(client):
    body = {
        "name": "Mina",
        "department": "HR",
        "email": "Mina@Example.com",
        "joining_date": "2026-01-05",
        "password": PASSWORD,
    }
    headers = sign_in(client, "boss")
    created = client.post("/employee", json=body, headers=headers)
    assert created.status_code == 201
    assert "password" not in created.text
    assert sign_in(client, "mina")
    assert client.post("/employee", json=body, headers=headers).status_code == 409
    assert client.post("/employee", json={**body, "email": "not-an-email"}, headers=headers).status_code == 422


def test_balance_counts_working_days_through_the_whole_workflow(client):
    # Friday to Monday is two working days.
    leave = apply(client, "asha", "2026-03-06", "2026-03-09")
    assert leave.status_code == 201 and leave.json()["status"] == "pending"
    assert (balance(client)["pending"], balance(client)["remaining"]) == (2, 3)

    approved = decide(client, "boss", leave.json()["id"], "approved")
    assert approved.json()["status"] == "approved" and approved.json()["decided_by"] == 1
    assert (balance(client)["approved"], balance(client)["remaining"]) == (2, 3)


def test_rejected_leave_returns_the_days_and_frees_the_dates(client):
    leave_id = apply(client, "asha", "2026-03-02", "2026-03-06").json()["id"]
    decide(client, "boss", leave_id, "rejected")
    assert balance(client)["remaining"] == 5
    assert apply(client, "asha", "2026-03-02", "2026-03-06").status_code == 201


def test_cannot_take_more_than_the_allowance(client):
    assert apply(client, "asha", "2026-02-02", "2026-06-30").status_code == 409
    assert apply(client, "asha", "2026-03-02", "2026-03-06").status_code == 201
    refused = apply(client, "asha", "2026-04-01", "2026-04-01")
    assert refused.status_code == 409 and "0 days left" in refused.json()["detail"]


def test_leave_across_new_year_uses_each_years_allowance(client):
    # Monday 28 December to Tuesday 5 January: four days in 2026, three in 2027.
    assert apply(client, "asha", "2026-12-28", "2027-01-05").status_code == 201
    assert balance(client, 2026)["remaining"] == 1
    assert balance(client, 2027)["remaining"] == 2


def test_overlapping_leave_is_refused(client):
    assert apply(client, "asha", "2026-03-02", "2026-03-03").status_code == 201
    assert apply(client, "asha", "2026-03-03", "2026-03-04").status_code == 409
    assert apply(client, "ravi", "2026-03-03", "2026-03-04").status_code == 201


@pytest.mark.parametrize(
    "start, end, leave_type_id, status",
    [
        ("2026-03-05", "2026-03-02", 1, 400),  # ends before it starts
        ("2026-03-07", "2026-03-08", 1, 400),  # weekend only
        ("2025-01-03", "2025-01-06", 1, 400),  # before joining
        ("2026-01-01", "9999-12-31", 1, 400),  # unreasonably long
        ("2026-03-02", "2026-03-02", 99, 404),  # unknown leave type
    ],
)
def test_invalid_requests(client, start, end, leave_type_id, status):
    assert apply(client, "asha", start, end, leave_type_id).status_code == status


def test_decisions_are_final_and_never_your_own(client):
    leave_id = apply(client, "asha", "2026-03-02", "2026-03-02").json()["id"]
    assert decide(client, "boss", leave_id, "banana").status_code == 422
    assert decide(client, "boss", leave_id, "approved").status_code == 200
    assert decide(client, "boss", leave_id, "rejected").status_code == 409
    assert decide(client, "boss", 99, "approved").status_code == 404
    own = apply(client, "boss", "2026-03-02", "2026-03-02").json()["id"]
    assert decide(client, "boss", own, "approved").status_code == 403


def test_manager_lists_pending_requests(client):
    first = apply(client, "asha", "2026-03-02", "2026-03-02").json()["id"]
    second = apply(client, "ravi", "2026-03-02", "2026-03-02").json()["id"]
    decide(client, "boss", first, "approved")
    pending = client.get("/leave?status=pending", headers=sign_in(client, "boss")).json()
    assert [leave["id"] for leave in pending] == [second]


def test_simultaneous_requests_cannot_overspend(client):
    headers = sign_in(client, "asha")

    def send(day):
        body = {"leave_type_id": 1, "start_date": f"2026-03-{day:02}", "end_date": f"2026-03-{day + 2:02}"}
        return client.post("/leave/apply", json=body, headers=headers).status_code

    # Three days each against an allowance of five, so only one can succeed.
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(send, [2, 9, 16, 23]))
    assert sorted(codes) == [201, 409, 409, 409]
