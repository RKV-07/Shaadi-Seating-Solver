"""The whole API on your laptop: no AWS account, and data disappears when you stop it.

uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python api/local.py
"""
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).parent.parent))
# Fake credentials, so this can never touch a real AWS account.
os.environ.update(AWS_ACCESS_KEY_ID="local", AWS_SECRET_ACCESS_KEY="local",
                  AWS_DEFAULT_REGION="ap-south-1", TABLE_NAME="local")
os.environ.pop("AWS_PROFILE", None)

import boto3  # noqa: E402
from moto import mock_aws  # noqa: E402

from handler import ROUTES, handler  # noqa: E402


def create_table():
    boto3.client("dynamodb").create_table(
        TableName=os.environ["TABLE_NAME"], BillingMode="PAY_PER_REQUEST",
        KeySchema=[{"AttributeName": "PK", "KeyType": "HASH"},
                   {"AttributeName": "SK", "KeyType": "RANGE"}],
        AttributeDefinitions=[{"AttributeName": "PK", "AttributeType": "S"},
                              {"AttributeName": "SK", "AttributeType": "S"}])


def to_lambda_event(method, path, headers, body):
    """Do API Gateway's job: match the path to a route and pull out {id} and friends."""
    event = {"routeKey": "$default", "headers": {k.lower(): v for k, v in headers.items()},
             "body": body, "pathParameters": {}}
    for route in ROUTES:
        verb, pattern = route.split(" ")
        match = re.fullmatch(re.sub(r"{(\w+)}", r"(?P<\1>[^/]+)", pattern), path.split("?")[0])
        if verb == method and match:
            event["routeKey"] = route
            event["pathParameters"] = {k: unquote(v) for k, v in match.groupdict().items()}
    return event


class Local(BaseHTTPRequestHandler):
    def reply(self, status, body=""):
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-headers", "authorization, content-type")
        self.send_header("access-control-allow-methods", "GET, POST, PUT, PATCH")
        self.end_headers()
        self.wfile.write(body.encode())

    def run(self):
        body = self.rfile.read(int(self.headers.get("content-length") or 0)).decode()
        result = handler(to_lambda_event(self.command, self.path, self.headers, body), None)
        self.reply(result["statusCode"], result["body"])

    do_GET = do_POST = do_PUT = do_PATCH = run

    def do_OPTIONS(self):  # the browser's "may I call this API?" check
        self.reply(204)


if __name__ == "__main__":
    with mock_aws():
        create_table()
        print("API running at http://127.0.0.1:8080 (Ctrl+C to stop)")
        try:
            HTTPServer(("127.0.0.1", 8080), Local).serve_forever()
        except KeyboardInterrupt:
            pass
