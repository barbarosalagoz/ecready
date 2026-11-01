import uuid
from decimal import Decimal

from app.routers.banks import make_state, read_state
from tests.conftest import DEMO, token_for


def onboard(client, headers, name="Northvale Independents", ec_ref=None):
    r = client.post("/auth/party", json={"name": name, "ec_ref": ec_ref}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_requires_auth_and_party(client):
    assert client.get("/transactions", headers={"Authorization": "Bearer nonsense"}).status_code == 401
    assert client.get("/auth/me", headers=DEMO).json()["party"] is None
    assert client.get("/transactions", headers=DEMO).status_code == 409


def test_full_demo_flow(client):
    onboard(client, DEMO, ec_ref="PP9999")
    assert client.post("/auth/party", json={"name": "Again"}, headers=DEMO).status_code == 409

    imported = client.post("/banks/connect", headers=DEMO).json()
    assert imported == {"redirect_url": None, "imported": 30}
    assert client.post("/banks/sync", headers=DEMO).json()["imported"] == 0  # idempotent

    review = client.get("/transactions", params={"needs_review": True}, headers=DEMO).json()
    assert [t["description"] for t in review] == ["PAYMENT 88213 KESTREL"]

    r = client.patch(f"/transactions/{review[0]['id']}", json={"ec_category": "media"}, headers=DEMO)
    assert r.json()["category_source"] == "manual"
    assert client.patch(f"/transactions/{review[0]['id']}", json={"ec_category": "bogus"},
                        headers=DEMO).status_code == 422

    q3 = client.post("/returns", json={"period_start": "2026-07-01", "period_end": "2026-09-30"}, headers=DEMO)
    assert q3.status_code == 201
    p = q3.json()["preview"]
    assert p["due_date"] == "2026-10-30"
    assert not p["is_nil_return"]
    assert [(d["donor"], Decimal(d["amount"])) for d in p["reportable_donations"]] == [
        ("Hargreave Holdings Ltd", Decimal("6000")), ("Hargreave Holdings Ltd", Decimal("6000"))]
    checks = {(c["donor"], Decimal(c["amount"])) for c in p["permissibility_checks"]}
    assert checks == {("Hargreave Holdings Ltd", Decimal("6000")), ("M Patel", Decimal("750")),
                      ("R Dunmore", Decimal("3000")), (None, Decimal("600"))}
    assert p["needs_review"] == 0
    assert Decimal(p["totals"]["membership_fees"]) == Decimal("3670")

    q4 = client.post("/returns", json={"period_start": "2026-10-01", "period_end": "2026-12-31"},
                     headers=DEMO).json()["preview"]
    assert sorted((d["donor"], Decimal(d["amount"])) for d in q4["reportable_donations"]) == [
        ("Hargreave Holdings Ltd", Decimal("2500")), ("R Dunmore", Decimal("3000")), ("R Dunmore", Decimal("9000"))]

    return_id = q3.json()["id"]
    pdf = client.get(f"/returns/{return_id}/pdf", headers=DEMO)
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    filed = client.post(f"/returns/{return_id}/filed", json={"ec_submission_ref": "PEF-123"}, headers=DEMO).json()
    assert filed["status"] == "filed"
    assert len(client.get("/returns", headers=DEMO).json()) == 2


def test_parties_cannot_see_each_others_data(client):
    alice, bob = token_for(uuid.uuid4()), token_for(uuid.uuid4())
    onboard(client, alice, "Party A")
    onboard(client, bob, "Party B")
    client.post("/banks/connect", headers=alice)
    txn = client.get("/transactions", headers=alice).json()[0]
    ret = client.post("/returns", json={"period_start": "2026-07-01", "period_end": "2026-09-30"},
                      headers=alice).json()

    assert client.get("/transactions", headers=bob).json() == []
    assert client.patch(f"/transactions/{txn['id']}", json={"ec_category": "media"}, headers=bob).status_code == 404
    assert client.get(f"/returns/{ret['id']}", headers=bob).status_code == 404
    assert client.get(f"/returns/{ret['id']}/pdf", headers=bob).status_code == 404
    bob_return = client.post("/returns", json={"period_start": "2026-07-01", "period_end": "2026-09-30"},
                             headers=bob).json()["preview"]
    assert bob_return["is_nil_return"] and bob_return["reportable_donations"] == []


def test_oauth_state_is_signed():
    party_id = uuid.uuid4()
    assert read_state(make_state(party_id)) == party_id
    state = make_state(party_id)
    try:
        read_state(state[:-2] + ("aa" if not state.endswith("aa") else "bb"))
        raise AssertionError("tampered state accepted")
    except Exception as e:
        assert "tampered" not in str(e)


def test_bank_callback_rejects_bad_state(client):
    r = client.get("/banks/callback", params={"code": "x", "state": "forged"}, follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].endswith("bank_error=invalid_state")
