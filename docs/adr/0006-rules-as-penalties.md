# 0006. Broken rules are penalties, not errors

- **Status:** Accepted
- **Date:** 2026-12-19

## Context
[ADR 0002](0002-cp-sat-solver.md) planned to treat hard rules as absolute and, when they conflict, use the solver's assumptions to find out which ones clash. That tells Priya there is a problem but still leaves her without a plan.

## Decision
Every rule, hard or soft, can be broken at a price. A broken hard rule costs more than moving every guest and breaking every soft rule combined. Only seating everyone, table capacity and locks are absolute.

## Consequences
- Priya gets the best possible plan even when family rules contradict each other.
- One solve does everything, which keeps it fast.
- A plan can contain a broken hard rule, so the planner page **must show broken rules clearly**.
- Reasons are simple checks. They name an obvious cause, but not always the exact set of rules that clash.
