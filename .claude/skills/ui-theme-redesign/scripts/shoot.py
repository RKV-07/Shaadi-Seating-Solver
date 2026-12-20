"""Screenshot pages at several widths in headless Chromium and report page errors.

    uv run --no-project --python 3.12 --with playwright python shoot.py OUT_DIR URL [URL ...] \
        [--sizes 1366x900,390x844] [--wait 1500] [--full]

Files are named <n>-<width>.png. Exits with status 1 if any page error or console error appeared.
First time on a machine (downloads about 130 MB; ask the user first):
    uv run --no-project --python 3.12 --with playwright playwright install chromium
For flows (typing, clicking), copy this and add page.fill / page.click steps before the screenshot.
"""
import argparse
import os
import sys

from playwright.sync_api import sync_playwright


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("urls", nargs="+")
    ap.add_argument("--sizes", default="1366x900,390x844")
    ap.add_argument("--wait", type=int, default=1500, help="ms to let fonts and entrance animations finish")
    ap.add_argument("--full", action="store_true", help="capture the full page height")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n, url in enumerate(args.urls, 1):
            for size in args.sizes.split(","):
                w, h = (int(v) for v in size.split("x"))
                page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 600 else 1)
                page.on("pageerror", lambda e, u=url: errors.append(f"{u}: {e}"))
                page.on("console", lambda m, u=url: m.type == "error" and errors.append(f"{u}: {m.text}"))
                page.goto(url)
                page.wait_for_timeout(args.wait)
                path = os.path.join(args.out, f"{n}-{w}.png")
                page.screenshot(path=path, full_page=args.full)
                print(path)
                page.close()
        browser.close()
    print("errors:", errors or "none")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
