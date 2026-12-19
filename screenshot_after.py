#!/usr/bin/env python3
"""Take after screenshots for all pages at 4 viewport widths."""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

PAGES = [
    "index.html",
    "services.html",
    "work.html",
    "how-we-build.html",
    "about.html",
    "coaching.html",
    "contact.html",
    "areas.html",
    "townhomes-multi-family.html",
    "plan-your-build.html",
    "calgary-inner-city.html",
    "fort-mcmurray.html",
    "southern-alberta.html",
    "service-build-it-yourself.html",
    "service-coaching.html",
    "service-commercial-builds.html",
    "service-custom-homes.html",
    "service-fort-mcmurray-rebuilds.html",
    "service-infill-duplexes.html",
    "service-renovations-additions.html",
    "service-townhomes-multi-unit.html",
    "commercial.html",
]

VIEWPORTS = [
    (360, "360px"),
    (390, "390px"),
    (430, "430px"),
    (1440, "1440px"),
]

async def main():
    base_dir = Path(__file__).parent
    out_dir = base_dir / "screenshots_after"
    out_dir.mkdir(exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch()

        for page_name in PAGES:
            page_path = base_dir / page_name
            if not page_path.exists():
                print(f"SKIP: {page_name} not found")
                continue

            page_url = page_path.as_uri()
            print(f"\n=== {page_name} ===")

            for width, label in VIEWPORTS:
                height = 800 if width < 1440 else 1000
                context = await browser.new_context(
                    viewport={"width": width, "height": height},
                    device_scale_factor=2,
                )
                page = await context.new_page()

                try:
                    await page.goto(page_url, wait_until="networkidle", timeout=30000)
                    await page.wait_for_timeout(500)  # let animations settle

                    # Scroll to top for consistent screenshots
                    await page.evaluate("window.scrollTo(0, 0)")
                    await page.wait_for_timeout(300)

                    out_file = out_dir / f"{page_name.replace('.html', '')}-{label}.png"
                    await page.screenshot(path=str(out_file), full_page=True)
                    print(f"  {label}: {out_file.name}")
                except Exception as e:
                    print(f"  {label}: ERROR - {e}")
                finally:
                    await context.close()

        await browser.close()

    print(f"\nDone! Screenshots saved to {out_dir}")

if __name__ == "__main__":
    asyncio.run(main())