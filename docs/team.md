# Team & ownership

Team size is flexible, so the work is cut into **four streams** with clear interfaces. Assign
people to streams, not to files.

| Stream | Owns | Inputs | Outputs | Demo moment |
|--------|------|--------|---------|-------------|
| **① Seating engine** | `engine/`: model, re-plan, explainer, diff, benchmark | Event snapshot JSON, anchor plan | Plan, rule report, diff | “3 moved” in < 2 s |
| **② Rules + API** | `api/`: routes, DynamoDB access, Bedrock prompt | HTTP requests, rule text | Rule JSON, persisted versions | Typing rules in plain words |
| **③ Planner UI** | `web/`: import, rule confirmation, venue tags, plan + diff views | API responses | — | The whole first-plan story |
| **④ Guest + infra + video** | `finder/`, `infra/` (CDK), deploy, demo video | Published `seats.json` | Live URL, video | Guest finds their table on a phone |

## Splits by team size

| People | Assignment |
|--------|------------|
| 1 | Build order: ① → ② → ③ → ④ (engine first, because it is the riskiest) |
| 2 | A: ① + ② · B: ③ + ④ |
| 3 | A: ① · B: ② · C: ③ + ④ |
| 4 | One stream each |

## Contracts that let streams work in parallel

1. **Rule JSON**: [Data model § Rule JSON](architecture/04-data-model.md#rule-json-contract-between-parser-ui-and-engine)
2. **Plan response**: [API § Example: re-plan](architecture/05-api.md#example-re-plan)
3. **`seats.json`**: [API § Published file](architecture/05-api.md#published-file-public)

Freeze these on 17 Dec morning. Until the real pieces exist, each stream mocks the others with fixture files.

## Timeline sketch (17–20 Dec)

| Day | Goal |
|-----|------|
| 17 Dec | Contracts frozen, engine spike + benchmark, CDK skeleton deployed |
| 18 Dec | First plan end to end on AWS |
| 19 Dec | Re-plan + diff + locks, seat finder, rule explanations |
| 20 Dec | Polish, README, record the video, submit before midnight |
