"""The Lambda entry point. API Gateway turns each HTTP request into an `event` dict."""
import base64
import hashlib
import hmac
import json
import re
from pathlib import Path
import secrets

import rules_ai
import store
from engine import solve
from routes import ROUTES
from validate import ApiError, is_whole, need, parse_guests, parse_rules, parse_tables, text


def health(_):
    return 200, {"ok": True}


def create_event(req):
    event_id, token, public_id = (secrets.token_urlsafe(16) for _ in range(3))
    meta = {
        "eventId": event_id,
        "name": text(req["body"].get("name"), "Event name"),
        "publicId": public_id,
        "editTokenHash": hash_token(token),  # a leaked database doesn't leak the tokens
        "currentVersion": 0,
        "lastVersion": 0,
    }
    store.create_event(event_id, meta)
    return 201, {"eventId": event_id, "editToken": token, "publicId": public_id}


def get_event(req):
    event_id, meta = req["event_id"], req["meta"]
    return 200, {
        "eventId": event_id, "name": meta["name"], "publicId": meta["publicId"],
        "currentVersion": meta["currentVersion"],
        "groups": store.load_items(event_id, "GROUP"),
        "tables": store.load_items(event_id, "TABLE"),
        "rules": store.load_items(event_id, "RULE"),
        "plan": store.get_plan(event_id, meta["currentVersion"]),
    }


def put_guests(req):
    groups = parse_guests(req["body"].get("csv"))
    # Re-importing the list with one more family must not lose the locks.
    old = {g["groupId"]: g for g in store.load_items(req["event_id"], "GROUP")}
    for g in groups:
        if g["groupId"] in old:
            g["locked"] = old[g["groupId"]]["locked"]
            g["needsAccessible"] = old[g["groupId"]]["needsAccessible"]
    store.replace_items(req["event_id"], "GROUP", "groupId", groups)
    return 200, {"groups": groups}


def put_tables(req):
    tables = parse_tables(req["body"].get("tables"))
    store.replace_items(req["event_id"], "TABLE", "tableId", tables)
    return 200, {"tables": tables}


def put_rules(req):
    group_ids = {g["groupId"] for g in store.load_items(req["event_id"], "GROUP")}
    rules = parse_rules(req["body"].get("rules"), group_ids)
    store.replace_items(req["event_id"], "RULE", "ruleId", rules)
    return 200, {"rules": rules}


def parse_rules_text(req):
    """Plain words in, proposed rules out. Nothing is saved: Priya confirms, then PUT /rules saves."""
    words = req["body"].get("text")
    # Not text(): it squeezes newlines, and one rule per line is how people write lists.
    need(isinstance(words, str) and words.strip(), "Rule text is missing")
    need(len(words) <= rules_ai.MAX_TEXT, f"Rule text is too long (at most {rules_ai.MAX_TEXT} characters)")
    groups = store.load_items(req["event_id"], "GROUP")
    need(groups, "Add guests first, so the rules can name their families")
    tags = {t for table in store.load_items(req["event_id"], "TABLE") for t in table["tags"]}
    return 200, rules_ai.parse(words, groups, tags)


def patch_group(req):
    changes = {k: v for k, v in req["body"].items() if k in ("locked", "needsAccessible")}
    need(changes and all(isinstance(v, bool) for v in changes.values()),
         "Send locked or needsAccessible as true or false")
    group = store.update_group(req["event_id"], req["params"]["gid"], changes)
    if group is None:
        raise ApiError(404, "No such family")
    return 200, group


def create_plan(req):
    event_id, body = req["event_id"], req["body"]
    mode, move_weight = body.get("mode", "fresh"), body.get("moveWeight")
    need(mode in ("fresh", "replan"), "mode must be fresh or replan")
    need(move_weight is None or is_whole(move_weight, 0, 10000), "moveWeight must be 0 to 10000")

    event = {"groups": store.load_items(event_id, "GROUP"),
             "tables": store.load_items(event_id, "TABLE"),
             "rules": store.load_items(event_id, "RULE")}
    need(event["groups"], "Add guests first")
    need(event["tables"], "Add tables first")
    anchor = store.get_plan(event_id, req["meta"]["currentVersion"])
    need(anchor or mode == "fresh", "Make a first plan before re-planning")

    plan = solve(event, mode, anchor, move_weight)
    if plan.pop("status") != "ok":
        raise ApiError(422, "No plan is possible yet", blockers=plan["blockers"])
    plan["anchorVersion"] = anchor["version"] if anchor else None
    return 201, store.save_plan(event_id, plan)


def get_plan(req):
    version = req["params"]["v"]
    plan = store.get_plan(req["event_id"], int(version)) if version.isascii() and version.isdigit() else None
    if plan is None:
        raise ApiError(404, "No such plan version")
    return 200, plan


def publish(req):
    """Copy names and table numbers of the current plan into the one public file guests read."""
    event_id, meta = req["event_id"], req["meta"]
    plan = store.get_plan(event_id, meta["currentVersion"])
    need(plan, "Make a plan before publishing")
    groups = store.load_items(event_id, "GROUP")
    # A family added after the last plan has no table. Publishing would leave them out, so stop.
    unseated = [g["label"] for g in groups if g["groupId"] not in plan["assignments"]]
    need(not unseated, f"Re-plan first: {', '.join(unseated[:3])} not seated yet")

    seats = sorted(({"name": p["name"], "table": plan["assignments"][g["groupId"]]}
                    for g in groups for p in g["guests"]), key=lambda s: s["name"].casefold())
    store.publish_seats(meta["publicId"], {"event": meta["name"], "seats": seats})
    site_url = (
        f"https://{req['domain_name']}"
        if req.get("domain_name")
        else store.site_url()
    )
    return 200, {
        "version": plan["version"],
        "guests": len(seats),
        "finderUrl": f"{site_url}/find.html?e={meta['publicId']}",
    }




def _site_file(name):
    path = Path(__file__).resolve().parent / "site" / name
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ApiError(404, "Website page not found")


def serve_planner(_req):
    return 200, "text/html; charset=utf-8", _site_file("index.html")


def serve_finder(_req):
    return 200, "text/html; charset=utf-8", _site_file("find.html")


def get_public_seats(req):
    public_id = req["params"].get("publicId", "")
    # token_urlsafe(16) produces 22 URL-safe characters. Never accept arbitrary S3 keys.
    if not isinstance(public_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{20,64}", public_id):
        raise ApiError(404, "Published seating list not found")
    payload = store.read_published_seats(public_id)
    if payload is None:
        raise ApiError(404, "Published seating list not found")
    return 200, "application/json; charset=utf-8", payload

def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def check_token(event_id, headers):
    """Only someone holding the event's secret token may read or change it."""
    scheme, _, token = headers.get("authorization", "").partition(" ")
    meta = store.get_meta(event_id)
    # The same answer for "no such event" and "wrong token", so nobody can probe for events.
    if not (meta and scheme.lower() == "bearer"
            and hmac.compare_digest(hash_token(token), meta["editTokenHash"])):
        raise ApiError(401, "Wrong or missing edit token")
    return meta


def read_body(event):
    raw = event.get("body") or "{}"
    try:
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw)
        body = json.loads(raw)
    except ValueError:
        raise ApiError(400, "The body is not valid JSON")
    need(isinstance(body, dict), "The body must be a JSON object")
    return body


def respond(status, body):
    """API Gateway turns this dict back into an HTTP response."""
    return {"statusCode": status, "headers": {"content-type": "application/json"},
            "body": json.dumps(body, ensure_ascii=False)}


def respond_content(status, content_type, body):
    """Return already-encoded HTML or JSON without double-encoding it."""
    return {
        "statusCode": status,
        "headers": {
            "content-type": content_type,
            "cache-control": "public, max-age=60",
            "x-content-type-options": "nosniff",
        },
        "body": body,
    }


def handler(event, context):
    route = event["routeKey"]  # e.g. "GET /events/{id}"
    print("request", route)  # goes to CloudWatch Logs; never print tokens or guest names
    try:
        if route not in ROUTES:
            raise ApiError(404, "not found")
        params = event.get("pathParameters") or {}
        request_context = event.get("requestContext") or {}
        req = {
            "params": params,
            "event_id": params.get("id"),
            "domain_name": request_context.get("domainName"),
        }
        if req["event_id"]:
            req["meta"] = check_token(req["event_id"], event.get("headers") or {})
        req["body"] = read_body(event)
        action = globals()[ROUTES[route]]  # the function above with that name
        result = action(req)
        if len(result) == 3:
            status, content_type, body = result
            return respond_content(status, content_type, body)
        return respond(*result)
    except ApiError as error:
        return respond(error.status, error.body)
