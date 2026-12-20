"""Every API route and the function in handler.py that answers it."""
ROUTES = {
    "GET /": "serve_planner",
    "GET /find.html": "serve_finder",
    "GET /w/{publicId}/seats.json": "get_public_seats",
    "GET /health": "health",
    "POST /events": "create_event",
    "GET /events/{id}": "get_event",
    "PUT /events/{id}/guests": "put_guests",
    "PUT /events/{id}/tables": "put_tables",
    "PUT /events/{id}/rules": "put_rules",
    "POST /events/{id}/rules/parse": "parse_rules_text",
    "PATCH /events/{id}/groups/{gid}": "patch_group",
    "POST /events/{id}/plans": "create_plan",
    "GET /events/{id}/plans/{v}": "get_plan",
    "POST /events/{id}/publish": "publish",
}