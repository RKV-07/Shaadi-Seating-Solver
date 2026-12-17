# 5. API

REST over API Gateway (HTTP API). Every route except `POST /events` needs `Authorization: Bearer <editToken>`.

| Method | Path | Does | Calls |
|--------|------|------|-------|
| `POST` | `/events` | Create an event; returns `eventId`, `editToken` (shown once) and `publicId` | DynamoDB |
| `GET` | `/events/{id}` | Full event snapshot (groups, tables, rules, current plan) | DynamoDB |
| `PUT` | `/events/{id}/guests` | Import CSV/pasted rows and group them by family column | DynamoDB |
| `PUT` | `/events/{id}/tables` | Save venue tables and tags | DynamoDB |
| `POST` | `/events/{id}/rules/parse` | `{text}` → **proposed** rules (not saved) | Bedrock |
| `PUT` | `/events/{id}/rules` | Save rules that Priya has confirmed | DynamoDB |
| `PATCH` | `/events/{id}/groups/{gid}` | Lock/unlock a group, update its size or accessibility | DynamoDB |
| `POST` | `/events/{id}/plans` | `{mode: "fresh" \| "replan", moveWeight?}` → new plan version | Engine |
| `GET` | `/events/{id}/plans/{v}` | One version, with its rule report and diff | DynamoDB |
| `POST` | `/events/{id}/publish` | Write `published/{publicId}/seats.json` | S3 |

## Example: re-plan

```http
POST /events/e_42/plans
{ "mode": "replan", "moveWeight": 1000 }
```

```json
{
  "version": 3,
  "anchorVersion": 2,
  "solveMs": 840,
  "diff": {
    "movedGuests": ["Rohit Sharma", "Neha Sharma", "Kabir Sharma"],
    "reprintTables": ["T4", "T9"],
    "headline": "3 guests moved, 2 place cards to reprint"
  },
  "ruleReport": [
    { "ruleId": "r_2", "status": "kept" },
    { "ruleId": "r_5", "status": "broken",
      "reason": "All 4 heater tables are locked or full" }
  ]
}
```

## Published file (public)

```json
{ "event": "Ananya weds Arjun",
  "seats": [ { "name": "Kamla Devi", "table": "T2" }, ... ] }
```
