import asyncio

from tests.conftest import ADMIN, EMPLOYEE, auth_headers

CAROL = {"name": "Carol", "email": "carol@example.com", "password": "carol-pass-1"}


async def carol_headers(client):
    token = (await client.post("/auth/signup", json=CAROL)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def category_ids(client, headers):
    rows = (await client.get("/categories", headers=headers)).json()
    return {row["name"]: row["id"] for row in rows}


async def submit(client, headers, category_id, amount, description="Gym membership", **extra):
    body = {"category_id": category_id, "amount": amount, "description": description, **extra}
    return await client.post("/claims", json=body, headers=headers)


async def remaining(client, headers):
    rows = (await client.get("/limits", headers=headers)).json()
    return {row["category_name"]: row["remaining_limit"] for row in rows}


# --- submitting -----------------------------------------------------------------------------


async def test_employee_submits_a_pending_claim(client):
    h = await carol_headers(client)
    cats = await category_ids(client, h)
    r = await submit(client, h, cats["Learning"], 2500, "Python course")
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "pending"
    assert body["amount"] == 2500
    assert body["description"] == "Python course"
    assert body["category_name"] == "Learning"
    assert body["category_id"] == cats["Learning"]


async def test_pending_claim_reduces_the_remaining_limit_of_that_category_only(client):
    h = await carol_headers(client)
    cats = await category_ids(client, h)
    await submit(client, h, cats["Learning"], 2500)
    assert await remaining(client, h) == {
        "Health and fitness": 15000,
        "Learning": 77500,
        "Telephone reimbursement": 15000,
    }


async def test_description_is_trimmed(client):
    h = await carol_headers(client)
    cats = await category_ids(client, h)
    r = await submit(client, h, cats["Learning"], 100, "  Book  ")
    assert r.json()["description"] == "Book"


# --- validation -----------------------------------------------------------------------------


async def test_amount_must_be_a_whole_rupee_of_at_least_one(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Learning"]
    for bad in (0, -5, 10.5, "abc", None, True):
        r = await submit(client, h, cid, bad)
        assert r.status_code == 422, f"amount {bad!r} should be refused"
    assert (await submit(client, h, cid, 1)).status_code == 201


async def test_amount_is_required(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Learning"]
    r = await client.post("/claims", json={"category_id": cid, "description": "x"}, headers=h)
    assert r.status_code == 422


async def test_description_is_required(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Learning"]
    assert (await submit(client, h, cid, 100, "")).status_code == 422
    assert (await submit(client, h, cid, 100, "   ")).status_code == 422
    r = await client.post("/claims", json={"category_id": cid, "amount": 100}, headers=h)
    assert r.status_code == 422


async def test_unknown_category_is_refused(client):
    h = await carol_headers(client)
    assert (await submit(client, h, 9999, 100)).status_code == 404


async def test_a_refused_claim_is_not_recorded_or_counted(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Health and fitness"]
    await submit(client, h, cid, 99999)
    assert (await client.get("/claims", headers=h)).json() == []
    assert (await remaining(client, h))["Health and fitness"] == 15000


# --- limit rule -----------------------------------------------------------------------------


async def test_claim_over_the_remaining_limit_is_refused(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Health and fitness"]
    r = await submit(client, h, cid, 15001)
    assert r.status_code == 422
    assert "remaining" in r.json()["detail"].lower()


async def test_claim_exactly_equal_to_the_remaining_limit_is_accepted(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Health and fitness"]
    assert (await submit(client, h, cid, 15000)).status_code == 201
    assert (await remaining(client, h))["Health and fitness"] == 0
    assert (await submit(client, h, cid, 1)).status_code == 422


async def test_pending_claims_add_up_against_the_limit(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Health and fitness"]
    assert (await submit(client, h, cid, 10000)).status_code == 201
    assert (await submit(client, h, cid, 5001)).status_code == 422
    assert (await submit(client, h, cid, 5000)).status_code == 201


async def test_one_categorys_claims_do_not_use_up_another_categorys_limit(client):
    h = await carol_headers(client)
    cats = await category_ids(client, h)
    await submit(client, h, cats["Health and fitness"], 15000)
    assert (await submit(client, h, cats["Telephone reimbursement"], 15000)).status_code == 201


async def test_one_employees_claims_do_not_use_up_another_employees_limit(client):
    carol = await carol_headers(client)
    alice = await auth_headers(client, *EMPLOYEE)
    cid = (await category_ids(client, carol))["Health and fitness"]
    await submit(client, carol, cid, 15000)
    assert (await submit(client, alice, cid, 15000)).status_code == 201


async def test_two_simultaneous_claims_cannot_together_exceed_the_limit(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Health and fitness"]
    results = await asyncio.gather(*(submit(client, h, cid, 10000) for _ in range(4)))
    codes = sorted(r.status_code for r in results)
    assert codes == [201, 422, 422, 422]
    assert (await remaining(client, h))["Health and fitness"] == 5000


# --- history --------------------------------------------------------------------------------


async def test_history_lists_own_claims_newest_first(client):
    h = await carol_headers(client)
    cats = await category_ids(client, h)
    for desc in ("first", "second", "third"):
        await submit(client, h, cats["Learning"], 100, desc)
    r = await client.get("/claims", headers=h)
    assert r.status_code == 200
    assert [c["description"] for c in r.json()] == ["third", "second", "first"]
    assert all(c["status"] == "pending" for c in r.json())


async def test_history_shows_category_amount_description_and_status(client):
    h = await carol_headers(client)
    cats = await category_ids(client, h)
    await submit(client, h, cats["Telephone reimbursement"], 799, "Phone bill")
    [claim] = (await client.get("/claims", headers=h)).json()
    assert claim["category_name"] == "Telephone reimbursement"
    assert claim["amount"] == 799
    assert claim["description"] == "Phone bill"
    assert claim["status"] == "pending"
    assert claim["created_at"]


async def test_an_employee_never_sees_another_employees_claims(client):
    carol = await carol_headers(client)
    alice = await auth_headers(client, *EMPLOYEE)
    cats = await category_ids(client, carol)
    await submit(client, carol, cats["Learning"], 100, "carol's claim")
    await submit(client, alice, cats["Learning"], 200, "alice's claim")
    assert [c["description"] for c in (await client.get("/claims", headers=carol)).json()] == ["carol's claim"]
    assert [c["description"] for c in (await client.get("/claims", headers=alice)).json()] == ["alice's claim"]


async def test_claim_always_belongs_to_the_logged_in_employee(client):
    carol = await carol_headers(client)
    alice = await auth_headers(client, *EMPLOYEE)
    cid = (await category_ids(client, carol))["Learning"]
    alice_id = (await client.get("/auth/me", headers=alice)).json()["id"]
    await submit(client, carol, cid, 100, "mine", user_id=alice_id)
    assert len((await client.get("/claims", headers=carol)).json()) == 1
    assert (await client.get("/claims", headers=alice)).json() == []


async def test_status_cannot_be_chosen_by_the_employee(client):
    h = await carol_headers(client)
    cid = (await category_ids(client, h))["Learning"]
    r = await submit(client, h, cid, 100, status="approved")
    assert r.json()["status"] == "pending"


# --- access ---------------------------------------------------------------------------------


async def test_admin_cannot_submit_or_list_own_claims(client):
    h = await auth_headers(client, *ADMIN)
    cats = await category_ids(client, h)
    assert (await submit(client, h, cats["Learning"], 100)).status_code == 403
    assert (await client.get("/claims", headers=h)).status_code == 403


async def test_claims_require_login(client):
    assert (await client.get("/claims")).status_code == 401
    r = await client.post("/claims", json={"category_id": 1, "amount": 1, "description": "x"})
    assert r.status_code == 401
