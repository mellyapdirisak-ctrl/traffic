import asyncio
import os
import random
import sys

from playwright.async_api import async_playwright

TARGETS_FILE = "targets.txt"
SHOT_DIR = "failures"
PARALLEL = 4
DEFAULT_COUNT = 20
TIMEOUT = 60_000
BUDGET = 30 * 60

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 14; SM-A155F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]

REFS = ["https://www.google.com/", "https://www.bing.com/", "https://www.facebook.com/"]

STEALTH = "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"

stat = {"ok": 0, "err": 0}


def load_targets():
    out = []
    with open(TARGETS_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            url, _, count = line.partition(",")
            url = url.strip()
            if not url:
                continue
            try:
                n = int(count.strip())
            except ValueError:
                n = DEFAULT_COUNT
            out.append((url, max(1, n)))
    return out


async def one(browser, sem, url, i, n):
    async with sem:
        ctx = None
        try:
            ctx = await browser.new_context(
                user_agent=random.choice(UAS),
                viewport={
                    "width": random.randint(360, 1440),
                    "height": random.randint(700, 1000),
                },
                locale="en-US",
                extra_http_headers={"Accept-Language": "en-US,en;q=0.9"},
            )
            await ctx.add_init_script(STEALTH)
            page = await ctx.new_page()
            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=TIMEOUT,
                referer=random.choice(REFS),
            )
            await page.wait_for_timeout(random.randint(4000, 9000))
            for _ in range(random.randint(1, 3)):
                await page.mouse.wheel(0, random.randint(300, 900))
                await page.wait_for_timeout(random.randint(800, 1800))
            stat["ok"] += 1
            print(f"[{i}/{n}] OK  {(await page.title())[:50]}", flush=True)
        except Exception as e:
            stat["err"] += 1
            print(f"[{i}/{n}] ERR {type(e).__name__}: {str(e)[:150]}", flush=True)
            if ctx is not None and ctx.pages:
                try:
                    await ctx.pages[0].screenshot(path=f"{SHOT_DIR}/{i}.png", timeout=15000)
                except Exception:
                    pass
        finally:
            if ctx is not None:
                try:
                    await ctx.close()
                except Exception:
                    pass


async def main():
    os.makedirs(SHOT_DIR, exist_ok=True)
    targets = load_targets()
    if not targets:
        print("targets.txt waa madhan")
        return 1
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                ]
            )
            try:
                async with asyncio.timeout(BUDGET):
                    for url, n in targets:
                        print(f"=== {url} x{n}", flush=True)
                        sem = asyncio.Semaphore(PARALLEL)
                        await asyncio.gather(
                            *(one(browser, sem, url, i, n) for i in range(1, n + 1))
                        )
            finally:
                await browser.close()
    except TimeoutError:
        print("waqtigii dhammaaday")
    print(f"SUMMARY ok={stat['ok']} err={stat['err']}", flush=True)
    return 0 if stat["ok"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
