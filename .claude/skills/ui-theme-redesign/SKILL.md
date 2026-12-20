---
name: ui-theme-redesign
description: Research-led method for redesigning or theming any web page or frontend so it matches a reference (a PDF, deck, screenshot, brand guide, or a style described in words) without breaking its behaviour. Covers how to study the reference, inventory what the code depends on, build design tokens and ornaments with plain CSS and inline SVG, add purposeful motion, and verify with real browser screenshots. Use when asked to restyle, redesign, re-theme, modernise or "make it look good / less stale", or to match a look.
---

# UI theme redesign

A method, not a theme. It turns "make this look like X" into a page that matches the reference,
keeps every feature working, and is proven in a real browser before anyone commits it.

Work in this order. Each step feeds the next, and skipping one is how redesigns break things.

---

## 1. Research the reference before touching code

**Goal: a written list of the reference's visual language, so every design choice has a source.**

1. **Open the actual reference.** Read the PDF pages, the screenshots or the brand guide yourself. Don't
   style from the adjectives in the request alone. If there is no reference, treat the user's words
   (colours, fonts, mood) as the spec and name the real-world source they evoke, such as an invitation
   card, a newspaper or a terminal.
2. **Extract, don't admire.** Write down concrete, reusable features:

   | Look for | Example notes |
   |----------|---------------|
   | Colour roles | "dark field colour, one accent metal, light paper" (later the tokens) |
   | Type roles | "heavy serif display, italic for quotes, small spaced caps for labels, sans body" |
   | Framing | "double rule frame, inner line inset about 8px" |
   | Dividers and markers | "line, diamond, line", "underline that ends in a dot", "dotted rule" |
   | Structure | "numbered steps 01–06", "callout box with thick left border" |
   | Motifs | "snowflakes", "mandala", "arches", "grid paper" |
   | Density and rhythm | generous margins, centred cover, left-aligned body |

3. **Map every ornament you plan to a line in that list.** If an idea has no source in the reference,
   leave it out. This keeps the result cohesive and not a pile of effects.
4. **Pick one hero moment per page.** That's the single thing the user cares about most (a result, a
   headline, a found item). It gets the richest treatment; everything else stays quiet.

## 2. Inventory what the code depends on

**Goal: change how it looks without changing what it does.**

- List every id and class the scripts read or create, including ones built from strings:

  ```bash
  sed -n '/<script>/,$p' page.html \
    | grep -oE 'class(Name)?[:=] ?"[^"]+"|classList\.(add|toggle|remove)\("[^"]+"|getElementById\("[^"]+"\)|\$\("[^"]+"\)' \
    | sort | uniq -c | sort -rn
  ```

  Then search by eye for concatenated names such as `"item" + (on ? " active" : "")`.
  In frameworks (React, Vue), list the component props and `className`s instead.
- **Keep all of them.** Restyle those hooks. Change markup only to add wrappers, ornaments and headings.
- **Don't edit behaviour.** If the design needs a hook into behaviour (say, replay an animation when
  text changes), add it as a separate, removable snippet that only observes. A `MutationObserver`
  works for this.
- **Back up the files** (to a scratch folder) before the first edit, so a before-and-after comparison
  is always possible.
- Note **who owns each file**. If it's a teammate's, tell the user so they can warn the teammate.

## 3. Design tokens first

Put every decision in CSS custom properties at the top. Nothing below them uses a raw colour or font.

```css
:root {
  /* colour roles, not colour names in the markup */
  --field: …; --field-deep: …; --field-bright: …;   /* dark surfaces */
  --accent: …; --accent-light: …; --accent-ink: …;  /* accent for lines, on dark, as text on light */
  --paper: …; --card: …; --ink: …; --muted: …; --line: …;
  --ok: …; --bad: …;
  /* type roles */
  --display: "Display Face", fallback-serif, serif;
  --caps:    "Label Face", …;
  --sans:    system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif;
}
```

Key rules:

- **Give the accent three strengths.** A bright accent works for lines and on dark backgrounds, but
  usually fails contrast as text on a light one. Add a darker `--accent-ink` for that case. Check text
  contrast reaches 4.5:1 (3:1 for large display text).
- **Use at most three type roles.** Display for headings, names and big numbers; caps for eyebrows,
  labels and buttons; sans for body text. Keep body text in a highly legible face.
- **Choose fonts by role and check the glyphs you need.** Before committing to a display face, render
  the real strings, digits included, in two or three candidates on a scratch page and look at them
  (see gotchas).
- **Load web fonts with `display=swap` and a sensible fallback stack.** Tell the user that visitors'
  browsers will contact the font host.

## 4. Toolbox: plain CSS and inline SVG, no UI library

There's no framework or component library to install, so the page stays a single file that works
anywhere (local server, S3, opened from disk). Use these techniques.

| Need | Technique |
|------|-----------|
| Double frame | `border` for the outer line plus `outline` with a negative `outline-offset` for the inner one |
| Metallic or foil text | `background: linear-gradient(…several stops…); background-clip: text; color: transparent`, with a wide `background-size` and a slow `background-position` animation |
| Shimmer sweep | text gradient `base 0 42%, highlight 50%, base 58% 100%` at `background-size: 260%`; animate the position once, from 100% to 0% |
| Glint on hover | `::after` with a diagonal translucent gradient, moved from -120% to 120% with `translateX` |
| Divider ornament | flex row: hairline gradient, rotated small square (a diamond) or icon, mirrored hairline |
| Underline with marker | `::after` bar plus `::before` dot positioned at its end |
| Textured paper | a faint repeating `radial-gradient` dot lattice; keep opacity around .15 |
| Arches and shaped tops | elliptical `border-radius` such as `140px 140px 6px 6px / 46px 46px 6px 6px` |
| Medallion or badge | circle filled with the foil gradient, rings made with stacked inset `box-shadow`s |
| Complex motifs (mandala, rosette, snowflake, crest) | generate one SVG `<symbol>` with a script (`scripts/rosette.py`), inline it once, and reuse it with `<svg><use href="#id"/></svg>`. Colour it with `currentColor`, set opacity to about .2–.35, and let it run partly off-canvas so it frames the content without covering it |
| Numbered steps | big display-face numerals in the accent colour beside each section heading |
| Browser widgets (search clear, select arrows, scrollbars) | restyle with vendor pseudo-elements (for example `::-webkit-search-cancel-button` with an inline SVG data URI), or they clash |

Generate repetitive geometry with code (rotations in a loop), never by hand: it stays symmetric and
can be tweaked in one place.

## 5. Motion: subtle, purposeful, optional

- **Entrance:** a `.reveal` class with rise-and-fade (`translateY(12px)` to none), staggered by a
  custom property: `animation-delay: calc(var(--d, 0) * 90ms)` and `style="--d:3"` in markup.
- **Re-renders:** give script-created items a short `rise` animation, so new data arrives gently.
- **Hero moment:** the only place for a bigger effect (shimmer, shine, scale pop), and it plays once.
  Replay it on new data with an observer that removes the class, forces a reflow
  (`void el.offsetWidth`) and adds the class back.
- **Ambient:** at most a very slow rotation or foil drift (60 s or more), at low opacity.
- **Always** add:
  `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }`
  Use `animation-fill-mode: both` only for entrances, so content is fully visible when animations
  are off.

## 6. Verify in a real browser, every time

Reading CSS doesn't count as verification. In the redesign this skill comes from, three bugs were
invisible in the code and obvious in screenshots.

1. **Serve the page the way users get it** (local server, real API or sample data).
2. **Drive the real flow** with Playwright: fill the inputs, click the buttons, reach the hero
   moment. For static pages, `scripts/shoot.py` takes URLs and viewport sizes. For flows, write a
   short script in the same style that performs the steps. Collect `pageerror` and console errors,
   which should be none.
3. **Shoot at least two widths**, desktop (1366) and phone (390, `device_scale_factor=2`). Also take a
   frame *during* the hero animation and one after it.
4. **Look at every image, then crop and zoom** into dense areas (numbers, badges, small caps) with
   Pillow. Misread digits and clipped corners only show up close.
5. **Fix, re-shoot, and compare** until clean.

Setup, once per machine (ask the user first: it downloads about 130 MB into `~/.cache/ms-playwright`):

```bash
uv run --no-project --python 3.12 --with playwright playwright install chromium
```

## 7. Hand-off

- **Show it running locally before committing.** Give clickable URLs and a short click-path that
  reaches every new effect, and mention hard refresh (Ctrl+Shift+R).
- Summarise what changed by area (header, panels, results, small fixes), name any files owned by
  others, mention the external font request, and list the screenshots by full path.
- Commit only after the user has seen it and agrees.

---

## Key notes (learned the hard way)

- **Old-style figures.** Many elegant serifs (Cormorant, some Garamonds) draw `0` like `o` and `1`
  like a small capital `I`. Any number that matters (counts, table numbers, prices) misreads. Use
  `font-variant-numeric: lining-nums`, or pick another face.
- **Shorthand resets.** `font: 16px/1.5 …` on `body` resets `font-variant-*` (and the other font
  sub-properties). A rule on `html` alone is wiped out; put it on `html body`, or after the shorthand.
- **Test the actual glyphs.** A comparison page of real strings in each candidate font settles
  font questions in a minute.
- **Bright accent on light paper fails contrast.** That's what `--accent-ink` is for.
- **Ornaments behind text hurt legibility.** Move or fade them until they frame and never sit under
  small type.
- **Browser defaults ignore your theme.** Blue clear buttons, default focus rings, grey disabled
  states: theme them all, including `:focus-visible` in the accent.
- **Inputs on phones:** keep font size at 16px or more so iOS doesn't zoom; use `min-height` of 44px or
  more for tap targets.
- **One hero, not ten.** If everything shimmers, nothing stands out.
- **Don't mutate behaviour to get a look.** Observe instead, as with the replayed shimmer.

## Done when

- [ ] Every ornament traces back to the reference.
- [ ] All original ids, classes and behaviour are intact, with no new page or console errors.
- [ ] Clean at desktop and phone widths, and readable with animations off.
- [ ] Numbers read correctly, text contrast passes, browser widgets are themed.
- [ ] The user has seen it running locally before the commit.
