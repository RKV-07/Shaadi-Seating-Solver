import pytest
from wedding import big_wedding, event, family, rule, table

from engine import solve
from engine.rules import active_rules, is_kept


def check(ev, plan):
    """Judge a plan without trusting the solver."""
    assert plan["status"] == "ok"
    seats, tables = plan["assignments"], {t["tableId"]: t for t in ev["tables"]}
    assert set(seats) == {g["groupId"] for g in ev["groups"]}
    for tid, t in tables.items():
        assert sum(len(g["guests"]) for g in ev["groups"] if seats[g["groupId"]] == tid) <= t["capacity"]
    status = {r["ruleId"]: r["status"] for r in plan["ruleReport"]}
    for r in active_rules(ev):
        assert (status[r["ruleId"]] == "kept") == is_kept(r, seats, tables)
    return status


def test_apart_and_together():
    ev = event([family("Mamaji"), family("Chachaji"), family("Nani")], [table("T1"), table("T2")],
               [rule("APART", "Mamaji", "Chachaji"), rule("TOGETHER", "Nani", "Mamaji")])
    plan = solve(ev)
    assert set(check(ev, plan).values()) == {"kept"}
    assert plan["assignments"]["g_nani"] == plan["assignments"]["g_mamaji"]


def test_tags():
    ev = event([family("Nani"), family("Dadaji", needsAccessible=True), family("Bua")],
               [table("T1", 2, "near_gate"), table("T2", 2, "heater"), table("T3", 2, "accessible")],
               [rule("NEAR", "Nani", tag="heater"), rule("AWAY", "Dadaji", tag="near_gate")])
    plan = solve(ev)
    check(ev, plan)
    assert plan["assignments"] == {"g_nani": "T2", "g_dadaji": "T3", "g_bua": "T1"}


def test_hard_rule_beats_soft_rule():
    ev = event([family("A"), family("B")], [table("T1", 2, "heater"), table("T2", 2)],
               [rule("NEAR", "A", tag="heater", hard=False), rule("NEAR", "B", tag="heater")])
    status = check(ev, solve(ev))
    assert status == {"r_NEAR_A": "broken", "r_NEAR_B": "kept"}


def test_impossible_rule_still_gives_a_plan_with_a_reason():
    ev = event([family("Nani")], [table("T1")], [rule("NEAR", "Nani", tag="heater")])
    plan = solve(ev)
    check(ev, plan)
    assert plan["ruleReport"][0]["reason"] == "No table is tagged heater."


def test_unconfirmed_rule_is_ignored():
    r = {**rule("NEAR", "Nani", tag="heater"), "confirmed": False}
    assert solve(event([family("Nani")], [table("T1")], [r]))["ruleReport"] == []


@pytest.mark.parametrize("groups, tables, words", [
    ([family("A", 3), family("B", 3)], [table("T1")], "6 guests but only 4 seats"),
    ([family("A", 5)], [table("T1"), table("T2")], "Split the family"),
    ([family("A", 3), family("B", 3), family("C", 2)], [table("T1"), table("T2")], "without splitting"),
])
def test_blockers(groups, tables, words):
    plan = solve(event(groups, tables))
    assert plan["status"] == "infeasible" and words in plan["blockers"][0]


def test_replan_with_no_change_moves_nobody():
    ev = big_wedding(80)
    first = solve(ev)
    again = solve(ev, "replan", first)
    assert again["assignments"] == first["assignments"]
    assert again["diff"]["headline"] == "0 guests moved, 0 place cards to reprint"


def test_late_family_moves_the_smallest_family_that_frees_a_table():
    ev = event([family("A", 3), family("B", 1), family("C", 2)], [table("T1"), table("T2")])
    anchor = {"assignments": {"g_a": "T1", "g_b": "T2", "g_c": "T2"},
              "guestIds": [p["guestId"] for g in ev["groups"] for p in g["guests"]]}
    ev["groups"].append(family("Late", 2))
    plan = solve(ev, "replan", anchor)
    check(ev, plan)
    assert plan["diff"] == {"movedGuests": ["B 0"], "reprintTables": ["T1", "T2"],
                            "headline": "1 guest moved, 2 place cards to reprint"}


def test_locked_family_stays_even_if_moving_it_is_cheaper():
    ev = event([family("A", 2, locked=True), family("B", 3)],
               [table("T1", 4, "heater"), table("T2", 4)], [rule("NEAR", "A", tag="heater")])
    anchor = {"assignments": {"g_a": "T2", "g_b": "T1"}, "guestIds": []}
    plan = solve(ev, "replan", anchor)
    check(ev, plan)
    assert plan["assignments"]["g_a"] == "T2"
    assert plan["ruleReport"][0]["reason"] == "A is locked at T2."


def test_move_weight_trades_moves_for_a_better_plan():
    ev = event([family("Nani", 1)], [table("T1"), table("T2", 4, "heater")],
               [rule("NEAR", "Nani", tag="heater", hard=False)])
    anchor = {"assignments": {"g_nani": "T1"}, "guestIds": ["g_nani_0"]}
    assert solve(ev, "replan", anchor)["assignments"]["g_nani"] == "T1"
    assert solve(ev, "replan", anchor, move_weight=1)["assignments"]["g_nani"] == "T2"


@pytest.mark.parametrize("seed", range(5))
def test_random_weddings_follow_the_rules(seed):
    ev = big_wedding(100, seed)
    check(ev, solve(ev))


def test_same_wedding_gives_the_same_plan():
    ev = big_wedding(200)
    assert solve(ev)["assignments"] == solve(ev)["assignments"]
