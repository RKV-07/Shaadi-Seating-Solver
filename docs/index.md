---
hide:
  - navigation
---

# Shaadi Seating

**Wedding seating plans that survive last-minute changes.**

Four hundred guests. Fifty tables. Two uncles who haven't spoken since 2019. After days of work the
seating plan is finally done, the place cards are printed, and then a family of four calls to say they
are coming after all.

The hard part of a seating plan isn't making it. It's **changing it without starting again**. Shaadi
Seating builds a plan that respects the family's rules, and when something changes, it finds the new plan
that moves the fewest people:

> **3 guests moved, 2 place cards to reprint**

[Try it in five minutes](quickstart.md){ .md-button .md-button--primary }
[See how it works](how-it-works.md){ .md-button }

## What it does

<div class="grid cards" markdown>

-   **Plans around real families**

    ---

    Keep people apart, keep them together, put Nani near a heater, give Dadaji a table his wheelchair
    can reach. Families always sit together.

-   **Changes as little as possible**

    ---

    A re-plan starts from the plan you already have. Every guest who changes table counts against it,
    so people move only when there is a good reason.

-   **Explains itself**

    ---

    If a rule can't be kept, you still get a plan, with the broken rule clearly marked and a reason.
    If no plan is possible, you are told what to fix.

-   **Fast enough to experiment**

    ---

    In our tests, re-planning 400 guests took under two seconds on a laptop, so trying an idea is easy.

</div>

## How it works, briefly

You provide the guests, the tables and the rules. A constraint solver, the kind of software used for
timetables and delivery routes, searches for the best arrangement. Every plan is saved as a numbered
version, so a new plan can always be compared with the one before.

An AI model has one supporting role: translating rules written in plain words into a form the solver
understands. It never decides where anyone sits.

## Project status

Shaadi Seating is being built for Winter Hacks 2026 (AWS × WeMakeDevs), 17 to 20 December.

| Component | Status |
|-----------|--------|
| Seating engine | Available |
| API | Available locally |
| AWS deployment | Defined in code, not yet deployed |
| Rules in plain words (Amazon Bedrock) | Available locally with the keyword reader; Claude after the first deploy |
| Planner page, seat finder and publishing | Available locally |

## Find your way around

| You want to | Go to |
|-------------|-------|
| See it working | [Quickstart](quickstart.md) |
| Understand the idea through an example | [How it works](how-it-works.md) |
| Understand the design | [Architecture overview](architecture/overview.md) |
| Build a page on top of it | [API reference](architecture/05-api.md) |
| Run it in your own AWS account | [Deploy to AWS](guides/deploy.md) |
| Change the code | [Develop and test](guides/develop.md) |
| Know why we chose something | [Decisions](adr/index.md) |
