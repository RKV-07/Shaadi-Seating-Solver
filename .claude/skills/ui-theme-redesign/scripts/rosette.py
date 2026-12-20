"""Print a symmetric ornament (mandala, rosette, snowflake-like star) as one inline SVG <symbol>.

Paste the output once, right after <body>, then reuse it anywhere:
    <svg class="ornament" aria-hidden="true"><use href="#rosette"/></svg>
It draws with currentColor, so CSS `color` sets its colour.

    python rosette.py                          # default 3-ring mandala, id "rosette"
    python rosette.py --id mandala --rings 16,12,8 --dots 16
    python rosette.py --id flake --style spoke --rings 6 --dots 0   # a snowflake
"""
import argparse
import math

# Each ring is a petal (or spoke) shape drawn pointing up, then rotated around the centre.
# Radii shrink from the outside in, in a viewBox of -50..50.
BANDS = [(48, 25), (33, 17), (16, 6), (5, 2)]


def petal(outer, inner):
    w = (outer - inner) * 0.3
    mid1, mid2 = outer - (outer - inner) * 0.35, inner + (outer - inner) * 0.25
    return f"M0,-{outer} C{w:.1f},-{mid1:.1f} {w:.1f},-{mid2:.1f} 0,-{inner} C-{w:.1f},-{mid2:.1f} -{w:.1f},-{mid1:.1f} 0,-{outer}Z"


def spoke(outer, inner):
    """A snowflake arm: a spine from the centre with two pairs of branches angled toward the tip."""
    path = f"M0,0 L0,-{outer}"
    for at, size in ((0.5, 0.2), (0.76, 0.13)):
        y, d = outer * at, outer * size
        path += f" M0,-{y:.1f} L{d:.1f},-{y + d:.1f} M0,-{y:.1f} L-{d:.1f},-{y + d:.1f}"
    return path


def ring(count, path):
    return "".join(f'<path d="{path}" transform="rotate({i * 360 / count:.2f})"/>' for i in range(count))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", default="rosette")
    ap.add_argument("--rings", default="16,12,8", help="petals per ring, outside in (up to 4 rings)")
    ap.add_argument("--dots", type=int, default=16, help="dots between the outer petals (0 for none)")
    ap.add_argument("--style", choices=["petal", "spoke"], default="petal")
    ap.add_argument("--stroke", type=float, default=0.7)
    args = ap.parse_args()

    counts = [int(n) for n in args.rings.split(",") if n.strip()][:4]
    shape = petal if args.style == "petal" else spoke
    rings = "".join(ring(n, shape(*BANDS[i])) for i, n in enumerate(counts))
    circles = '<circle r="49"/><circle r="46.5" stroke-dasharray="1 2.2"/>' if args.style == "petal" else ""
    circles += "".join(f'<circle r="{BANDS[i][1] - 1}"/>' for i in range(len(counts) - 1)) if args.style == "petal" else ""
    step = 360 / args.dots if args.dots else 0
    dots = "".join(
        f'<circle cx="{40 * math.sin(math.radians(i * step + step / 2)):.2f}" '
        f'cy="{-40 * math.cos(math.radians(i * step + step / 2)):.2f}" r="1.3" fill="currentColor"/>'
        for i in range(args.dots))
    print('<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'
          f'<symbol id="{args.id}" viewBox="-50 -50 100 100">'
          f'<g fill="none" stroke="currentColor" stroke-width="{args.stroke}" stroke-linecap="round">{circles}{rings}</g>'
          f'{dots}</symbol></svg>')


if __name__ == "__main__":
    main()
