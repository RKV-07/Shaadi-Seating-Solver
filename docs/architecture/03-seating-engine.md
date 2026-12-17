# 3. Seating engine

The engineering core and the interview deep dive. It is a **pure function**:

```text
solve(event: Guests + Groups + Tables + Rules + Locks,
      mode: "fresh" | "replan",
      anchor: Plan | None) -> Plan + RuleReport + Diff
```

## Components

```mermaid
flowchart LR
  IN[Event snapshot] --> B[Model builder]
  ANCHOR[Anchor plan vN] --> B
  B --> F{Feasible with<br/>all hard rules?}
  F -- no --> X[Explainer<br/>find conflicting rules]
  X --> R[Relax the named soft-able rules<br/>or report hard blockers]
  R --> B
  F -- yes --> O[Optimiser<br/>lexicographic objective]
  O --> D[Diff vs anchor]
  O --> REP[Rule report<br/>kept / broken + reason]
  D --> OUT[Plan vN+1]
  REP --> OUT
```

## Model

**Unit of seating = group** (a family, or a single guest). Families stay together by construction, and there are far fewer variables.

| Symbol | Meaning |
|--------|---------|
| `x[g,t] ∈ {0,1}` | group `g` sits at table `t` |
| `size[g]` | headcount of the group |
| `cap[t]` | seats at the table |
| `tags[t]` | `heater`, `near_gate`, `accessible`, `near_stage`, … |

### Hard constraints

| Rule | Encoding |
|------|----------|
| Everyone seated once | `Σ_t x[g,t] = 1` |
| Capacity | `Σ_g size[g]·x[g,t] ≤ cap[t]` |
| `APART(a,b)` | `x[a,t] + x[b,t] ≤ 1` for all `t` |
| `ACCESSIBLE(g)` | `x[g,t] = 0` for tables without the `accessible` tag |
| `LOCK(g,t*)` | `x[g,t*] = 1` |

### Soft constraints (weighted penalty)

| Rule | Encoding | Default weight |
|------|----------|----------------|
| `NEAR(g, heater)` | penalty if `g` is at a table without the tag | 10 |
| `AWAY(g, near_gate)` | penalty if `g` is at a tagged table | 10 |
| `TOGETHER(g1,g2)` | penalty if they are at different tables | 5 |

Any rule can be marked hard or soft. Priya decides at confirmation time.

## First plan vs re-plan

```mermaid
flowchart TB
  subgraph Fresh
    A1[minimise soft penalties]
  end
  subgraph Replan
    B1["moved[g] = 1 if table(g) ≠ anchor(g)"]
    B2["minimise  M · Σ size[g]·moved[g]  +  soft penalties"]
    B1 --> B2
  end
```

- **Lexicographic priority:** hard rules first, then **fewest people moved**, then soft-rule score. `M` is set larger than the maximum possible soft penalty, so one move always costs more than any soft gain.
  *Alternative:* a two-pass solve that minimises moves, fixes that value, then minimises penalties. It is cleaner to explain but takes twice as long.
- The **best** vs **least disruptive** trade-off can be exposed as a slider (`M` small means a better plan with more moves). This is a good demo and interview talking point.
- New groups (the late RSVP) have no anchor, so they cost no move.

## Explaining broken rules

1. Each rule `r` gets an enable literal `e_r`. Its constraint only applies when `e_r` is true (`OnlyEnforceIf`).
2. Solve the feasibility problem with all `e_r` as **assumptions**.
3. If it is infeasible, CP-SAT returns a subset of assumptions that together cause the conflict. Map them back to human text, for example *“NEAR heater for Nani conflicts with LOCK on 4 heater tables (all full).”*
4. **Fallback** if (3) misbehaves in the spike: remove rules one at a time, in order of user priority, until the model is feasible.

!!! warning "Day 1 spike"
    Check that `add_assumptions` with `sufficient_assumptions_for_infeasibility()` behaves as expected with our model and solver parameters. Benchmark 400 guests / 50 tables / 30 rules.

## Diff

```text
moved_guests   = [g for g in guests if new.table(g) != anchor.table(g) and g in anchor]
reprint_tables = {anchor.table(g), new.table(g) for g in moved_guests} ∪ tables_of(new_guests)
```

The UI headline is *“3 guests moved, 2 place cards to reprint.”*

## Performance targets

| Case | Target |
|------|--------|
| 400 guests, ~120 groups, 50 tables, first plan | < 5 s (time-limited; best found) |
| Same, re-plan after adding 1 family | **< 2 s**, ≤ 5 moves |
| Infeasible explanation | < 3 s |

## Test strategy

- Unit tests per constraint, using tiny hand-made events where the expected answer is obvious.
- Property tests: every output plan satisfies every hard rule (a checker independent of the solver).
- A `bench.py` that generates synthetic weddings of size N and prints time and moves. These are the numbers for the video.
