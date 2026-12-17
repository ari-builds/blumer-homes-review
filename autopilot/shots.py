#!/usr/bin/env python3
"""Screenshots for the checker: iPhone 13 WebKit + desktop Chromium.
Usage: shots.py <url> <prefix>  -> prints {"iphone13": [b64...], "desktop": [b64...]}
Saves <prefix>-iphone13.png / <prefix>-desktop.png too."""
import asyncio
import base64
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright

SHOTS = [("iphone13", 390, 844, "webkit"), ("desktop", 1440, 900, "chromium")]


async def run(url, prefix):
    out = {}
    async with async_playwright() as p:
        for name, w, h, btype in SHOTS:
            browser = await getattr(p, btype).launch()
            ctx = await browser.new_context(
                viewport={"width": w, "height": h}, device_scale_factor=2,
                has_touch=(btype == "webkit"),
                is_mobile=(btype == "webkit"))
            page = await ctx.new_page()
            await page.goto(url, wait_until="networkidle")
            await asyncio.sleep(0.6)
            # top-of-page viewport shot (never taller than 16000px)
            shot = await page.screenshot()
            Path(prefix + "-" + name + ".png").write_bytes(shot)
            out[name] = [base64.b64encode(shot).decode()]
            await browser.close()
    return out


if __name__ == "__main__":
    url, prefix = sys.argv[1], sys.argv[2]
    print(json.dumps(asyncio.run(run(url, prefix))))
