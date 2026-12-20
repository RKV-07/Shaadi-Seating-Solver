---
name: royal-shaadi-ui
description: Restyle or build a web page in the Shaadi Seating royal Indian wedding style (sindoor crimson, antique gold foil, ivory cards, mandala and arch ornaments, Cormorant Garamond and Cinzel, shimmer and reveal animations), matching shaadi-seating-overview.pdf. Use for any new page, screen or component of this project, or when a page looks plain or stale, and when asked to make the frontend "royal", "shaadi", "wedding invite" or "like the proposal PDF".
---

# Royal shaadi UI

How the planner (`web/index.html`) and seat finder (`finder/index.html`) were redesigned. Follow the
same steps, in order, for any page in this project.

## 1. Study the reference before writing CSS

Read `shaadi-seating-overview.pdf` (pages 1 to 3) and write down its visual language:

- a crimson cover with a **double gold frame** (one solid line, one thinner line inset);
- a heavy serif display title, a **line, diamond, line** divider, an italic motto;
- ivory pages, small **gold caps eyebrows** above headings, headings in crimson serif;
- a **gold underline ending in a dot** under section titles;
- **gold numbered steps** (01, 02, ...), a dotted gold rule near the footer.

Every ornament on the page should trace back to something on that list.

## 2. Inventory what the script depends on, and keep it

These pages build their DOM in JavaScript. Before touching markup, list every id and class the script
uses and keep all of them:

```bash
sed -n '/<script>/,$p' web/index.html | grep -oE 'class: "[^"]+"|className = "[^"]+"|\$\("[a-z-]+"\)' | sort | uniq -c
```

Also look for classes built from strings (`"guest" + (moved ? " moved" : "")`, `reprint-me`, `full`,
`soft`, `info`). Restyle those classes; **do not edit the JavaScript**. Markup changes are limited to
wrappers, ornaments and headings. Additions are allowed only when separate, such as the small
`MutationObserver` that replays the headline shimmer.

## 3. Design tokens

Copy these exactly. `--gold-ink` exists because bright gold on ivory fails contrast; use it for any
gold *text* on a light background, and keep `--gold` for lines, dots and text on crimson.

```css
--sindoor: #6f1029; --sindoor-deep: #4a0a1c; --sindoor-bright: #9a1638;
--gold: #c9a14a; --gold-light: #f3d98f; --gold-ink: #7d5a12;
--ivory: #fbf6ec; --cream: #f5ead3; --card: #fffdf8; --ink: #2b1518; --muted: #6d5850; --line: #e3cfa6;
--foil: linear-gradient(115deg, #8a6414 0%, #e8c46f 22%, #b8892c 38%, #fbe7a6 52%, #a97c22 68%, #e9c877 84%, #8a6414 100%);
--display: "Cormorant Garamond", "Cormorant", Garamond, Georgia, serif;   /* headings, names, numbers */
--caps: "Cinzel", "Cormorant Garamond", Georgia, serif;                   /* eyebrows, buttons, labels */
--sans: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif;  /* body text */
```

Fonts: `https://fonts.googleapis.com/css2?family=Cinzel:wght@500;600&family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&display=swap`

## 4. The building blocks

| Block | Recipe |
|-------|--------|
| Page background | `--ivory` plus a faint dot lattice: `radial-gradient(rgba(201,161,74,.16) 1px, transparent 1.2px)` at `22px 22px` |
| Crimson card (hero, headline) | radial gradient bright to deep crimson, `border: 1.5px solid var(--gold)` plus `outline: 1px solid rgba(201,161,74,.55); outline-offset: -7px` for the double frame |
| Ivory panel | `--card`, `1px solid var(--line)`, `outline … offset -6px` at low alpha, soft crimson-tinted shadow |
| Gold foil text | `background: var(--foil); background-size: 250% 100%; background-clip: text; color: transparent`, slowly animating `background-position` |
| Divider | flex row: gradient hairline, rotated 11px gold square, mirrored hairline |
| Section title | `::after` 120px gold bar plus `::before` 6px gold dot at its end |
| Arch (mehrab) | elliptical top radius, for example `border-radius: 140px 140px 6px 6px / 46px 46px 6px 6px` on a card, or `50% 50% 0 0 / 120px 120px 0 0` on a hero frame, with an inset `::before` for the second line |
| Mandala | one SVG `<symbol id="mandala">` per page from `scripts/mandala.py`, reused with `<svg class="mandala"><use href="#mandala"/></svg>`; `color: var(--gold)`, opacity .2 to .35, rotating over 120 s, half off-canvas |
| Medallion (key number) | 78px circle filled with `--foil`, two inset rings via `box-shadow`, crimson serif number |
| Buttons | Cinzel uppercase, letter-spacing .12em; primary is a crimson gradient with gold border and gold text, plus a gold glint `::after` that sweeps on hover |

## 5. Motion: subtle, purposeful, optional

- `.reveal` elements rise 12px and fade in, staggered with `style="--d:N"` (`calc(var(--d) * 90ms)`).
- Cards and list items created by the script get `animation: rise` so each re-render arrives gently.
- The one big moment (a new plan's headline, a found seat) gets a **gold shimmer** or **shine**.
- Always end with `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }`
  and make sure every element is fully visible with animations off.

## 6. Verify in a real browser, never by reading CSS

Run `python api/local.py` (it serves both pages and the API on http://127.0.0.1:8080), then
`scripts/screenshot.py`, which drives the full flow (guests, tables, plan, lock, late family, re-plan,
seat search) at desktop and phone widths and reports page errors. Look at every screenshot, crop the
details, fix, and repeat. That loop caught all three bugs below.

## Gotchas found the hard way

- **Old-style numbers.** Cormorant draws `0` like `o` and `1` like a small capital `I`, so "1 place card"
  and "T1" misread. Fix with `font-variant-numeric: lining-nums`, and put it on `html body`: the
  `font:` shorthand on `body` **resets** it, so a rule on `html` alone does nothing.
- **Browser widgets ignore the theme.** The search field's clear button is blue by default; redraw it
  with `::-webkit-search-cancel-button` and an inline crimson SVG.
- **Ornaments collide with text.** A mandala behind a small heading hurts legibility; move it until it
  only frames the text.

## Done when

- No page errors in the screenshot run, at 1366px and 390px wide.
- Every number reads correctly, and gold text on ivory uses `--gold-ink`.
- The page works with JavaScript features unchanged and with reduced motion on.
