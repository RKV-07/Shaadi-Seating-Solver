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
                  AWS_DEFAULT_REGION="ap-south-1", TABLE_NAME="local",
                  BUCKET_NAME="local-site", SITE_URL="http://127.0.0.1:8080")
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
    # Published seats.json files go here (a fake bucket, like the fake table).
    boto3.client("s3").create_bucket(Bucket=os.environ["BUCKET_NAME"],
                                     CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})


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


ROOT = Path(__file__).parent.parent
PAGES = {"/": ROOT / "web/index.html", "/index.html": ROOT / "web/index.html",
         "/find.html": ROOT / "finder/index.html"}


class Local(BaseHTTPRequestHandler):
    def reply(self, status, body=""):
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-headers", "authorization, content-type")
        self.send_header("access-control-allow-methods", "GET, POST, PUT, PATCH")
        self.end_headers()
        self.wfile.write(body.encode())

    def serve_site(self):
        """Play CloudFront: the two pages, config.js and published seats.json, like the real site.
        Returns False when the path is an API route instead."""
        path = self.path.split("?")[0]
        if path == "/config.js":
            data, kind = b'window.SHAADI_CONFIG = { apiUrl: "http://127.0.0.1:8080" };', "text/javascript"
        elif path in PAGES:
            data, kind = PAGES[path].read_bytes(), "text/html; charset=utf-8"
        elif path.startswith("/w/") and path.endswith("/seats.json"):
            try:
                obj = boto3.client("s3").get_object(Bucket=os.environ["BUCKET_NAME"], Key=path[1:])
            except boto3.client("s3").exceptions.NoSuchKey:
                return self.reply(404, '{"error": "Not published"}') or True
            data, kind = obj["Body"].read(), "application/json"
        else:
            return False
        self.send_response(200)
        self.send_header("content-type", kind)
        self.end_headers()
        self.wfile.write(data)
        return True

    def run(self):
        if self.command == "GET" and self.serve_site():
            return
        body = self.rfile.read(int(self.headers.get("content-length") or 0)).decode()
        result = handler(to_lambda_event(self.command, self.path, self.headers, body), None)
        self.reply(result["statusCode"], result["body"])

    do_GET = do_POST = do_PUT = do_PATCH = run

    def do_OPTIONS(self):  # the browser's "may I call this API?" check
        self.reply(204)


if __name__ == "__main__":
    with mock_aws():
        create_table()
        print("Planner at http://127.0.0.1:8080/ , API on the same address (Ctrl+C to stop)")
        try:
            HTTPServer(("127.0.0.1", 8080), Local).serve_forever()
        except KeyboardInterrupt:
            pass
