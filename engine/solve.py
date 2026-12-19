"""The seating engine: a pure function from an event to a plan. No AWS in here.

We describe what a good plan is, and CP-SAT searches for the best one. Priorities:
  1. always true:  everyone seated, no table over capacity, locked families stay put
  2. break as few hard rules as possible
  3. move as few guests as possible (re-plan only)
  4. break as few soft rules as possible
"""
import time

from ortools.sat.python import cp_model

from engine.report import build_diff, build_report, find_blockers
from engine.rules import active_rules, can_use

SOFT_WEIGHTS = {"NEAR": 10, "AWAY": 10, "ACCESSIBLE": 10, "TOGETHER": 5, "APART": 5}


def solve(event, mode="fresh", anchor=None, move_weight=None, time_limit=8.0):
    started = time.monotonic()
    tables = {t["tableId"]: t for t in event["tables"]}
    groups = {g["groupId"]: g for g in event["groups"]}
    size = {gid: len(g["guests"]) for gid, g in groups.items()}
    rules = active_rules(event)

    # Where each family sat in the previous plan (the "anchor"), if that table still exists.
    before = {g: t for g, t in (anchor or {}).get("assignments", {}).items()
              if g in groups and t in tables}
    locks = {g: before[g] for g in groups if groups[g].get("locked") and g in before}

    blockers = find_blockers(groups, size, tables, locks)
    if blockers:
        return {"status": "infeasible", "blockers": blockers}

    # x[g, t] is a yes/no decision: does family g sit at table t?
    model = cp_model.CpModel()
    x = {(g, t): model.new_bool_var(f"{g}@{t}") for g in groups for t in tables}

    # Priority 1: never negotiable.
    for g in groups:
        model.add_exactly_one(x[g, t] for t in tables)
    for t, table in tables.items():
        model.add(sum(size[g] * x[g, t] for g in groups) <= table["capacity"])
    for g, t in locks.items():
        model.add(x[g, t] == 1)

    # Each rule gets an on/off switch, kept[i]. Switching a rule off costs points, so the
    # solver does it only when it must. That is why we get a plan even if rules conflict.
    kept = []
    for i, rule in enumerate(rules):
        on = model.new_bool_var(f"kept_{i}")
        kept.append(on)
        members = rule["groupIds"]
        for t, table in tables.items():
            if rule["type"] == "APART":
                model.add(sum(x[g, t] for g in members) <= 1).only_enforce_if(on)
            elif rule["type"] == "TOGETHER":
                for g in members[1:]:
                    model.add(x[g, t] == x[members[0], t]).only_enforce_if(on)
            elif not can_use(rule["type"], rule.get("tag"), table):
                for g in members:
                    model.add(x[g, t] == 0).only_enforce_if(on)

    # Priorities 2-4 become one score. Each weight is bigger than everything below it
    # added together, so a lower priority can never outvote a higher one.
    soft_cost = [SOFT_WEIGHTS[r["type"]] * (1 - on) for r, on in zip(rules, kept) if not r["hard"]]
    hard_broken = [1 - on for r, on in zip(rules, kept) if r["hard"]]
    moved = []
    if mode == "replan":
        moved = [size[g] * (1 - x[g, t]) for g, t in before.items()]
    max_soft = sum(SOFT_WEIGHTS[r["type"]] for r in rules if not r["hard"])
    # A small move_weight means "a better plan is worth moving more people".
    move_cost = max_soft + 1 if move_weight is None else move_weight
    hard_cost = move_cost * sum(size[g] for g in before) + max_soft + 1
    model.minimize(hard_cost * sum(hard_broken) + move_cost * sum(moved) + sum(soft_cost))

    # Start the search from the old plan: the best re-plan is usually close to it.
    for g, t in before.items():
        model.add_hint(x[g, t], 1)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 1  # threads race, so more than one gives different plans each run
    solver.parameters.random_seed = 1
    status = solver.solve(model)
    if status == cp_model.INFEASIBLE:
        return {"status": "infeasible", "blockers": [
            "The families don't fit at these tables without splitting one. Add a table or some seats."]}
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": "timeout", "blockers": ["No plan found in time. Please try again."]}

    optimal = status == cp_model.OPTIMAL
    assignments = {g: t for g in groups for t in tables if solver.boolean_value(x[g, t])}
    return {
        "status": "ok",
        "mode": mode,
        "optimal": optimal,
        "assignments": assignments,
        "guestIds": [p["guestId"] for g in groups.values() for p in g["guests"]],
        "ruleReport": build_report(rules, assignments, groups, size, tables, locks, optimal),
        "diff": build_diff(groups, assignments, anchor) if anchor else None,
        "solveMs": round((time.monotonic() - started) * 1000),
    }
