"""Turns solver output into words: what blocks a plan, which rules broke, who moved."""
from engine.rules import can_use, is_kept


def plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def find_blockers(groups, size, tables, locks):
    """Problems no seating plan can fix, in words Priya can act on."""
    blockers = []
    seats = sum(t["capacity"] for t in tables.values())
    guests = sum(size.values())
    if guests > seats:
        blockers.append(f"{plural(guests, 'guest')} but only {plural(seats, 'seat')}.")
    biggest = max((t["capacity"] for t in tables.values()), default=0)
    for g, group in groups.items():
        if size[g] > biggest:
            blockers.append(f"{group['label']} has {plural(size[g], 'guest')}, but the biggest "
                            f"table seats {biggest}. Split the family into two.")
    for t, table in tables.items():
        locked = sum(size[g] for g, at in locks.items() if at == t)
        if locked > table["capacity"]:
            blockers.append(f"{plural(locked, 'guest')} are locked at {t}, "
                            f"which seats {table['capacity']}. Unlock a family.")
    return blockers


def explain(rule, groups, size, tables, locks, optimal):
    """Why a rule was broken. Says only what we can be sure of."""
    if rule["type"] in ("NEAR", "AWAY", "ACCESSIBLE"):
        usable = [t for t in tables.values() if can_use(rule["type"], rule.get("tag"), t)]
        tag = "accessible" if rule["type"] == "ACCESSIBLE" else rule["tag"]
        if not usable:
            return (f"Every table is tagged {tag}." if rule["type"] == "AWAY"
                    else f"No table is tagged {tag}.")
        for g in rule["groupIds"]:
            if size[g] > max(t["capacity"] for t in usable):
                return f"{groups[g]['label']} is too big for any suitable table."
            if g in locks and tables[locks[g]] not in usable:
                return f"{groups[g]['label']} is locked at {locks[g]}."
    if rule["type"] == "TOGETHER":
        total = sum(size[g] for g in rule["groupIds"])
        if total > max(t["capacity"] for t in tables.values()):
            return f"Together they are {plural(total, 'guest')}, too many for any one table."
    if not optimal:
        return "No plan that keeps this was found in the time limit."
    return "Keeping it would break other rules or move more guests."


def build_report(rules, assignments, groups, size, tables, locks, optimal):
    report = []
    for rule in rules:
        line = {"ruleId": rule["ruleId"], "text": rule.get("sourceText", ""), "hard": rule["hard"],
                "status": "kept" if is_kept(rule, assignments, tables) else "broken"}
        if line["status"] == "broken":
            line["reason"] = explain(rule, groups, size, tables, locks, optimal)
        report.append(line)
    return report


def build_diff(groups, assignments, anchor):
    """Who changed table since the anchor plan. Newly added guests don't count as moved."""
    seated_before = set(anchor["guestIds"])
    moved, reprint = [], set()
    for g, group in groups.items():
        old, new = anchor["assignments"].get(g), assignments[g]
        for guest in group["guests"]:
            if guest["guestId"] not in seated_before:
                reprint.add(new)
            elif old != new:
                moved.append(guest["name"])
                reprint.update({old, new})
    return {
        "movedGuests": moved,
        "reprintTables": sorted(reprint),
        "headline": f"{plural(len(moved), 'guest')} moved, "
                    f"{plural(len(reprint), 'place card')} to reprint",
    }
