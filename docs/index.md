# Shaadi Seating: architecture map

!!! abstract "In one line"
    Priya pastes the guest list and writes the family rules in plain words. An **LLM translates**
    the rules into structured constraints, and a **constraint solver** builds the seating plan. When
    chaos hits, the solver **re-plans while moving as few guests as possible** and shows the diff.

**Status:** draft v0.1, open for iteration. Each open question below becomes an [ADR](adr/index.md) once it is decided.

## The whole system on one page

```mermaid
flowchart LR
  P([Priya · planner]) --> WEB[Planner web app<br/>React + Vite]
  G([Guests · phone]) --> FIND[Seat finder page<br/>static]

  subgraph AWS
    CF[CloudFront + S3<br/>static hosting]
    API[API Gateway → API Lambda<br/>Python]
    ENG[Seating engine Lambda<br/>OR-Tools CP-SAT]
    LLM[Amazon Bedrock<br/>rules text → JSON]
    DB[(DynamoDB<br/>events · guests · rules ·<br/>venue · plan versions)]
    PUB[(S3 · published<br/>seats.json)]
  end

  WEB --> CF
  FIND --> CF
  WEB -- REST --> API
  API --> DB
  API -- parse rules --> LLM
  API -- solve / re-plan --> ENG
  ENG -- read/write plan --> DB
  API -- publish --> PUB
  FIND -- fetch --> PUB
```

## What does what

| # | Box | Its single job | Talks to | Page |
|---|-----|----------------|----------|------|
| 1 | **Planner web app** | Import guests, confirm parsed rules, tag the venue, view the plan and the *“3 moved”* diff | API | [Containers](architecture/02-containers.md) |
| 2 | **API Lambda** | CRUD for event data, orchestrates parse → solve → publish | DynamoDB, Bedrock, Engine, S3 | [API](architecture/05-api.md) |
| 3 | **Rules parser** (Bedrock) | Turns *“keep Mamaji and Chachaji apart”* into `{type: APART, guests: [..], hard: true}`. **It never seats anyone.** | API only | [ADR 0003](adr/0003-llm-only-parses-rules.md) |
| 4 | **Seating engine** (CP-SAT) | First plan, re-plan with fewest moves, explains broken rules | DynamoDB | [Seating engine](architecture/03-seating-engine.md) |
| 5 | **DynamoDB** | Source of truth; every plan is an immutable **version** | API, Engine | [Data model](architecture/04-data-model.md) |
| 6 | **Seat finder** | Guest types a name and sees their table. It reads one static JSON file, so it keeps working if the API is down | CloudFront only | [Flows](architecture/06-flows.md) |
| 7 | **IaC** (AWS CDK, Python) | One-command deploy of all of the above | AWS | [Containers](architecture/02-containers.md) |

## Three design principles

1. **Deterministic core, AI at the edge.** The LLM only translates words into rules, and Priya confirms them. The solver is deterministic, explainable and testable.
2. **Plans are versions, not state.** Every solve writes a new version, so diff, undo and the *“2 place cards to reprint”* view come almost for free.
3. **The guest path can't break.** The seat finder is a static file on a CDN, with no database call on the hot path.

## Open questions (iterate here)

| Question | Current leaning | Decide by |
|----------|-----------------|-----------|
| Auth: secret edit link or Cognito? | Secret edit link (unguessable token) | Before 17 Dec |
| Venue: free drag-and-drop or a grid of tagged tables? | Tagged tables first, drag-and-drop if there is time | Before 17 Dec |
| Solver hosting: container Lambda or Fargate? | Container Lambda; fall back if cold start exceeds 3 s | Day 1 spike |
| Explanations: CP-SAT assumptions or rule-by-rule relaxation? | Assumptions, with relaxation as fallback | Day 1 spike |
| Group granularity: whole families or individual guests? | Families as the unit, with a split allowed only for large families | Before 17 Dec |
