# AWS infrastructure

What runs where, and why. The stack is defined in `infra/stack.py`.

```mermaid
flowchart LR
  WEB[Planner page] --> GW[API Gateway<br/>HTTP API]
  GW --> FN[Lambda<br/>API + engine<br/>Python 3.12 · zip]
  FN --> DDB[(DynamoDB<br/>one table)]
  FN --> LOG[CloudWatch Logs]
  FN -- rules in plain words --> BR[Bedrock<br/>Claude Opus 5.5]
  FN -- publish --> S3P[(S3<br/>pages + seats.json)]
  WEB -. loaded from .-> CF
  FIND[Seat finder] --> CF[CloudFront] --> S3P
```

| Piece | What it does | Settings that matter |
|-------|--------------|----------------------|
| **API Gateway** | Gives us a public URL and forwards each known route to the Lambda | 20 requests per second, with bursts of 40. Allows browser calls from any domain |
| **Lambda** | Runs our code only while a request is being handled | 2 GB memory, because Lambda gives more CPU with more memory and the solver needs CPU. 29 s timeout |
| **DynamoDB** | Stores weddings and plans | Pay per request. Deleted with the stack |
| **CloudWatch Logs** | Keeps what the code prints | Kept for one week. We log routes, never names or tokens |
| **Bedrock** | Claude Opus 5.5 turns rule text into proposed rules, through the `bedrock-mantle` endpoint | Called by `POST /rules/parse` only, with low effort and a 20 s timeout. The Lambda may call `bedrock-mantle:CreateInference`. Model set by `cdk deploy -c modelId=…` (default `anthropic.claude-opus-5-5`) |
| **S3** | One private bucket: the planner at `index.html`, the finder at `find.html`, published plans under `w/<publicId>/seats.json` | Nobody can read it directly. The Lambda may write only under `w/`. Deleted with the stack |
| **CloudFront** | Serves the bucket over HTTPS from locations near the guests, so a hall full of phones never reaches our Lambda | Reads the bucket through Origin Access Control. Every file is cached for 60 s, so a re-publish shows up within a minute |

## Why one Lambda?

The first design had a small Lambda for the API and a separate container image for the engine. We
merged them. OR-Tools fits in a normal zip package (158 MB unzipped, and the limit is 250 MB), so there
is no Docker, no second deployment and no call between two functions.

The cost is a slower first request after a quiet period, because even simple calls load the solver
library. [ADR 0005](../adr/0005-one-lambda.md) has the details.

## How the code gets there

`cdk deploy` runs `infra/build.sh` first. That script downloads the Linux versions of our libraries and
copies `engine/` and `api/` next to them in `infra/build/`. CDK zips the folder, uploads it and updates
the stack. The route list in `api/routes.py` is shared, so adding an endpoint there also adds it to API
Gateway.

## Security, kept minimal

- **Editing a wedding** needs its secret token, sent as `Authorization: Bearer <editToken>`. We store
  only a hash, so reading the database does not reveal the token. A lost token cannot be recovered.
- **Permissions**: the Lambda can read and write our one table, plus its own logs.
- **The published file** contains only names and table numbers, and its address uses a separate
  random `publicId`, so knowing the link does not let anyone edit the wedding.
- **Known gap**: anyone can create a wedding. The request limit keeps the possible cost small.
