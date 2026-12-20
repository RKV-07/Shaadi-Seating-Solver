# API reference

The API is the contract between the pages and everything behind them. Bodies and replies are JSON.

Creating a wedding returns a secret `editToken`. **It is shown once**, so the page must keep it. Every
route under `/events/{id}` needs it as `Authorization: Bearer <editToken>`.

| Method | Path | What it does |
|--------|------|--------------|
| `GET` | `/health` | Says the API is up |
| `POST` | `/events` | Creates a wedding |
| `GET` | `/events/{id}` | Returns everything: families, tables, rules, current plan |
| `PUT` | `/events/{id}/guests` | Replaces the guest list |
| `PUT` | `/events/{id}/tables` | Replaces the tables |
| `PUT` | `/events/{id}/rules` | Replaces the confirmed rules |
| `PATCH` | `/events/{id}/groups/{gid}` | Changes `locked` or `needsAccessible` on a family |
| `POST` | `/events/{id}/plans` | Makes a plan and saves it as the next version |
| `GET` | `/events/{id}/plans/{v}` | Returns one version |
| `POST` | `/events/{id}/rules/parse` | Plain words to proposed rules, not saved |
| `POST` | `/events/{id}/publish` | Writes the current plan to the public `seats.json` |

`PUT` always **replaces the whole list**. To add one family, send the full list with that family in it.

## Create a wedding

```json
// POST /events
{ "name": "Ananya weds Arjun" }

// 201
{ "eventId": "…", "editToken": "…", "publicId": "…" }
```

## Guests

```json
// PUT /events/{id}/guests
{ "csv": "name,family,side,accessible\nRohit,Sharma,groom,\nDadaji,Sharma,groom,yes\nNani,,bride," }
```

The first row must be a header, and only `name` is required. Cells pasted from a spreadsheet work too.
A guest with no family becomes a group of their own. The reply lists the `groups` with their `groupId`,
which rules and locks refer to.

## Tables

```json
// PUT /events/{id}/tables
{ "tables": [ { "tableId": "T1", "capacity": 8, "tags": ["heater", "accessible"] } ] }
```

Tags are free text, stored in lower case with underscores: `Near Gate` becomes `near_gate`. Optional
whole numbers `x` and `y` can hold a position for drawing.

## Rules

```json
// PUT /events/{id}/rules
{ "rules": [
  { "type": "APART", "groupIds": ["g_mama", "g_chacha"], "hard": true,
    "sourceText": "Mamaji and Chachaji haven't spoken since 2019" },
  { "type": "NEAR", "groupIds": ["solo_nani"], "tag": "heater", "hard": false }
] }
```

The fields are explained in [the data model](04-data-model.md#rules).

## Plans

```json
// POST /events/{id}/plans
{ "mode": "replan" }

// 201 (shortened)
{
  "version": 3,
  "anchorVersion": 2,
  "mode": "replan",
  "optimal": true,
  "solveMs": 450,
  "assignments": { "g_sharma": "T4", "solo_nani": "T2" },
  "diff": {
    "movedGuests": ["Rohit", "Neha", "Kabir"],
    "reprintTables": ["T4", "T9"],
    "headline": "3 guests moved, 2 place cards to reprint"
  },
  "ruleReport": [
    { "ruleId": "r_1", "text": "…", "hard": true, "status": "kept" },
    { "ruleId": "r_2", "text": "…", "hard": false, "status": "broken",
      "reason": "No table is tagged heater." }
  ]
}
```

`assignments` maps families to tables; guest names come from the `groups` in `GET /events/{id}`. `diff`
is `null` for the very first plan. The optional `moveWeight` (0 to 10000) is explained in
[the seating engine](03-seating-engine.md#what-matters-most).

## Errors

Every error looks like `{ "error": "a sentence you can show to Priya" }`.

| Status | Meaning |
|--------|---------|
| 400 | Something in the request is wrong; the message says what |
| 401 | The token is missing or wrong, or there is no such wedding |
| 404 | No such family or plan version |
| 422 | No plan is possible. `blockers` lists the reasons, and nothing is saved |

## Rules in plain words

```json
// POST /events/{id}/rules/parse
{ "text": "Mamaji and Chachaji haven't spoken since 2019. Nani must sit near a heater." }

// 200
{ "rules": [
    { "type": "APART", "groupIds": ["g_mama", "g_chacha"], "tag": null, "hard": true,
      "sourceText": "Mamaji and Chachaji haven't spoken since 2019", "confirmed": false },
    { "type": "NEAR", "groupIds": ["solo_nani"], "tag": "heater", "hard": true,
      "sourceText": "Nani must sit near a heater", "confirmed": false } ],
  "unread": [],
  "parser": "claude" }
```

**Nothing is saved.** The planner shows each proposal; Priya confirms or discards it, and the confirmed
list is saved with `PUT /rules`, which accepts these objects as they are.

- Claude (Claude Opus 5.5 on Amazon Bedrock) reads the text. Its reply must follow a JSON schema built
  for this wedding, so it can only name families and table tags that exist. The API then re-checks
  every rule; anything the engine cannot use goes into `unread` with its original words.
- `parser` says who read the text. It is `keywords` when no model is configured (the laptop server), or
  when Bedrock is unreachable or declines; a `notice` then explains the fallback. Keywords catch the
  common phrasings only, so `unread` grows.
- It needs guests first, because rules name families. Text is at most 2,000 characters.

## Publish

```json
// POST /events/{id}/publish   (no body)

// 200
{ "version": 3, "guests": 412,
  "finderUrl": "https://<site>/find.html?e=<publicId>" }
```

Copies the **current** plan into `w/<publicId>/seats.json` in the site bucket, replacing any earlier
copy. Send `finderUrl` to guests. Publishing again after a re-plan updates the same link; phones and
CloudFront may keep the old copy for up to 60 seconds.

It answers `400` when there is no plan yet, or when a family was added after the last plan and so has
no table. Re-plan, then publish.

## Published file

```json
{ "event": "Ananya weds Arjun",
  "seats": [ { "name": "Kamla Devi", "table": "T2" } ] }
```

Names and table numbers only, sorted by name. No families, sides, accessibility needs or tokens.
