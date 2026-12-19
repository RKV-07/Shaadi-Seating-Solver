# 0002. OR-Tools CP-SAT for the seating engine

- **Status:** Accepted. Hosting superseded by [0005](0005-one-lambda.md), explanations by [0006](0006-rules-as-penalties.md)
- **Date:** 2026-12-11

## Context
Seating is a constrained assignment problem: capacities, apart/together pairs, table tags, locks, plus a **minimum-disruption** re-plan objective. We need it to be fast (re-plan 400 guests in < 2 s) and able to explain why a rule fails.

## Decision
Use Google OR-Tools **CP-SAT** in Python. Seat **groups**, not individual guests. Re-plan with a weighted lexicographic objective (moves ≫ soft penalties). Explain failures with assumption literals.

## Alternatives considered
- **Greedy + local search:** simple, but has no optimality guarantee and no principled explanations.
- **MILP (PuLP/CBC):** works, but CP-SAT is faster on boolean assignment problems and offers infeasibility assumptions.
- **Asking an LLM to seat people:** non-deterministic, unverifiable and slow (see [ADR 0003](0003-llm-only-parses-rules.md)).

## Consequences
- The OR-Tools wheel is large, so the engine ships as a **container-image Lambda**, separate from the API.
- It is a strong interview topic: modelling, objective design and the best vs least disruptive trade-off.
- Risk: cold start. Mitigation: provisioned concurrency for the demo, or Fargate.
