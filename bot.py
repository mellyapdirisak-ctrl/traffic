import asyncio, random, sys
from playwright.async_api import async_playwright

TARGETS_FILE = "targets.txt"
PARALLEL = 4
DEFAULT_COUNT = 20

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Linux; Android 14; SM-A155F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]

REFS = ["https://www.google.com/", "https://www.facebook.com/", "https://www.bing.com/"]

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

async def visit(browser, url, n):
    sem = asyncio.Semaphore(PARALLEL)

    async def one(i):
        async with sem:
            ctx = await browser.new_context(
                user_agent=random.choice(UAS),
                viewport={"width": random.randint(360, 1440), "height": random.randint(640, 1000)},
                locale=random.choice(["en-US", "so-SO", "ar-SA"]),
                referer=random.choice(REFS),
            )
            page = await ctx.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=60000)
                await page.wait_for_timeout(random.randint(4000, 8000))
                await page.mouse.move(random.randint(50, 500), random.randint(50, 500))
                for _ in range(random.randint(1, 3)):
                    await page.mouse.wheel(0, random.randint(300, 900))
                    await page.wait_for_timeout(random.randint(800, 2000))
                print(f"[{i}/{n}] OK  {url}", flush=True)
            except Exception as e:
                print(f"[{i}/{n}] ERR {type(e).__name__}: {e}", flush=True)
            finally:
                await ctx.close()

    await asyncio.gather(*(one(i) for i in range(1, n + 1)))

async def main():
    targets = load_targets()
    if not targets:
        print("targets.txt is empty")
        return 1
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
        for url, n in targets:
            print(f"=== {url} x{n}", flush=True)
            await visit(browser, url, n)
        await browser.close()
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
