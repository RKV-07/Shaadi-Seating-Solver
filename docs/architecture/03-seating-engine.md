# Seating engine

The engine is the heart of the project. It is a plain Python function in `engine/`:

```text
solve(event, mode, anchor, move_weight) -> plan, rule report, diff
```

- `event` is the guest families, the tables and the confirmed rules.
- `mode` is `fresh` for a first plan or `replan` for the smallest change.
- `anchor` is the plan Priya is using now, if there is one.

## The idea

We don't write steps for arranging people. We describe **what a good plan looks like** and hand that to
CP-SAT, a solver from Google's OR-Tools, which searches for the best plan that fits the description.

The basic unit is a **family** (called a *group* in the code), not a single guest. Families always sit
together, and it turns 400 decisions into about 115. A guest without a family is a group of one.

For every family and every table there is one yes/no question: *does this family sit here?* Everything
else is a statement about those answers.

## What matters most

When a plan can't satisfy everything, the engine gives up the least important things first:

| Priority | What | Can it be broken? |
|----------|------|-------------------|
| 1 | Everyone has a seat, no table is over capacity, locked families stay put | Never |
| 2 | Hard rules | Only if there is no other way |
| 3 | Guests stay where they were (re-plan only) | As few moves as possible |
| 4 | Soft rules | Yes, if keeping them would cost a move or a hard rule |

This becomes a single score to minimise. Each level's weight is larger than all the levels below it
added together, so many small wishes can never outvote something more important.

Priya can change the balance between levels 3 and 4 with `moveWeight`. A low value means *"I don't mind
moving people if the plan gets better."*

## The rules

| Rule | Meaning | Cost if soft and broken |
|------|---------|------|
| `APART` | These families sit at different tables | 5 |
| `TOGETHER` | These families share one table | 5 |
| `NEAR` + tag | Sit at a table with this tag, such as `heater` | 10 |
| `AWAY` + tag | Avoid tables with this tag, such as `near_gate` | 10 |
| `ACCESSIBLE` | Sit at a table tagged `accessible` | 10 |

A family with anyone marked as needing access gets a hard `ACCESSIBLE` rule automatically.

**Locking** isn't a rule. It is a switch on a family meaning *"don't move them from where they are"*, so
it only has an effect once there is a plan.

## When a rule can't be kept

Each rule has an on/off switch inside the model. Turning it off costs points, so the solver does that
only when it has to. Two conflicting rules therefore still produce a usable plan with one broken rule,
rather than an error ([ADR 0006](../adr/0006-rules-as-penalties.md)).

The report says why, for example *"No table is tagged heater"* or *"A is locked at T2"*. If there is no
single clear cause, it says that keeping the rule would break other rules or move more guests.

Some problems have no plan at all. Those come back as **blockers** that Priya can act on:

- more guests than seats
- a family larger than the biggest table
- too many guests locked at one table
- families that can't be arranged without splitting one

## The diff

The diff compares the new plan with the anchor, guest by guest. A guest counts as *moved* only if they
were in the old plan and their table changed; late arrivals are not counted. The tables to reprint are
the old and new tables of everyone who moved, plus the tables of newly added guests.

> 3 guests moved, 2 place cards to reprint

## Speed

Measured on a laptop over 20 generated weddings, each with 400 guests, 50 tables and 30 rules:

| Case | Target | Slowest of 20 |
|------|--------|---------------|
| First plan | 5 s | 1.9 s |
| Re-plan after adding a family of 6 | 2 s | 1.6 s |

Every plan was proven to be the best possible, and the re-plans moved between 0 and 5 guests. Run
`python -m engine.bench` for a quick measurement of your own. **We have not measured it on Lambda yet.** The
solver stops after 8 seconds and returns the best plan so far, with `optimal: false`.

## The same input gives the same plan

A wedding often has several equally good plans. The solver runs on a single thread, so it always reaches the
same one; with several threads, the winner depends on which finishes first. In our tests one thread was just
as fast. The exception is a search that hits the 8-second limit, where the result depends on how far it got.

## How we test it

`engine/rules.py` decides whether a finished plan keeps a rule, without using the solver. The tests use
it as an independent judge, on small weddings with an obvious answer and on randomly generated ones.
