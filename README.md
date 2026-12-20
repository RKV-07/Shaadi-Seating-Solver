# Shaadi Seating

> *"Seat everyone warm, and keep the peace."* Built for Winter Hacks 2026 (AWS × WeMakeDevs).

## What we are building

Priya is the cousin who got stuck with the seating plan. She has 400 guests, 50 tables and a family
full of rules: Mamaji and Chachaji haven't spoken since 2019, Nani must sit near a heater, Dadaji
needs a table his wheelchair can reach. Working it out by hand takes days. Then, 36 hours before the
wedding, a family of six says they are coming after all.

Most tools would shuffle everyone and give her a brand-new plan. By then the place cards are printed
and people have been told where to sit. What Priya needs is the **smallest change that still works**.

Shaadi Seating does both jobs:

1. **The first plan.** Priya pastes her guest list, describes her tables and writes the family rules
   in plain words. She gets a full seating plan, and for any rule that could not be kept, the reason.
2. **The re-plan.** When something changes, she gets a new plan that moves as few guests as possible,
   summed up in one line: *"3 guests moved, 2 place cards to reprint."*

Once she is happy she publishes the plan, and guests find their table by typing their name on a phone.

## How it fits together

There are several folders here, but it is one product, and everything revolves around **the plan**.
The other parts either collect what the plan needs or show the result to someone.

```mermaid
flowchart LR
  P([Priya]) --> WEB[Planner page<br/>web/]
  WEB --> API[API<br/>api/]
  API <--> DB[(DynamoDB)]
  API -- rules in plain words --> LLM[Amazon Bedrock]
  API -- guests, tables, rules,<br/>previous plan --> ENG[Seating engine<br/>engine/]
  ENG -- new plan --> API
  API -- publish --> S3[(seats.json)]
  G([Guests]) --> FIND[Seat finder<br/>finder/] --> S3
```

Here is one change travelling through the whole system:

1. The Sharmas reply late. Priya adds them to her list on the **planner page** and presses *Re-plan*.
2. The page calls the **API**, which loads the wedding from **DynamoDB**: the guests, tables, rules,
   and the plan Priya is using now.
3. The API passes all of it to the **seating engine**. The engine treats the current plan as the
   starting point and finds the arrangement that keeps the important rules and moves the fewest people.
4. The API saves the result as a **new version**. The old plan is never overwritten.
5. The page shows who moved, which place cards to reprint and which rules broke, with reasons.
6. Priya publishes, and the **seat finder** shows guests their new table.

**Amazon Bedrock** has one narrow job: turning *"keep Mamaji and Chachaji apart"* into a structured
rule, which Priya confirms before it counts. The AI never seats anyone. A solver does that, because it
can guarantee that tables don't overflow and that the rules are weighed the same way every time.

## What works today

| Part | Folder | Status |
|------|--------|--------|
| Seating engine: first plan, re-plan, reasons, diff | `engine/` | ✅ Built and tested |
| API: events, guests, tables, rules, plans | `api/` | ✅ Built, runs on a laptop |
| AWS setup: Lambda, API Gateway, DynamoDB, S3, CloudFront | `infra/` | 🟡 Written, not deployed yet |
| Rules in plain words (Bedrock) | `api/` | ✅ Built; Claude on Bedrock, keyword reader as fallback. Not yet tried on AWS |
| Publishing `seats.json` | `api/`, `infra/` | ✅ Built, runs on a laptop |
| Planner page and seat finder | `web/`, `finder/` | ✅ Built; the planner has no Publish button yet |

Measured on a laptop over 20 generated weddings with 400 guests, 50 tables and 30 rules: every first plan
and every re-plan took under 2 seconds, and adding a late family of six moved 0 to 5 guests.

## Run it on your laptop

You only need [uv](https://docs.astral.sh/uv/). There is no AWS account involved: the local server uses
a pretend DynamoDB in memory, so all data is lost when you stop it.

```bash
# start the API at http://127.0.0.1:8080
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python api/local.py
```

**The quickest look:** open http://127.0.0.1:8080/ and press **Load the demo wedding**. It sets up 29 guests,
7 tables and six family wishes, and reads the wishes into rules. Confirm them, press **Make the plan**, then
press **A family of 4 arrives late** to watch the re-plan: *"3 guests moved, 2 place cards to reprint"*,
with every rule kept. Your own guest list can be pasted, uploaded as a `.csv` or `.txt` file, or dropped on
the guest box.

Or, in a second terminal, seat a tiny wedding through the API (uses `jq`):

```bash
API=http://127.0.0.1:8080
EVENT=$(curl -s -X POST $API/events -d '{"name": "Ananya weds Arjun"}')
URL=$API/events/$(echo "$EVENT" | jq -r .eventId)
AUTH="Authorization: Bearer $(echo "$EVENT" | jq -r .editToken)"

curl -s -X PUT "$URL/guests" -H "$AUTH" -d '{"csv": "name,family\nMamaji,Mama\nChachaji,Chacha\nNani,"}'
curl -s -X PUT "$URL/tables" -H "$AUTH" -d '{"tables": [
  {"tableId": "T1", "capacity": 2, "tags": ["heater"]}, {"tableId": "T2", "capacity": 2}]}'
curl -s -X PUT "$URL/rules" -H "$AUTH" -d '{"rules": [
  {"type": "APART", "groupIds": ["g_mama", "g_chacha"], "hard": true},
  {"type": "NEAR", "groupIds": ["solo_nani"], "tag": "heater", "hard": false}]}'
curl -s -X POST "$URL/plans" -H "$AUTH" -d '{"mode": "fresh"}' | jq
```

Run the tests, or the timing benchmark:

```bash
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt pytest
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m engine.bench
```

## Deploy it to AWS

You need an AWS account, AWS CLI 2.32 or newer, Node.js, the CDK CLI (`npm install -g aws-cdk`) and uv.
Docker is not needed.

```bash
aws login --profile winterh        # sign in as an IAM user, not as root
export AWS_PROFILE=winterh         # fish: set -x AWS_PROFILE winterh

cd infra
cdk bootstrap                      # first time only, once per account and region
cdk diff                           # see what would change
cdk deploy                         # prints ApiUrl
curl <ApiUrl>/health               # {"ok": true}
```

- On a **Free plan** account, don't enable IAM Identity Center or AWS Organizations.
  [AWS's terms](https://aws.amazon.com/free/terms/) say joining an organization ends the free credits.
- `cdk destroy` removes everything, **including the saved weddings**.

## Where to look

```
engine/      decides who sits where; plain Python that knows nothing about AWS
  solve.py     the model given to the solver
  rules.py     what each rule means, also used to double-check the solver
  report.py    reasons, blockers and the "who moved" summary
api/         receives requests, checks them, saves data, calls the engine
  routes.py    the list of endpoints
  handler.py   one function per endpoint
  validate.py  checks on everything a user sends
  store.py     all DynamoDB access
  local.py     the laptop version of API Gateway
infra/       describes our AWS resources (CDK)
tests/       engine and API tests
docs/        design, decisions and team split
```

To understand the design, read [the architecture overview](docs/index.md), then
[the seating engine](docs/architecture/03-seating-engine.md). If you are building the pages, go straight
to [the API](docs/architecture/05-api.md). [Team & ownership](docs/team.md) says who is doing what.

## Working on the docs

The docs are Markdown and render on GitHub. To browse them as a site:

```bash
python3 -m venv .venv && source .venv/bin/activate    # fish: activate.fish
pip install -r requirements-docs.txt
mkdocs serve                                          # http://127.0.0.1:8000
```

When a design changes, update its page in `docs/architecture/` and add a short decision record in
[`docs/adr/`](docs/adr/index.md). Run `mkdocs build` before pushing, because it fails on broken links.
