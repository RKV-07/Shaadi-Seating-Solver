import json

import boto3
import pytest
from moto import mock_aws

import store
from local import create_table, handler, to_lambda_event

CSV = """name,family,side,accessible
Mamaji,Mama,bride,
Mamiji,Mama,bride,
Chachaji,Chacha,bride,
Chachiji,Chacha,bride,
Nani,,bride,
"""
TABLES = [{"tableId": "T1", "capacity": 4, "tags": ["Near Gate"]},
          {"tableId": "T2", "capacity": 4, "tags": ["heater"]}]
RULES = [{"type": "APART", "groupIds": ["g_mama", "g_chacha"], "hard": True},
         {"type": "NEAR", "groupIds": ["solo_nani"], "tag": "heater", "hard": False}]


@pytest.fixture
def call():
    """Calls the API exactly as API Gateway would, against a fake DynamoDB."""
    with mock_aws():
        store._table = store._s3 = None
        create_table()

        def send(method, path, body=None, token=None):
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            raw = body if isinstance(body, str) else json.dumps(body or {})
            reply = handler(to_lambda_event(method, path, headers, raw), None)
            return reply["statusCode"], json.loads(reply["body"])

        yield send
        store._table = store._s3 = None


@pytest.fixture
def wedding(call):
    _, made = call("POST", "/events", {"name": "Ananya weds Arjun"})

    def send(method, path, body=None):
        return call(method, f"/events/{made['eventId']}{path}", body, made["editToken"])

    assert send("PUT", "/guests", {"csv": CSV})[0] == 200
    assert send("PUT", "/tables", {"tables": TABLES})[0] == 200
    assert send("PUT", "/rules", {"rules": RULES})[0] == 200
    return send


def test_whole_story(wedding):
    status, first = wedding("POST", "/plans", {"mode": "fresh"})
    assert (status, first["version"], first["anchorVersion"]) == (201, 1, None)
    assert all(r["status"] == "kept" for r in first["ruleReport"])

    # Lock Nani, then a late family arrives. The lock must survive the re-import.
    assert wedding("PATCH", "/groups/solo_nani", {"locked": True})[1]["locked"] is True
    late = CSV + "Rohit,Sharma,groom,\nNeha,Sharma,groom,\n"
    assert wedding("PUT", "/guests", {"csv": late})[0] == 200
    status, second = wedding("POST", "/plans", {"mode": "replan"})
    assert (status, second["version"], second["anchorVersion"]) == (201, 2, 1)
    assert second["assignments"]["solo_nani"] == first["assignments"]["solo_nani"]
    assert second["diff"]["headline"] == "0 guests moved, 1 place card to reprint"

    _, event = wedding("GET", "")
    assert event["plan"] == second and "editTokenHash" not in event
    assert wedding("GET", "/plans/1")[1] == first  # old versions never change


def test_token_is_required(call):
    _, made = call("POST", "/events", {"name": "A"})
    path = f"/events/{made['eventId']}"
    assert call("GET", path)[0] == 401
    assert call("GET", path, token="wrong")[0] == 401
    assert call("GET", "/events/nope", token=made["editToken"])[0] == 401
    assert call("GET", path, token=made["editToken"])[0] == 200


def test_impossible_plan_says_why_and_saves_nothing(wedding):
    wedding("PUT", "/tables", {"tables": TABLES[:1]})
    status, body = wedding("POST", "/plans", {"mode": "fresh"})
    assert status == 422 and "5 guests but only 4 seats" in body["blockers"][0]
    assert wedding("GET", "")[1]["plan"] is None


def test_removed_family_disappears_and_its_rule_is_harmless(wedding):
    wedding("PUT", "/guests", {"csv": "name,family\nMamaji,Mama"})
    assert [g["groupId"] for g in wedding("GET", "")[1]["groups"]] == ["g_mama"]
    assert wedding("POST", "/plans", {})[0] == 201


def test_names_in_hindi_tabs_and_repeats(wedding):
    status, body = wedding("PUT", "/guests", {"csv": "Name\tFamily\nकमला\tशर्मा\nकमला\tशर्मा\nRohit\t\nRohit\t"})
    assert status == 200
    assert [len(g["guests"]) for g in body["groups"]] == [2, 1, 1]
    ids = [p["guestId"] for g in body["groups"] for p in g["guests"]]
    assert len(set(ids)) == 4
    assert wedding("POST", "/plans", {})[0] == 201


@pytest.mark.parametrize("method, path, body", [
    ("PUT", "/guests", {"csv": "Mamaji,Mama"}),
    ("PUT", "/guests", {"csv": "name,family\n,Mama"}),
    ("PUT", "/guests", "not json"),
    ("PUT", "/guests", "[]"),
    ("PUT", "/tables", {"tables": [{"tableId": "T1", "capacity": 0}]}),
    ("PUT", "/tables", {"tables": [TABLES[0], TABLES[0]]}),
    ("PUT", "/rules", {"rules": [{"type": "APART", "groupIds": ["g_mama"]}]}),
    ("PUT", "/rules", {"rules": [{"type": "APART", "groupIds": ["g_mama", "g_ghost"]}]}),
    ("PUT", "/rules", {"rules": [{"type": "NEAR", "groupIds": ["g_mama"]}]}),
    ("PUT", "/rules", {"rules": [{"type": "LOCK", "groupIds": ["g_mama"]}]}),
    ("PATCH", "/groups/g_mama", {"locked": "yes"}),
    ("POST", "/plans", {"mode": "replan"}),
    ("POST", "/plans", {"mode": "magic"}),
])
def test_bad_input_is_a_clear_400(wedding, method, path, body):
    status, reply = wedding(method, path, body)
    assert status == 400 and reply["error"]


def test_missing_things_are_404(wedding):
    assert wedding("PATCH", "/groups/g_ghost", {"locked": True})[0] == 404
    assert wedding("GET", "/plans/9")[0] == 404
    assert wedding("GET", "/plans/abc")[0] == 404


def published(public_id):
    obj = boto3.client("s3").get_object(Bucket="local-site", Key=f"w/{public_id}/seats.json")
    return obj, json.loads(obj["Body"].read())


def test_publish(wedding):
    assert wedding("POST", "/publish")[1] == {"error": "Make a plan before publishing"}
    _, plan = wedding("POST", "/plans", {"mode": "fresh"})
    public_id = wedding("GET", "")[1]["publicId"]

    status, reply = wedding("POST", "/publish")
    assert (status, reply["version"], reply["guests"]) == (200, 1, 5)
    assert reply["finderUrl"] == f"http://127.0.0.1:8080/find.html?e={public_id}"

    obj, data = published(public_id)
    assert data["event"] == "Ananya weds Arjun"
    assert [s["name"] for s in data["seats"]] == ["Chachaji", "Chachiji", "Mamaji", "Mamiji", "Nani"]
    assert {s["name"]: s["table"] for s in data["seats"]}["Nani"] == plan["assignments"]["solo_nani"]
    assert set(data["seats"][0]) == {"name", "table"}  # nothing private leaks into the public file
    assert obj["CacheControl"] == "public, max-age=60"

    # A late family has no table until the next plan, so publishing must refuse.
    wedding("PUT", "/guests", {"csv": CSV + "Rohit,Sharma,groom,\n"})
    status, reply = wedding("POST", "/publish")
    assert status == 400 and "Sharma" in reply["error"]


def test_publish_needs_the_token(call):
    _, made = call("POST", "/events", {"name": "X"})
    assert call("POST", f"/events/{made['eventId']}/publish")[0] == 401
