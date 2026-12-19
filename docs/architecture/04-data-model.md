# 4. Data model

A wedding is an **event**. It has families (**groups**) made of guests, **tables**, **rules** that refer
to families, and a growing list of **plan versions** that say which family sits at which table.

```mermaid
erDiagram
  EVENT ||--o{ GROUP : has
  GROUP ||--|{ GUEST : contains
  EVENT ||--o{ TABLE : has
  EVENT ||--o{ RULE : has
  EVENT ||--o{ PLAN : has
  RULE }o--o{ GROUP : "refers to"

  EVENT {
    string eventId
    string name
    string editTokenHash "never the token itself"
    string publicId
    int    currentVersion "the plan in use, 0 if none"
    int    lastVersion "highest number handed out"
  }
  GROUP {
    string groupId
    string label
    bool   locked
    bool   needsAccessible
  }
  GUEST {
    string guestId
    string name
    string side
    bool   needsAccessible
  }
  TABLE {
    string tableId
    int    capacity
    list   tags
    int    x "optional"
    int    y "optional"
  }
  RULE {
    string ruleId
    string type
    list   groupIds
    string tag
    bool   hard
    string sourceText
    bool   confirmed
  }
  PLAN {
    int    version
    string mode "fresh or replan"
    int    anchorVersion
    map    assignments "groupId to tableId"
    list   guestIds "everyone seated"
    list   ruleReport
    map    diff
    bool   optimal
    int    solveMs
  }
```

## Ids

A family's id comes from its name: *Sharma* is always `g_sharma`, and a guest without a family gets
`solo_` plus their name. Names with other scripts or punctuation get a short hash. Because the same name
always gives the same id, Priya can import the list again without losing locks and rules. Renaming a
family makes it a new family.

## How it sits in DynamoDB

Everything is in one table. Items of the same wedding share a partition key (`PK`), and the sort key
(`SK`) says what each item is:

| PK | SK | Item |
|----|----|------|
| `EVENT#<id>` | `META` | Name, token hash, version numbers |
| `EVENT#<id>` | `GROUP#<groupId>` | A family with its guests inside |
| `EVENT#<id>` | `TABLE#<tableId>` | A table |
| `EVENT#<id>` | `RULE#<ruleId>` | A rule |
| `EVENT#<id>` | `PLAN#<0003>` | A plan version, zero-padded so versions sort in order |

This suits us because we always work on one wedding at a time, and DynamoDB can fetch items that share a
partition key with one fast query per kind.

Plans are only ever added. DynamoDB hands out the version number in a single step, so two people pressing
*Re-plan* at the same moment get two different versions and neither is lost.

## Rules

This format is shared by the planner page, the Bedrock parser and the engine. Please agree with the team
before changing it.

```json
{
  "ruleId": "r_7",
  "type": "APART",
  "groupIds": ["g_mama", "g_chacha"],
  "tag": null,
  "hard": true,
  "sourceText": "Mamaji and Chachaji haven't spoken since 2019",
  "confirmed": true
}
```

| Field | Notes |
|-------|-------|
| `type` | `APART`, `TOGETHER`, `NEAR`, `AWAY` or `ACCESSIBLE`. [What they mean](03-seating-engine.md#the-rules) |
| `groupIds` | At least two families for `APART` and `TOGETHER`, otherwise at least one |
| `tag` | Required for `NEAR` and `AWAY`, otherwise `null` |
| `hard` | `true` means break it only if there is no other way |
| `sourceText` | Priya's own words, shown in the report |
| `ruleId`, `confirmed` | Filled in by the API if left out |
