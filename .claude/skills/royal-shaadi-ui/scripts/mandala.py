"""Print the mandala <symbol> used by the royal shaadi pages. Paste its output right after <body>.

    python .claude/skills/royal-shaadi-ui/scripts/mandala.py
"""
import math


def ring(count, path):
    return "".join(f'<path d="{path}" transform="rotate({i * 360 / count:.2f})"/>' for i in range(count))


outer = ring(16, "M0,-48 C7,-40 7,-31 0,-25 C-7,-31 -7,-40 0,-48Z")
middle = ring(12, "M0,-33 C5,-28 5,-21 0,-17 C-5,-21 -5,-28 0,-33Z")
inner = ring(8, "M0,-16 C3,-13 3,-9 0,-6 C-3,-9 -3,-13 0,-16Z")
dots = "".join(
    f'<circle cx="{40 * math.sin(math.radians(a)):.2f}" cy="{-40 * math.cos(math.radians(a)):.2f}" r="1.3" fill="currentColor"/>'
    for a in (i * 22.5 + 11.25 for i in range(16)))

print('<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false">'
      '<symbol id="mandala" viewBox="-50 -50 100 100"><g fill="none" stroke="currentColor" stroke-width=".7">'
      '<circle r="49"/><circle r="46.5" stroke-dasharray="1 2.2"/><circle r="24"/><circle r="17.5"/><circle r="4"/>'
      f'{outer}{middle}{inner}</g>{dots}</symbol></svg>')
