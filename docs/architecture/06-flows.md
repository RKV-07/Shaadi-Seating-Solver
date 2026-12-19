# 6. Key flows

The main things people do, step by step. *Planned* marks steps that are not built yet.

## A. Making the first plan

Priya enters her guests, tables and rules in any order she likes, except that rules refer to families,
so the guest list comes before the rules. Nothing is calculated until she asks for a plan.

```mermaid
sequenceDiagram
  actor P as Priya
  participant W as Planner page
  participant A as API
  participant B as Bedrock
  participant E as Engine
  participant D as DynamoDB

  P->>W: paste guest list
  W->>A: PUT /guests
  A->>D: save families
  P->>W: describe tables and tags
  W->>A: PUT /tables
  A->>D: save tables
  P->>W: write rules in plain words
  W->>A: POST /rules/parse (planned)
  A->>B: rule text + family names
  B-->>A: suggested rules
  A-->>W: suggested rules, not saved
  P->>W: correct and confirm
  W->>A: PUT /rules
  A->>D: save rules
  P->>W: "Make the plan"
  W->>A: POST /plans {mode: fresh}
  A->>D: load the wedding
  A->>E: solve
  E-->>A: plan + rule report
  A->>D: save as version 1
  A-->>W: plan, kept and broken rules
```

## B. Re-planning after a change

This is the moment the product exists for. The current plan goes into the engine as the *anchor*, and
every guest who leaves their seat costs points.

```mermaid
sequenceDiagram
  actor P as Priya
  participant W as Planner page
  participant A as API
  participant E as Engine
  participant D as DynamoDB

  P->>W: add a late family
  W->>A: PUT /guests (the full list again)
  P->>W: lock the bride's grandparents
  W->>A: PATCH /groups/{gid} {locked: true}
  P->>W: "Re-plan"
  W->>A: POST /plans {mode: replan}
  A->>D: load the wedding + version 1
  A->>E: solve, anchored on version 1
  E-->>A: plan + diff
  A->>D: save as version 2
  A-->>W: "3 guests moved, 2 place cards to reprint"
```

Adding a family means sending the whole guest list again. Families keep the same id as long as their
name is unchanged, so their locks and rules survive.

## C. Publishing and finding a seat (planned)

Publishing copies names and table numbers into one public file. Guests only ever read that file.

```mermaid
sequenceDiagram
  actor P as Priya
  actor G as Guest
  participant A as API
  participant S as S3 + CloudFront
  participant F as Seat finder

  P->>A: POST /publish
  A->>S: write seats.json
  A-->>P: link to share
  P-->>G: sends link on WhatsApp
  G->>F: opens link, types "Kamla"
  F->>S: GET seats.json
  F-->>G: "Kamla Devi, Table 2"
```
