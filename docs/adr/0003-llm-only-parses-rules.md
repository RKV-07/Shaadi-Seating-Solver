# 0003. The LLM only parses rules and never seats anyone

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
Family rules arrive as free text (*“Nani shouldn't sit near the cold gate”*). An LLM is good at turning that into structure, but it is poor at guaranteeing that a 400-guest plan satisfies every constraint.

## Decision
Amazon Bedrock is called only by `POST /rules/parse`. It returns proposed rules in the fixed JSON schema (see [Data model](../architecture/04-data-model.md)), using the event's group names as the only allowed references. Priya **confirms** every rule before it is saved. The solver never calls the LLM.

## Consequences
- Plans are deterministic, testable and explainable.
- An LLM mistake is caught at the confirmation step, before it reaches the plan.
- The demo still shows meaningful AI on AWS (Bedrock).
- The UI needs an edit form for each rule type as a fallback when parsing fails.
