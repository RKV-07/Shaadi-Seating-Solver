# 0005. One Lambda for the API and the engine

- **Status:** Accepted
- **Date:** 2026-12-19

## Context
[ADR 0002](0002-cp-sat-solver.md) assumed OR-Tools was too large for a normal Lambda package, so the engine would be a separate container image. We measured it: with its libraries it is 158 MB unzipped, and the limit is 250 MB. We also have about a day left.

## Decision
Package the API and the engine together in one zip Lambda. This replaces the hosting part of ADR 0002; using CP-SAT still stands.

## Consequences
- No Docker, no image registry, one thing to deploy and one place to read logs.
- The engine stays a separate folder that knows nothing about AWS, so splitting it out later is easy.
- Every cold start loads OR-Tools, even for simple calls. Importing it took about 1.4 s on a laptop; it has not been measured on Lambda.
- About 90 MB of room is left for other libraries.
