# Shaadi Seating: architecture overview

!!! abstract "In one line"
    Priya gives us guests, tables and family rules. A **solver** finds the seating plan. When something
    changes, it finds a new plan that **moves as few guests as possible** and shows exactly who moved.

## The whole system on one page

```mermaid
flowchart LR
  P([Priya · planner]) --> WEB[Planner page<br/>HTML + JS]
  G([Guests · phone]) --> FIND[Seat finder<br/>HTML + JS]

  subgraph AWS
    GW[API Gateway]
    subgraph L[One Lambda · Python]
      API[API code] --> ENG[Seating engine<br/>OR-Tools CP-SAT]
    end
    LLM[Amazon Bedrock<br/>planned]
    DB[(DynamoDB)]
    PUB[(S3 + CloudFront<br/>pages and seats.json · planned)]
  end

  WEB --> GW --> API
  API <--> DB
  API -. rule text .-> LLM
  API -. publish .-> PUB
  FIND -.-> PUB
```

Solid lines exist in code today. Dotted lines are planned.

## How to think about it

The system answers one question: *who sits where?* Each part has one role in answering it.

- The **planner page** is where Priya works. It collects guests, tables and rules, then shows the plan.
  It makes no seating decisions.
- The **API** is the only way in. It checks Priya's secret token, validates what she sent, saves it,
  and calls the engine when she asks for a plan.
- The **seating engine** makes the decisions. It is an ordinary Python function: a wedding goes in and a
  plan comes out. It doesn't know about AWS, so we can test it on a laptop in seconds.
- **DynamoDB** is the memory. It holds each wedding and every plan ever made for it.
- **Bedrock** is the translator. It turns plain words into structured rules, which Priya confirms.
- The **seat finder** is for guests. It reads one small published file and never touches the API.

## Three design principles

1. **AI translates, the solver decides.** A language model is good at understanding *"Nani feels the
   cold"* and bad at guaranteeing that 400 people fit their tables. Each does only what it is good at.
   ([ADR 0003](adr/0003-llm-only-parses-rules.md))
2. **Plans are versions.** Every plan is saved under a new number and never edited. A re-plan can
   therefore always be compared with the plan before it.
3. **The guest page can't break.** On the wedding day, guests read a static file. Even if our API is
   down, they can still find their seats.

## Read next

| Page | Read it to learn |
|------|------------------|
| [1. Context](architecture/01-context.md) | Who uses this, and what we left out on purpose |
| [2. Containers](architecture/02-containers.md) | What runs on AWS and why |
| [3. Seating engine](architecture/03-seating-engine.md) | How a plan is found, and how rules are weighed |
| [4. Data model](architecture/04-data-model.md) | What we store and how it is laid out |
| [5. API](architecture/05-api.md) | Every endpoint, with examples |
| [6. Flows](architecture/06-flows.md) | Each main action, step by step |
| [Team & ownership](team.md) | Who is doing what, and by when |

## Questions settled since the first draft

| Question | Answer |
|----------|--------|
| How does Priya log in? | She doesn't. Each wedding has an unguessable secret token |
| Drag-and-drop venue? | No. Tables are a list with tags such as `heater` |
| Who is seated: guests or families? | Families, kept whole. A family bigger than every table must be split on the list |
| Where does the solver run? | In the same Lambda as the API, with no container ([ADR 0005](adr/0005-one-lambda.md)) |
| How are broken rules handled? | As penalties, so there is still a plan ([ADR 0006](adr/0006-rules-as-penalties.md)) |
| Which AWS region? | Still open ([ADR 0004](adr/0004-aws-region.md)) |
