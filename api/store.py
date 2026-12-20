"""All DynamoDB access lives here.

One table holds everything. Every item of one wedding shares the partition key
PK = EVENT#<id>, and the sort key SK says what it is: META, GROUP#.., TABLE#.., RULE#.., PLAN#..
So a single query loads a whole wedding.
"""
import json
import os
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

_table = None
_s3 = None


def table():
    """Created on first use, then reused while this Lambda stays warm."""
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def _clean(value):
    """DynamoDB returns numbers as Decimal, which json can't write. All ours are whole."""
    if isinstance(value, Decimal):
        return int(value)
    if isinstance(value, dict):
        return {k: _clean(v) for k, v in value.items() if k not in ("PK", "SK")}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def _pk(event_id):
    return f"EVENT#{event_id}"


def create_event(event_id, meta):
    table().put_item(Item={"PK": _pk(event_id), "SK": "META", **meta})


def get_meta(event_id):
    # ConsistentRead: always see the latest write, not a copy that may lag behind.
    reply = table().get_item(Key={"PK": _pk(event_id), "SK": "META"}, ConsistentRead=True)
    return _clean(reply["Item"]) if "Item" in reply else None


def _query(event_id, prefix):
    query = {"KeyConditionExpression": Key("PK").eq(_pk(event_id)) & Key("SK").begins_with(prefix),
             "ConsistentRead": True}
    items = []
    while True:  # DynamoDB returns at most 1 MB per page
        page = table().query(**query)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        query["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def load_items(event_id, kind):
    """kind is GROUP, TABLE or RULE."""
    return [_clean(i) for i in _query(event_id, f"{kind}#")]


def replace_items(event_id, kind, id_field, items):
    """Save the new list and remove anything no longer in it."""
    new = {f"{kind}#{i[id_field]}": i for i in items}
    old = {i["SK"] for i in _query(event_id, f"{kind}#")}
    with table().batch_writer() as batch:  # groups writes into batches of 25
        for sk, item in new.items():
            batch.put_item(Item={"PK": _pk(event_id), "SK": sk, **item})
        for sk in old - new.keys():
            batch.delete_item(Key={"PK": _pk(event_id), "SK": sk})


def update_group(event_id, group_id, changes):
    """Returns the updated group, or None if there is no such group."""
    try:
        reply = table().update_item(
            Key={"PK": _pk(event_id), "SK": f"GROUP#{group_id}"},
            UpdateExpression="SET " + ", ".join(f"#{k} = :{k}" for k in changes),
            ExpressionAttributeNames={f"#{k}": k for k in changes},
            ExpressionAttributeValues={f":{k}": v for k, v in changes.items()},
            ConditionExpression="attribute_exists(PK)",  # never create a half-empty group
            ReturnValues="ALL_NEW",
        )
    except table().meta.client.exceptions.ConditionalCheckFailedException:
        return None
    return _clean(reply["Attributes"])


def get_plan(event_id, version):
    reply = table().get_item(Key={"PK": _pk(event_id), "SK": f"PLAN#{version:04d}"},
                             ConsistentRead=True)
    return _clean(reply["Item"]) if "Item" in reply else None


def save_plan(event_id, plan):
    """Plans are never overwritten: each one gets the next version number."""
    # ADD is atomic, so two people pressing the button together get different numbers.
    reply = table().update_item(
        Key={"PK": _pk(event_id), "SK": "META"},
        UpdateExpression="ADD lastVersion :one",
        ExpressionAttributeValues={":one": 1},
        ReturnValues="UPDATED_NEW",
    )
    plan = {**plan, "version": int(reply["Attributes"]["lastVersion"])}
    table().put_item(Item={"PK": _pk(event_id), "SK": f"PLAN#{plan['version']:04d}", **plan})
    # Point to the plan only after it is saved, so we never point at nothing.
    table().update_item(
        Key={"PK": _pk(event_id), "SK": "META"},
        UpdateExpression="SET currentVersion = :v",
        ExpressionAttributeValues={":v": plan["version"]},
    )
    return plan


# ---- The published seat list lives in S3, not DynamoDB: guests read it through CloudFront,
# ---- so a busy wedding hall never calls our Lambda or our database.

def site_url():
    """The CloudFront address that serves our pages and the published files."""
    return os.environ["SITE_URL"]


def publish_seats(public_id, data):
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3")
    _s3.put_object(
        Bucket=os.environ["BUCKET_NAME"],
        Key=f"w/{public_id}/seats.json",
        Body=json.dumps(data, ensure_ascii=False).encode(),
        ContentType="application/json; charset=utf-8",
        # CloudFront and phones may keep a copy for 60 s, so a re-publish shows up within a minute.
        CacheControl="public, max-age=60",
    )


def read_published_seats(public_id):
    """Read one intentionally published guest list from the private S3 bucket."""
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3")
    try:
        reply = _s3.get_object(
            Bucket=os.environ["BUCKET_NAME"],
            Key=f"w/{public_id}/seats.json",
        )
    except ClientError as error:
        code = error.response.get("Error", {}).get("Code", "")
        if code in ("NoSuchKey", "404", "NotFound"):
            return None
        raise
    return reply["Body"].read().decode("utf-8")