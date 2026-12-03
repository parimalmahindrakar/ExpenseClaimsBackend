from sqlalchemy import text

from tests.conftest import ADMIN, EMPLOYEE, auth_headers

DEFAULTS = {"Health and fitness": 15000, "Learning": 80000, "Telephone reimbursement": 15000}
NEW = {"name": "Carol", "email": "carol@example.com", "password": "carol-pass-1"}


async def new_employee_headers(client):
    token = (await client.post("/auth/signup", json=NEW)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def by_category(response):
    return {row["category_name"]: row for row in response.json()}


async def test_new_employee_gets_the_three_category_limits(client):
    r = await client.get("/limits", headers=await new_employee_headers(client))
    assert r.status_code == 200
    rows = by_category(r)
    assert {name: row["yearly_limit"] for name, row in rows.items()} == DEFAULTS


async def test_remaining_limit_equals_the_yearly_limit_before_any_claim(client):
    r = await client.get("/limits", headers=await new_employee_headers(client))
    assert all(row["remaining_limit"] == row["yearly_limit"] for row in r.json())


async def test_seeded_demo_employee_has_limits_too(client):
    r = await client.get("/limits", headers=await auth_headers(client, *EMPLOYEE))
    assert {n: row["yearly_limit"] for n, row in by_category(r).items()} == DEFAULTS


async def test_limits_are_a_copy_not_a_live_view_of_the_category_default(client, session_factory):
    headers = await new_employee_headers(client)
    async with session_factory() as db:
        await db.execute(text("update categories set default_yearly_limit = 1 where name = 'Learning'"))
        await db.commit()
    r = await client.get("/limits", headers=headers)
    assert by_category(r)["Learning"]["yearly_limit"] == 80000


async def test_each_employee_sees_only_their_own_limits(client, session_factory):
    carol = await new_employee_headers(client)
    async with session_factory() as db:
        await db.execute(text(
            "update limits set yearly_limit = 123 where user_id = "
            "(select id from users where email = 'carol@example.com') and category_id = "
            "(select id from categories where name = 'Learning')"
        ))
        await db.commit()
    alice = await client.get("/limits", headers=await auth_headers(client, *EMPLOYEE))
    mine = await client.get("/limits", headers=carol)
    assert by_category(alice)["Learning"]["yearly_limit"] == 80000
    assert by_category(mine)["Learning"]["yearly_limit"] == 123
    assert len(alice.json()) == len(mine.json()) == 3


async def test_signup_creates_exactly_three_limits(client, session_factory):
    await new_employee_headers(client)
    async with session_factory() as db:
        n = (await db.execute(text(
            "select count(*) from limits where user_id = (select id from users where email = 'carol@example.com')"
        ))).scalar()
    assert n == 3


async def test_reseeding_does_not_duplicate_limits(client, session_factory):
    from app.core.seed import seed_all
    async with session_factory() as db:
        await seed_all(db)
        await seed_all(db)
        n = (await db.execute(text("select count(*) from limits"))).scalar()
    assert n == 6  # 2 seeded employees x 3 categories


async def test_admin_cannot_use_employee_limit_endpoints(client):
    r = await client.get("/limits", headers=await auth_headers(client, *ADMIN))
    assert r.status_code == 403


async def test_limits_require_login(client):
    assert (await client.get("/limits")).status_code == 401
