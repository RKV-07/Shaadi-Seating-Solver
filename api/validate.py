"""Checks and tidies everything that comes from the browser, before it is saved."""
import csv
import hashlib
import io
import re

RULE_TYPES = {"APART", "TOGETHER", "NEAR", "AWAY", "ACCESSIBLE"}
MAX_GUESTS = 1000
MAX_TABLES = 200
MAX_RULES = 200


class ApiError(Exception):
    def __init__(self, status, message, **extra):
        super().__init__(message)
        self.status = status
        self.body = {"error": message, **extra}


def need(condition, message):
    if not condition:
        raise ApiError(400, message)


def is_whole(value, low, high):
    # bool counts as an int in Python, so rule it out
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def text(value, what, limit=200):
    need(isinstance(value, str) and value.strip(), f"{what} is missing")
    need(len(value) <= limit, f"{what} is too long")
    return " ".join(value.split())


def tag_name(value):
    """'Near Gate' and 'near_gate' are the same tag."""
    return re.sub(r"[\s-]+", "_", text(value, "Tag", 40).lower())


def make_id(prefix, label):
    """The same name always gives the same id, so locks and rules survive a re-import."""
    key = label.casefold()
    if re.fullmatch(r"[a-z0-9 ]+", key):
        return prefix + key.replace(" ", "_")
    return prefix + hashlib.sha256(key.encode()).hexdigest()[:12]  # Hindi names, punctuation


def parse_guests(raw):
    """CSV with a header row: name, family, side, accessible. Only name is required."""
    need(isinstance(raw, str) and raw.strip(), "Paste the guest list as CSV")
    raw = raw.strip().lstrip("\ufeff")
    # Cells copied from a spreadsheet are separated by tabs, not commas.
    delimiter = "\t" if "\t" in raw.splitlines()[0] else ","
    rows = [[c.strip() for c in row] for row in csv.reader(io.StringIO(raw), delimiter=delimiter)]
    header = [h.lower() for h in rows[0]]
    need("name" in header, "The first row must be a header with a 'name' column")

    groups, singles = {}, {}
    for number, cells in enumerate(rows[1:], start=2):
        if not any(cells):
            continue
        row = dict(zip(header, cells))
        name = text(row.get("name"), f"Row {number}: name")
        if row.get("family"):
            label = text(row["family"], f"Row {number}: family")
            gid = make_id("g_", label)
        else:  # no family given: this guest is a group of one
            label, gid = name, make_id("solo_", name)
            singles[gid] = singles.get(gid, 0) + 1
            if singles[gid] > 1:
                gid += f"_n{singles[gid]}"
        group = groups.setdefault(gid, {"groupId": gid, "label": label, "guests": [],
                                        "locked": False, "needsAccessible": False})
        guest_id = make_id(f"{gid}__", name)
        same = sum(1 for p in group["guests"] if p["name"].casefold() == name.casefold())
        group["guests"].append({
            "guestId": f"{guest_id}_n{same + 1}" if same else guest_id,
            "name": name,
            "side": row.get("side", "").lower(),
            "needsAccessible": row.get("accessible", "").lower() in ("yes", "y", "true", "1"),
        })
    need(groups, "The guest list is empty")
    need(sum(len(g["guests"]) for g in groups.values()) <= MAX_GUESTS,
         f"At most {MAX_GUESTS} guests")
    return list(groups.values())


def parse_tables(raw):
    need(isinstance(raw, list) and 0 < len(raw) <= MAX_TABLES, f"Send 1 to {MAX_TABLES} tables")
    tables = {}
    for t in raw:
        need(isinstance(t, dict), "Each table must be an object")
        tid = text(t.get("tableId"), "tableId", 40)
        need(tid not in tables, f"Table {tid} is listed twice")
        need(is_whole(t.get("capacity"), 1, 100), f"{tid}: capacity must be 1 to 100")
        need(isinstance(t.get("tags", []), list), f"{tid}: tags must be a list")
        tables[tid] = {"tableId": tid, "capacity": t["capacity"],
                       "tags": sorted({tag_name(tag) for tag in t.get("tags", [])})}
        for axis in ("x", "y"):
            if axis in t:
                need(is_whole(t[axis], -100000, 100000), f"{tid}: {axis} must be a whole number")
                tables[tid][axis] = t[axis]
    return list(tables.values())


def parse_rules(raw, group_ids):
    need(isinstance(raw, list) and len(raw) <= MAX_RULES, f"Send a list of at most {MAX_RULES} rules")
    rules = {}
    for number, r in enumerate(raw, start=1):
        need(isinstance(r, dict) and isinstance(r.get("type"), str) and r["type"] in RULE_TYPES,
             f"Rule {number}: type must be one of {', '.join(sorted(RULE_TYPES))}")
        members = r.get("groupIds")
        need(isinstance(members, list) and all(isinstance(g, str) for g in members),
             f"Rule {number}: groupIds must be a list")
        members = list(dict.fromkeys(members))
        unknown = [g for g in members if g not in group_ids]
        need(not unknown, f"Rule {number}: unknown family {', '.join(unknown)}")
        fewest = 2 if r["type"] in ("APART", "TOGETHER") else 1
        need(len(members) >= fewest, f"Rule {number}: {r['type']} needs at least {fewest} families")
        need(isinstance(r.get("hard", True), bool), f"Rule {number}: hard must be true or false")
        rule_id = text(r.get("ruleId") or f"r_{number}", "ruleId", 40)
        need(rule_id not in rules, f"Rule id {rule_id} is used twice")
        rules[rule_id] = {
            "ruleId": rule_id, "type": r["type"], "groupIds": members,
            "tag": tag_name(r.get("tag")) if r["type"] in ("NEAR", "AWAY") else None,
            "hard": r.get("hard", True),
            "sourceText": text(r.get("sourceText") or r["type"].title(), "sourceText", 500),
            "confirmed": True,  # only confirmed rules are ever sent here
        }
    return list(rules.values())
