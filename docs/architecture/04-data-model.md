# 4. Data model

## Entities

```mermaid
erDiagram
  EVENT ||--o{ GROUP : has
  GROUP ||--|{ GUEST : contains
  EVENT ||--o{ TABLE : has
  EVENT ||--o{ RULE : has
  EVENT ||--o{ PLAN_VERSION : has
  PLAN_VERSION ||--o{ ASSIGNMENT : contains
  RULE }o--o{ GROUP : references

  EVENT {
    string eventId
    string name
    string editTokenHash
    string publicId
    int    currentVersion
  }
  GROUP {
    string groupId
    string label
    int    size
    bool   locked
  }
  GUEST {
    string guestId
    string name
    string side "bride|groom"
    bool   needsAccessible
  }
  TABLE {
    string tableId
    int    capacity
    list   tags "heater, near_gate, accessible..."
    int    x
    int    y
  }
  RULE {
    string ruleId
    string type "APART|TOGETHER|NEAR|AWAY|ACCESSIBLE|LOCK"
    list   groupIds
    string tag
    bool   hard
    string sourceText
    bool   confirmed
  }
  PLAN_VERSION {
    int    version
    string mode "fresh|replan"
    int    anchorVersion
    map    assignments "groupId → tableId"
    list   ruleReport
    map    diff
    int    solveMs
  }
```

## DynamoDB single-table layout

| PK | SK | Item |
|----|----|------|
| `EVENT#<id>` | `META` | event metadata, `currentVersion`, `publicId` |
| `EVENT#<id>` | `GROUP#<gid>` | group + embedded guest list |
| `EVENT#<id>` | `TABLE#<tid>` | table, capacity, tags, position |
| `EVENT#<id>` | `RULE#<rid>` | structured rule + original text |
| `EVENT#<id>` | `PLAN#<v:0003>` | immutable plan version (zero-padded for ordering) |

- **One query** (`PK = EVENT#id`) loads the whole event for the engine.
- Plan versions are **append-only**. Undo means setting `currentVersion` back.
- Size check: 400 guests in ~120 group assignments is a few KB per plan, far below the 400 KB item limit.

## Rule JSON (contract between parser, UI and engine)

```json
{
  "ruleId": "r_7",
  "type": "APART",
  "groupIds": ["g_mamaji", "g_chachaji"],
  "tag": null,
  "hard": true,
  "sourceText": "Mamaji and Chachaji haven't spoken since 2019",
  "confirmed": true
}
```

This schema is **the** interface between work streams. Change it only through an ADR.
