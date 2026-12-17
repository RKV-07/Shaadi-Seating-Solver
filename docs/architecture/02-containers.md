# 2. Containers on AWS

Every deployable piece, what runs where, and why.

```mermaid
flowchart LR
  subgraph Client
    WEB[Planner SPA<br/>React + Vite + TS]
    FIND[Seat finder<br/>tiny static page]
  end

  subgraph Edge
    CF[CloudFront]
    S3W[(S3 · web assets)]
    S3P[(S3 · published/<br/>publicId/seats.json)]
  end

  subgraph Backend
    APIGW[API Gateway<br/>HTTP API]
    API[api Lambda<br/>Python 3.12 · zip]
    ENG[engine Lambda<br/>Python + OR-Tools · container image]
    DDB[(DynamoDB<br/>single table)]
    BR[Bedrock]
  end

  WEB --> CF --> S3W
  FIND --> CF --> S3P
  WEB --> APIGW --> API
  API --> DDB
  API --> BR
  API -- invoke sync --> ENG
  ENG --> DDB
  API -- put object --> S3P
```

## Container responsibilities

| Container | Tech | Responsibility | Notes |
|-----------|------|----------------|-------|
| Planner SPA | React, Vite, TypeScript | Guest import (CSV paste), rule confirmation, venue tagging, plan view, diff view, lock toggles | Static build to S3 |
| Seat finder | Plain HTML + JS (~50 lines) | Fetch `seats.json`, fuzzy-match a name, show the table | Mobile-first; no framework |
| `api` Lambda | Python, FastAPI + Mangum (or plain handlers) | Validation, CRUD, Bedrock calls, invoking the engine, publishing | Small zip, fast cold start |
| `engine` Lambda | Python, OR-Tools CP-SAT | `solve(fresh)` / `solve(replan, anchor=vN)`, explanations, diff | Container image (OR-Tools is large). 2–3 GB memory for CPU. Time limit ~10 s |
| DynamoDB | On-demand single table | Events, guests, rules, tables, plan versions | See [Data model](04-data-model.md) |
| Bedrock | A Claude model with tool use / JSON output | Rule text → typed rule JSON | Only call path: `POST /rules/parse` |
| CloudFront + S3 | — | Hosting for the SPA and published seat lists | `seats.json` cached with a short TTL (60 s) |
| IaC | AWS CDK (Python) | One stack, `cdk deploy` | Same language as the backend |

## Why split `api` and `engine`?

- **Cold start:** the OR-Tools image is heavy, so CRUD calls should not pay for it.
- **Ownership:** the engine is a pure function (`event data + anchor plan → new plan`), and one person can own and test it alone.
- **Timeouts:** API Gateway caps requests at 29 s and the engine budget is 10 s, so a synchronous call is fine for a hackathon. Switch to async (Step Functions or polling) only if 400-guest solves get slow.

## Security, kept minimal

- **Edit access:** each event has a random 128-bit `editToken`. Requests send `Authorization: Bearer <editToken>`, and the API compares hashes.
- **Public access:** a separate random `publicId` names the published file. `seats.json` contains **only names and table numbers**, with no phone numbers or rules.
