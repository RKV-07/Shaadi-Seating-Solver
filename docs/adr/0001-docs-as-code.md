# 0001. Docs as code with MkDocs Material + Mermaid

- **Status:** Accepted
- **Date:** 2026-12-11

## Context
We need an architecture map that the team can iterate on quickly before coding starts on 17 Dec. It must stay minimal and organised, and it will become the design-doc README in the submission.

## Decision
Plain Markdown in `docs/`, with diagrams as Mermaid code blocks, served locally and optionally on GitHub Pages by MkDocs Material. Decisions are recorded as ADRs.

## Consequences
- Diagrams are text, so they can be diffed and reviewed in PRs.
- The same files render on GitHub with no build step.
- There is one small dependency (`mkdocs-material`), and it is only needed for the local site.
- Mermaid is less free-form than a drawing tool. That is acceptable for architecture boxes and sequences.
