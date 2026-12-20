# Team & ownership

We are building one product in parallel. That works because the parts meet at a few agreed formats: as
long as those stay the same, each of us can work without waiting for the other.

## Who does what

| Work | Folder | Owner | Needs | Status |
|------|--------|-------|-------|--------|
| Seating engine | `engine/` | Person A | Nothing | Done |
| API and database | `api/` | Person A | Engine | Done, except rule parsing |
| AWS account and first deploy | `infra/` | Person B | A working AWS account | To do |
| Planner page and seat finder | `web/`, `finder/` | Person B | API format only | Done; Publish button still to add |
| Rules in plain words | `api/` | Person A | Bedrock access | Done locally, not deployed |
| Publish and page hosting | `api/`, `infra/` | Person A | First deploy | Done locally, not deployed |
| Demo data, video, submission | | Both | Everything above | To do |

## The formats we agreed on

1. **Rules**: [Data model, Rules](architecture/04-data-model.md#rules). Shared by the page, the parser and the engine.
2. **Plan replies**: [API, Plans](architecture/05-api.md#plans). What the planner page draws.
3. **`seats.json`**: [API, Published file](architecture/05-api.md#published-file). What the seat finder reads.

Tell the other person before changing any of these.

## Building the pages without AWS

Run the API on your laptop (see the README) and point the page at `http://127.0.0.1:8080`. It behaves
like the real one, so switching to AWS later only means changing the URL.

## Sunday 20 December

| By | Goal |
|----|------|
| 11 AM | First deploy works on AWS |
| 2 PM | Pages work against the local API |
| 5 PM | Everything connected on AWS, demo wedding loaded |
| 9 PM | Video recorded and project submitted. The form closes at midnight |
