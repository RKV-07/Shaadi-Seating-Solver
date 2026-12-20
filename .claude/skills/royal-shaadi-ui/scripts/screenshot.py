"""Drive the planner and seat finder through the whole flow and screenshot each step.

Start the laptop server first:   python api/local.py
Then run:  uv run --no-project --python 3.12 --with playwright python .claude/skills/royal-shaadi-ui/scripts/screenshot.py OUT_DIR [PUBLIC_ID]
(First time only: uv run --no-project --python 3.12 --with playwright playwright install chromium)
The finder shots need a published wedding: pass its publicId, or skip them.
"""
import os
import sys
from playwright.sync_api import sync_playwright
S = sys.argv[1]; A = "http://127.0.0.1:8080"
PUBLIC_ID = sys.argv[2] if len(sys.argv) > 2 else None
os.makedirs(S, exist_ok=True)
CSV = "name,family,side,accessible\nMamaji,Mama,bride,\nMamiji,Mama,bride,\nChachaji,Chacha,bride,\nChachiji,Chacha,bride,\nNani,,bride,\nDadaji,Sharma,groom,yes\nKamla Devi,Sharma,groom,\nSunita Rao,Rao,groom,\nKarthik Rao,Rao,groom,\n"
errors = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1366, "height": 900})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto(A + "/"); pg.wait_for_timeout(1500)
    pg.screenshot(path=f"{S}/1-planner-empty.png")
    pg.fill("#csv", CSV); pg.click("#load-guests"); pg.wait_for_timeout(700)
    pg.fill("#tables-text", "T1 4 heater\nT2 4 accessible\nT3 4"); pg.click("#load-tables"); pg.wait_for_timeout(700)
    pg.click("#make-plan"); pg.wait_for_timeout(2500)
    pg.screenshot(path=f"{S}/2-planner-plan.png", full_page=True)
    # lock the first lock button, add a late family, re-plan
    pg.locator(".lock").first.click(); pg.wait_for_timeout(500)
    pg.fill("#csv", CSV + "Rohit,Mehta,groom,\nNeha,Mehta,groom,\n"); pg.click("#load-guests"); pg.wait_for_timeout(700)
    pg.click("#replan"); pg.wait_for_timeout(900)
    pg.screenshot(path=f"{S}/3-planner-replan-shimmer.png")
    pg.wait_for_timeout(2000)
    pg.screenshot(path=f"{S}/4-planner-replan.png", full_page=True)
    print("headline:", pg.inner_text("#headline"))
    if not PUBLIC_ID:
        b.close(); print("errors:", errors); sys.exit(0)
    m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    m.on("pageerror", lambda e: errors.append(str(e)))
    m.goto(A + "/find.html?e=" + PUBLIC_ID); m.wait_for_timeout(1500)
    m.screenshot(path=f"{S}/5-finder-start.png")
    m.fill("#q", "kam"); m.wait_for_timeout(2800)
    m.screenshot(path=f"{S}/6-finder-found.png")
    m.fill("#q", "ra"); m.wait_for_timeout(1200)
    m.screenshot(path=f"{S}/7-finder-many.png")
    b.close()
print("errors:", errors)
