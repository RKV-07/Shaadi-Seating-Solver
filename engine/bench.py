"""Timing for the video. Run: uv run --no-project --python 3.12 --with-requirements requirements-dev.txt python -m engine.bench"""
import sys

sys.path.insert(0, "tests")
from wedding import big_wedding, family  # noqa: E402

from engine import solve  # noqa: E402

for seed in (1, 2, 3):
    ev = big_wedding(400, seed)
    first = solve(ev)
    ev["groups"].append(family("Late", 6))
    again = solve(ev, "replan", first)
    print(f"400 guests, {len(ev['groups'])} families, {len(ev['tables'])} tables | "
          f"first plan {first['solveMs']} ms (optimal={first['optimal']}) | "
          f"re-plan {again['solveMs']} ms (optimal={again['optimal']}): {again['diff']['headline']}")
