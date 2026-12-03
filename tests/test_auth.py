from sqlalchemy import text

from app.core.seed import seed_all
from tests.conftest import ADMIN, EMPLOYEE, auth_headers, login


def test_seeded_admin_and_employee_can_log_in_with_their_roles(client):
    admin = client.get("/auth/me", headers=auth_headers(client, *ADMIN))
    employee = client.get("/auth/me", headers=auth_headers(client, *EMPLOYEE))
    assert admin.status_code == 200 and admin.json()["role"] == "admin"
    assert employee.status_code == 200 and employee.json()["role"] == "employee"
    assert employee.json()["name"] == "Alice"


def test_at_least_three_admins_are_seeded(client):
    for n in (1, 2, 3):
        assert login(client, f"admin{n}@example.com", "admin123").status_code == 200


def test_login_is_case_and_whitespace_insensitive_on_email(client):
    assert login(client, "  ALICE@Example.com ", "employee123").status_code == 200


def test_wrong_password_and_unknown_email_get_the_same_generic_error(client):
    wrong_pw = login(client, EMPLOYEE[0], "nope")
    unknown = login(client, "ghost@example.com", "employee123")
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json()


def test_login_response_never_contains_password_material(client):
    body = login(client, *EMPLOYEE).text.lower()
    assert "employee123" not in body and "password" not in body


def test_passwords_are_stored_hashed(session_factory):
    with session_factory() as db:
        hashes = [r[0] for r in db.execute(text("select password_hash from users"))]
    assert hashes and all("123" not in h and h.startswith("$2") for h in hashes)


def test_me_requires_login(client):
    assert client.get("/auth/me").status_code == 401


def test_invalid_token_is_rejected(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer garbage"})
    assert r.status_code == 401


def test_categories_endpoint_requires_login(client):
    assert client.get("/categories").status_code == 401


def test_seeding_creates_the_three_categories_and_is_idempotent(client, session_factory):
    with session_factory() as db:
        seed_all(db)
        seed_all(db)
    headers = auth_headers(client, *EMPLOYEE)
    cats = {c["name"]: c["default_yearly_limit"] for c in client.get("/categories", headers=headers).json()}
    assert cats == {
        "Health and fitness": 15000,
        "Learning": 80000,
        "Telephone reimbursement": 15000,
    }
    with session_factory() as db:
        assert db.execute(text("select count(*) from users")).scalar() == 5
