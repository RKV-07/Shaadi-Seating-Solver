"""Small builders, so each test reads like a story."""
import random


def family(name, n=2, **extra):
    gid = f"g_{name.lower()}"
    guests = [{"guestId": f"{gid}_{i}", "name": f"{name} {i}"} for i in range(n)]
    return {"groupId": gid, "label": name, "guests": guests, **extra}


def table(tid, capacity=4, *tags):
    return {"tableId": tid, "capacity": capacity, "tags": list(tags)}


def rule(kind, *names, tag=None, hard=True):
    return {"ruleId": f"r_{kind}_{'_'.join(names)}", "type": kind, "tag": tag, "hard": hard,
            "groupIds": [f"g_{n.lower()}" for n in names], "sourceText": kind, "confirmed": True}


def event(groups, tables, rules=()):
    return {"groups": list(groups), "tables": list(tables), "rules": list(rules)}


def big_wedding(guests=400, seed=7):
    """About 120 families, 50 tables of 9 and 30 rules."""
    rng = random.Random(seed)
    groups, left = [], guests
    while left:
        n = min(left, rng.choice([1, 2, 3, 3, 4, 4, 5, 6]))
        groups.append(family(f"F{len(groups)}", n))
        left -= n
    tables = [table(f"T{i}", 9, *(["heater"] if i % 5 == 0 else []),
                    *(["near_gate"] if i % 7 == 0 else []),
                    *(["accessible"] if i % 6 == 0 else [])) for i in range(guests // 8)]
    names = [g["label"] for g in groups]
    rules = [rule("APART", *rng.sample(names, 2)) for _ in range(12)]
    rules += [rule("NEAR", rng.choice(names), tag="heater", hard=False) for _ in range(8)]
    rules += [rule("AWAY", rng.choice(names), tag="near_gate", hard=False) for _ in range(5)]
    rules += [rule("TOGETHER", *rng.sample(names, 2), hard=False) for _ in range(5)]
    for i, r in enumerate(rules):
        r["ruleId"] = f"r_{i}"
    return event(groups, tables, rules)
