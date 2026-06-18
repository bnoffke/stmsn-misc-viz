"""Screenshot a generated map HTML for visual QA (requires `python -m http.server 8000` running from the project root)."""

import sys

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/general/taxes_per_sqft_3d.html"
OUT = sys.argv[2] if len(sys.argv) > 2 else "taxes_per_sqft_3d.png"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.on("console", lambda msg: print(f"[console:{msg.type}] {msg.text}"))
    page.on("pageerror", lambda exc: print(f"[pageerror] {exc}"))
    page.goto(URL)
    page.wait_for_timeout(15000)  # let deck.gl finish parsing + rendering the embedded data
    page.screenshot(path=OUT)
    browser.close()

print(f"Saved {OUT}")
