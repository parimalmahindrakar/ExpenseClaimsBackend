from sqlalchemy import text

from tests.conftest import ADMIN, EMPLOYEE, auth_headers, login

NEW = {"name": "Carol", "email": "carol@example.com", "password": "carol-pass-1"}


async def signup(client, **overrides):
    return await client.post("/auth/signup", json={**NEW, **overrides})


async def test_signup_creates_an_employee_who_is_logged_in(client):
    r = await signup(client)
    assert r.status_code == 201
    assert r.json()["role"] == "employee"
    me = await client.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.json()["name"] == "Carol" and me.json()["email"] == "carol@example.com"


async def test_new_employee_can_log_in_with_their_password(client):
    await signup(client)
    assert (await login(client, NEW["email"], NEW["password"])).status_code == 200


async def test_signup_never_creates_an_admin_even_if_asked(client):
    r = await signup(client, role="admin")
    assert r.status_code == 201 and r.json()["role"] == "employee"


async def test_duplicate_email_is_refused(client):
    await signup(client)
    r = await signup(client, name="Other")
    assert r.status_code == 409


async def test_duplicate_email_is_refused_ignoring_case_and_whitespace(client):
    await signup(client)
    assert (await signup(client, email="  CAROL@Example.COM ")).status_code == 409


async def test_signing_up_with_a_seeded_email_is_refused(client):
    assert (await signup(client, email=ADMIN[0])).status_code == 409


async def test_a_refused_signup_leaves_the_original_account_untouched(client, session_factory):
    await signup(client)
    await signup(client, name="Impostor", password="impostor-pass-1")
    assert (await login(client, NEW["email"], NEW["password"])).status_code == 200
    assert (await login(client, NEW["email"], "impostor-pass-1")).status_code == 401
    async with session_factory() as db:
        count = (await db.execute(text("select count(*) from users where email = 'carol@example.com'"))).scalar()
    assert count == 1


async def test_signup_response_never_contains_the_password(client):
    r = await signup(client)
    assert NEW["password"] not in r.text


async def test_signup_validates_input(client):
    assert (await signup(client, name="")).status_code == 422
    assert (await signup(client, name="   ")).status_code == 422
    assert (await signup(client, email="not-an-email")).status_code == 422
    assert (await signup(client, password="short")).status_code == 422


async def test_signup_stores_the_password_hashed(client, session_factory):
    await signup(client)
    async with session_factory() as db:
        stored = (await db.execute(text("select password_hash from users where email = 'carol@example.com'"))).scalar()
    assert stored != NEW["password"] and stored.startswith("$2")


async def test_signup_does_not_require_login(client):
    assert (await signup(client)).status_code == 201
