# Glossary

The words used in the docs, the API and the code.

| Term | Meaning |
|------|---------|
| **Anchor** | The plan a re-plan starts from and is compared with |
| **Assignment** | Which table a family sits at |
| **Blocker** | A problem that makes every plan impossible, such as too few seats |
| **CP-SAT** | The solver we use, part of Google's OR-Tools |
| **Diff** | The difference between a plan and its anchor: who moved and which cards to reprint |
| **Edit token** | The secret that allows someone to view and change a wedding |
| **Event** | One wedding with all its data |
| **Fresh plan** | A plan made without trying to keep people where they were |
| **Group** | A family in the code and API. Always seated together. A guest without a family is a group of one |
| **Hard rule** | A rule that is broken only when there is no other way |
| **Lock** | Keeps a family at its current table |
| **Move weight** | How strongly a re-plan avoids moving people |
| **Planner** | The person arranging the seating. In our examples, Priya |
| **Public id** | The random name that the published seat list will use |
| **Re-plan** | A new plan that moves as few guests as possible |
| **Rule report** | The list of rules in a plan, each marked as kept or broken |
| **Soft rule** | A preference, given up before guests are moved |
| **Tag** | A label on a table, such as `heater` or `accessible` |
| **Version** | The number of a saved plan. Versions are never changed |
