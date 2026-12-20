# Quickstart

In this tutorial you run the API on your own computer, seat a small wedding, and then handle a family that
arrives late. It takes about five minutes and needs no AWS account.

!!! tip "Just want to see it?"
    After step 1, open http://127.0.0.1:8080/ and press **Load the demo wedding**, confirm the rules,
    press **Make the plan**, then **A family of 4 arrives late**. The steps below do the same through the
    API, so you can see every request.

## Before you begin

Install these tools:

- [Git](https://git-scm.com/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python and the libraries for you
- `curl` and [`jq`](https://jqlang.org/), to send requests and read the replies

The commands are written for Bash or Zsh. If you use Fish, run `bash` first.

## 1. Start the API

```bash
git clone https://github.com/RKV-07/Shaadi-Seating-Solver.git
cd Shaadi-Seating-Solver
uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python api/local.py
```

The first run downloads the libraries. The API is ready when you see:

```text
API running at http://127.0.0.1:8080 (Ctrl+C to stop)
```

Leave it running and open a **second terminal** for the remaining steps.

!!! note
    The local server keeps its data in memory. Stopping it erases every wedding you created.

## 2. Create a wedding

```bash
API=http://127.0.0.1:8080
EVENT=$(curl -s -X POST $API/events -d '{"name": "Ananya weds Arjun"}')
URL=$API/events/$(echo "$EVENT" | jq -r .eventId)
AUTH="Authorization: Bearer $(echo "$EVENT" | jq -r .editToken)"
```

The reply contains a secret `editToken`, which proves that this wedding is yours. The last line saves it,
because the API shows it only once.

## 3. Add guests and tables

```bash
cat > guests.csv <<'CSV'
name,family,side,accessible
Mamaji,Mama,bride,
Mamiji,Mama,bride,
Chachaji,Chacha,bride,
Chachiji,Chacha,bride,
Dadaji,Grandparents,bride,yes
Dadiji,Grandparents,bride,
Nani,,bride,
Rahul,Verma,groom,
Pooja,Verma,groom,
Aarav,Verma,groom,
CSV

jq -Rs '{csv: .}' guests.csv | curl -s -X PUT "$URL/guests" -H "$AUTH" -d @- | jq -c '.groups[].groupId'

curl -s -X PUT "$URL/tables" -H "$AUTH" -d '{"tables": [
  {"tableId": "T1", "capacity": 6, "tags": ["accessible"]},
  {"tableId": "T2", "capacity": 6, "tags": ["heater"]},
  {"tableId": "T3", "capacity": 5, "tags": ["near gate"]}
]}' | jq -c '.tables[]'
```

The first command prints an id for each family. Rules use these ids:

```text
"g_mama"
"g_chacha"
"g_grandparents"
"solo_nani"
"g_verma"
```

## 4. Add the family rules

```bash
curl -s -X PUT "$URL/rules" -H "$AUTH" -d '{"rules": [
  {"type": "APART", "groupIds": ["g_mama", "g_chacha"], "hard": true,
   "sourceText": "Mamaji and Chachaji have not spoken since 2019"},
  {"type": "NEAR", "groupIds": ["solo_nani"], "tag": "heater", "hard": false,
   "sourceText": "Nani feels the cold"},
  {"type": "AWAY", "groupIds": ["g_verma"], "tag": "near gate", "hard": false,
   "sourceText": "Keep the Vermas away from the cold gate"}
]}' | jq -c '.rules[].type'
```

You don't need a rule for Dadaji. He is marked `accessible` in the guest list, so his family gets an
accessible table automatically.

## 5. Make the first plan

```bash
curl -s -X POST "$URL/plans" -H "$AUTH" -d '{"mode": "fresh"}' \
  | jq -c '.assignments, (.ruleReport[] | [.status, .text])'
```

Everyone has a seat and every rule is kept:

```text
{"g_chacha":"T3","g_grandparents":"T1","g_mama":"T2","g_verma":"T1","solo_nani":"T2"}
["kept","Mamaji and Chachaji have not spoken since 2019"]
["kept","Nani feels the cold"]
["kept","Keep the Vermas away from the cold gate"]
["kept","Grandparents needs an accessible table"]
```

## 6. Handle a late family

Four Sharmas are coming after all. Nani is comfortable by the heater, so lock that seat first. Then add
the Sharmas and ask for a re-plan:

```bash
curl -s -X PATCH "$URL/groups/solo_nani" -H "$AUTH" -d '{"locked": true}' | jq .locked

cat >> guests.csv <<'CSV'
Rohit,Sharma,groom,
Neha,Sharma,groom,
Kabir,Sharma,groom,
Myra,Sharma,groom,
CSV
jq -Rs '{csv: .}' guests.csv | curl -s -X PUT "$URL/guests" -H "$AUTH" -d @- | jq '.groups | length'

curl -s -X POST "$URL/plans" -H "$AUTH" -d '{"mode": "replan"}' | jq '.diff'
```

```json
{
  "movedGuests": [
    "Rahul",
    "Pooja",
    "Aarav"
  ],
  "reprintTables": [
    "T1",
    "T2"
  ],
  "headline": "3 guests moved, 2 place cards to reprint"
}
```

The Vermas moved to make room, every rule is still kept, and the others stayed exactly where they were.

## Next steps

- [How it works](how-it-works.md) explains why the engine chose the Vermas.
- The [API reference](architecture/05-api.md) describes every request.
- [Deploy to AWS](guides/deploy.md) puts the same API on the internet.
