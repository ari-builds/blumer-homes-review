#!/usr/bin/env python3
"""Independent checker: iPhone 13 WebKit + desktop Chromium screenshots,
NVIDIA vision judge (nemotron-3.5-super-vl-120b-a12b).

Returns: {"pass": true, "reason": "..."} or {"pass": false, "reason": "..."}
"""
import asyncio
import base64
import json
import os
import re
import sys
import tempfile
from pathlib import Path

try:
    from playwright.async_api import async_playwright
except ImportError:
    print(json.dumps({"pass": False, "reason": "playwright not installed"}))
    sys.exit(0)

from nvidia import vision


VIEWPORTS = [
    ("iphone13", 390, 844, "webkit"),  # iPhone 13 WebKit
    ("desktop", 1440, 900, "chromium"),  # desktop
]


async def screenshot(url, name, width, height, browser_type):
    async with async_playwright() as p:
        browser = await getattr(p, browser_type).launch()
        context = await browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=2,
            has_touch=(browser_type == "webkit"),
        )
        page = await context.new_page()
        await page.goto(url, wait_until="networkidle")
        await asyncio.sleep(0.5)
        shot = await page.screenshot(full_page=True)
        await browser.close()
        return shot


def main():
    spec = json.load(sys.stdin)
    url = spec["url"]
    before = spec.get("before_shots")  # optional pre-change shots (list of base64)
    after = spec.get("after_shots")    # optional post-change shots
    what = spec.get("change", "")      # human description of the expected change

    # If caller provided screenshots (after deploy), use them.
    # Otherwise fetch live.
    if after is None:
        print(json.dumps({"pass": False,
                          "reason": "no after shots; caller must provide"}))
        return

    prompt = ("You are a strict visual QA for a home-builder website. "
              "Compare the BEFORE and AFTER screenshots.\n"
              "Expected change: %s\n"
              "Answer JSON only: {\"pass\": true/false, \"reason\": \"...\"}.\n"
              "pass=true only if the change is visibly correct, no layout breakage, "
              "element present and styled correctly on BOTH viewports." % what)
    # vision takes list of data URLs; we have list of base64 strings
    data_urls = ["data:image/png;base64," + s for s in before + after]
    txt = vision(prompt, data_urls)
    try:
        res = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", txt.strip(), flags=re.M))
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", txt, re.S)
        res = json.loads(m.group(0)) if m else {"pass": False, "reason": "vision json parse failed"}
    print(json.dumps(res))


if __name__ == "__main__":
    main()
