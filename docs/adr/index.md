# Architecture Decision Records

An ADR is a short, numbered note that records **one** decision. Do not edit old ADRs. To change
a decision, add a new ADR that *supersedes* the old one.

| # | Decision | Status |
|---|----------|--------|
| [0001](0001-docs-as-code.md) | Docs as code with MkDocs Material + Mermaid | Accepted |
| [0002](0002-cp-sat-solver.md) | OR-Tools CP-SAT for the seating engine | Accepted |
| [0003](0003-llm-only-parses-rules.md) | The LLM only parses rules and never seats anyone | Accepted |
| [0004](0004-aws-region.md) | AWS region (ap-south-1 if Bedrock allows, else us-east-1) | Proposed |
| [0005](0005-one-lambda.md) | One Lambda for the API and the engine | Accepted |
| [0006](0006-rules-as-penalties.md) | Broken rules are penalties, not errors | Accepted |

## Template

Copy this into `docs/adr/NNNN-short-title.md` and add it to `nav` in `mkdocs.yml`.

```markdown
# NNNN. Title

- **Status:** Proposed | Accepted | Superseded by NNNN
- **Date:** YYYY-MM-DD

## Context
What forces are at play? What problem needs a decision?

## Decision
What we chose.

## Consequences
What gets easier, what gets harder, what we must watch.
```
