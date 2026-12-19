# 2. Containers on AWS

What runs where, and why. The stack is defined in `infra/stack.py`.

```mermaid
flowchart LR
  WEB[Planner page] --> GW[API Gateway<br/>HTTP API]
  GW --> FN[Lambda<br/>API + engine<br/>Python 3.12 · zip]
  FN --> DDB[(DynamoDB<br/>one table)]
  FN --> LOG[CloudWatch Logs]
  FN -. planned .-> BR[Bedrock]
  FN -. planned .-> S3P[(S3 · seats.json)]
  FIND[Seat finder] -. planned .-> CF[CloudFront] -.-> S3P
```

| Piece | What it does | Settings that matter |
|-------|--------------|----------------------|
| **API Gateway** | Gives us a public URL and forwards each known route to the Lambda | 20 requests per second, with bursts of 40. Allows browser calls from any domain |
| **Lambda** | Runs our code only while a request is being handled | 2 GB memory, because Lambda gives more CPU with more memory and the solver needs CPU. 29 s timeout |
| **DynamoDB** | Stores weddings and plans | Pay per request. Deleted with the stack |
| **CloudWatch Logs** | Keeps what the code prints | Kept for one week. We log routes, never names or tokens |
| **Bedrock** *(planned)* | Turns rule text into structured rules | Called by one endpoint only |
| **S3 + CloudFront** *(planned)* | Serves the two pages and the published `seats.json` | Short cache time, so a re-published plan shows up quickly |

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
- **The published file** will contain only names and table numbers, and its address uses a separate
  random `publicId`.
- **Known gap**: anyone can create a wedding. The request limit keeps the possible cost small.
