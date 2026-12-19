# How it works

This page explains the ideas behind Shaadi Seating by following one small wedding. It uses the same guests
as the [quickstart](quickstart.md), but you don't need to run anything.

## The wedding

Priya has ten guests in five families, and three tables.

| Family | Guests | What matters |
|--------|--------|--------------|
| Mama | 2 | Must not share a table with Chacha |
| Chacha | 2 | Must not share a table with Mama |
| Grandparents | 2 | Dadaji needs an accessible table |
| Nani | 1 | Would like to be near a heater |
| Verma | 3 | Would rather not sit by the cold gate |

| Table | Seats | Tags |
|-------|-------|------|
| T1 | 6 | `accessible` |
| T2 | 6 | `heater` |
| T3 | 5 | `near_gate` |

## Step 1: the first plan

Priya doesn't say *how* to seat people, only what a good plan looks like. The engine considers the possible
arrangements and returns one that keeps every rule:

| T1 (6 seats) | T2 (6 seats) | T3 (5 seats) |
|--------------|--------------|--------------|
| Grandparents (2), Verma (3) | Mama (2), Nani (1) | Chacha (2) |

This is saved as **version 1**.

## Step 2: a family calls

The four Sharmas are coming. T1 has one free seat, and T2 and T3 have three each. There are seven free
seats in total, but nowhere that four people can sit together. **Someone has to move.** The question is who.

Starting again would give Priya a valid plan, but it could move anyone. A re-plan treats version 1 as the
**anchor**, so every guest who leaves their table counts against the new plan.

## Step 3: two good answers

The best answer depends on what Priya cares about.

=== "Nani is free to move"

    | T1 | T2 | T3 |
    |----|----|----|
    | Grandparents, Verma | Mama, **Sharma** | Chacha, **Nani** |

    **1 guest moved, 2 place cards to reprint.** Only Nani moves, which frees the fourth seat at T2. The
    price is that Nani no longer has a heater. The report marks that rule as broken, so Priya finds out now
    and not at the wedding.

=== "Nani is locked"

    | T1 | T2 | T3 |
    |----|----|----|
    | Grandparents, **Sharma** | Mama, Nani, **Verma** | Chacha |

    **3 guests moved, 2 place cards to reprint.** Priya locked Nani's seat before re-planning. Now the
    smallest change is to move the Vermas to T2, and every rule is kept.

Neither answer is wrong. The engine finds the smallest change, and Priya decides what must not change.

## The ideas behind it

### Not all rules are equal

When everything can't be satisfied, the engine gives things up in a fixed order:

1. **Never:** a seat for everyone, table capacity and locked families.
2. **Only if unavoidable:** hard rules, such as keeping Mama and Chacha apart.
3. **As little as possible:** moving guests who already have a seat.
4. **First to go:** soft rules, such as Nani's heater.

That is why Nani was moved in the first answer. By default, moving fewer people matters more than a soft
rule. Priya can make the rule hard, lock the seat, or lower the cost of moving someone.

### A plan even when rules conflict

Families contradict each other. Rather than refusing, the engine returns the best plan it can, lists the
rules it broke and gives a reason for each. It refuses only when no plan could work, for example when there
are more guests than seats, and then it says what to fix.

### AI translates, the solver decides

Once the Bedrock integration is built, Priya will be able to write *"keep Mamaji and Chachaji apart"* and
have it turned into a rule to confirm. The language model stops there. A solver is the right tool for the
seating itself, because it checks every seat and every rule instead of guessing.

### Plans are versions

Re-planning adds version 2 and leaves version 1 untouched. That makes the comparison between them
possible, and it means a plan is never lost.

## Learn more

- [Seating engine](architecture/03-seating-engine.md): how these ideas become a model the solver understands
- [Architecture overview](architecture/overview.md): how the parts of the system connect
