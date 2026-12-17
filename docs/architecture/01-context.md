# 1. System context

Who touches the system, and what sits outside it.

```mermaid
flowchart TB
  PRIYA([Priya<br/>planner · cousin with the guest list])
  FAMILY([Family members<br/>send changes on WhatsApp])
  GUEST([Wedding guests<br/>on phones])
  SS[[Shaadi Seating]]
  BEDROCK[(Amazon Bedrock<br/>LLM)]
  WA[WhatsApp<br/>outside the system]

  FAMILY -. late RSVPs, requests .-> WA -. Priya reads .-> PRIYA
  PRIYA -- guests, rules, venue, changes --> SS
  SS -- plan, reasons, diff --> PRIYA
  SS -- parse plain-word rules --> BEDROCK
  PRIYA -- shares seat-finder link --> WA -. link .-> GUEST
  GUEST -- "my name?" --> SS
  SS -- "Table 7" --> GUEST
```

## Actors

| Actor | Needs | Gets |
|-------|-------|------|
| **Priya** (planner) | A valid plan fast; a minimal-change fix 36 h before the wedding | Plan, kept/broken rule list with reasons, diff of moves, printable list |
| **Guests** | Find their table without asking anyone | A mobile page: type a name, see the table |
| **Family** | Their constraints respected | Indirectly, through Priya |

## Out of scope (on purpose)

- WhatsApp integration: Priya pastes the link herself.
- Catering counts, invitations and budgets (cut in the overview).
- Live RSVP collection: guests are imported, and changes are typed by Priya.
