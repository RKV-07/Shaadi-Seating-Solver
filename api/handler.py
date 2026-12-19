"""The Lambda entry point. API Gateway turns each HTTP request into an `event` dict."""
import json


def respond(status, body):
    """API Gateway turns this dict back into an HTTP response."""
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }


def handler(event, context):
    route = event["routeKey"]  # e.g. "GET /health", as declared in infra/stack.py
    print("request", route)  # anything printed goes to CloudWatch Logs

    if route == "GET /health":
        return respond(200, {"ok": True})
    return respond(404, {"error": "not found"})
