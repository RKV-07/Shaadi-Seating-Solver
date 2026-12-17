# 6. Key flows

## A. First plan

```mermaid
sequenceDiagram
  actor P as Priya
  participant W as Planner SPA
  participant A as api Lambda
  participant B as Bedrock
  participant E as engine Lambda
  participant D as DynamoDB

  P->>W: paste guest CSV
  W->>A: PUT /guests
  A->>D: write groups
  P->>W: type rules in plain words
  W->>A: POST /rules/parse {text}
  A->>B: prompt + guest/group names + rule schema
  B-->>A: proposed rule JSON
  A-->>W: proposed rules
  P->>W: confirm / edit / mark hard-soft
  W->>A: PUT /rules
  P->>W: tag tables (heater, gate, accessible)
  W->>A: PUT /tables
  P->>W: "Make the plan"
  W->>A: POST /plans {mode: fresh}
  A->>E: invoke(eventId, fresh)
  E->>D: load event
  E->>E: build model → solve → rule report
  E->>D: write PLAN#0001
  E-->>A: plan v1
  A-->>W: plan + kept/broken rules
```

## B. Re-plan: “change the plan, not the whole plan”

```mermaid
sequenceDiagram
  actor P as Priya
  participant W as Planner SPA
  participant A as api Lambda
  participant E as engine Lambda
  participant D as DynamoDB

  P->>W: add late family (6) + mark Dadaji accessible
  W->>A: PUT /guests, PATCH /groups
  P->>W: lock bride's grandparents
  W->>A: PATCH /groups/{gid} {locked: true}
  P->>W: "Re-plan"
  W->>A: POST /plans {mode: replan}
  A->>E: invoke(eventId, replan, anchor = current)
  E->>D: load event + PLAN#0001
  E->>E: solve with min-moves objective
  E->>E: diff vs anchor
  E->>D: write PLAN#0002, currentVersion = 2
  E-->>A: plan v2 + diff
  A-->>W: "3 guests moved, 2 place cards to reprint"
```

## C. Publish and seat lookup

```mermaid
sequenceDiagram
  actor P as Priya
  actor G as Guest
  participant A as api Lambda
  participant S as S3 published/
  participant C as CloudFront
  participant F as Seat finder page

  P->>A: POST /publish
  A->>S: put seats.json (names + tables only)
  A-->>P: link https://…/find/{publicId}
  P-->>G: shares link on WhatsApp
  G->>F: open link
  F->>C: GET seats.json
  C-->>F: cached JSON
  G->>F: types "Kamla"
  F-->>G: "Kamla Devi → Table 2"
```
