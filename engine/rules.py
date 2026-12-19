"""What each rule means, checked on a finished plan.

This file never touches the solver. The tests use it as an independent judge:
if the solver's model has a bug, these checks catch it.
"""


def can_use(rule_type, tag, table):
    """May a group with this rule sit at this table?"""
    if rule_type == "NEAR":
        return tag in table["tags"]
    if rule_type == "AWAY":
        return tag not in table["tags"]
    if rule_type == "ACCESSIBLE":
        return "accessible" in table["tags"]
    return True


def is_kept(rule, assignments, tables):
    """assignments is {groupId: tableId}; tables is {tableId: table}."""
    seats = [assignments[g] for g in rule["groupIds"] if g in assignments]
    if rule["type"] == "APART":
        return len(set(seats)) == len(seats)
    if rule["type"] == "TOGETHER":
        return len(set(seats)) <= 1
    return all(can_use(rule["type"], rule.get("tag"), tables[t]) for t in seats)


def active_rules(event):
    """Confirmed rules, plus one automatic rule per group that needs access."""
    group_ids = {g["groupId"] for g in event["groups"]}
    rules = []
    for rule in event["rules"]:
        if rule.get("confirmed"):
            # Skip families that have since left the guest list.
            rules.append({**rule, "groupIds": [g for g in rule["groupIds"] if g in group_ids]})
    for group in event["groups"]:
        if group.get("needsAccessible") or any(p.get("needsAccessible") for p in group["guests"]):
            rules.append({
                "ruleId": f"access_{group['groupId']}", "type": "ACCESSIBLE",
                "groupIds": [group["groupId"]], "tag": None, "hard": True,
                "sourceText": f"{group['label']} needs an accessible table",
            })
    return rules
