import asyncio
from playwright.async_api import Playwright, Browser
from playwright.async_api import Error as PlaywrightError
from app.config import BROWSER_TIMEOUT
from app.utils.logger import get_logger

logger = get_logger(__name__)

MAX_RETRIES = 2
BLOCK_MARKERS = (
    "verify you are human", "verifying you are human", "checking your browser",
    "just a moment", "attention required", "are you a robot", "access denied",
    "unusual traffic",
)

def _is_blocked(title: str, text: str) -> bool:
    """Detect challenge pages. Real pages are long, so only short ones count."""
    if len(text) > 2000:
        return False
    content = f"{title} {text}".lower()
    return any(marker in content for marker in BLOCK_MARKERS)


async def launch_browser(playwright: Playwright) -> Browser:
    logger.info("Launching browser")
    return await playwright.chromium.launch(headless=True)

async def fetch_page(browser: Browser, url: str) -> dict:
   """Visit a URL and return its title and HTML content."""
   failed = {"url": url, "title": "", "html": "", "status": None}

   for attempt in range(MAX_RETRIES + 1):
      page = await browser.new_page()
      try:
            logger.info("Fetching URL: %s", url)
            response = await page.goto(url, timeout=BROWSER_TIMEOUT, wait_until="domcontentloaded")
            status = response.status if response else None

            if status == 429 and attempt < MAX_RETRIES:
                retry_after = response.headers.get("retry-after", "")
                delay = min(int(retry_after), 30) if retry_after.isdigit() else 5 * (attempt + 1)
                logger.warning("Rate limited on %s. Retrying in %ss.", url, delay)
                await asyncio.sleep(delay)
                continue

            if status and status >= 400:
                    logger.warning("HTTP error %s while fetching %s", status, url)
                    return {**failed, "status": status}        


            try:
                await page.wait_for_load_state("networkidle", timeout=5000)
            except PlaywrightError:
                pass  # Some sites never go idle; use what has loaded.

            title = await page.title()
            if _is_blocked(title, await page.inner_text("body")):
                logger.warning("Bot protection page detected, skipping: %s", url)
                return {**failed, "status": status}
            return {"url": url, "title": title, "html": await page.content(), "status": status}    
      except Exception as e:
           logger.error("Failed to fetch %s: %s", url, e)
           return failed
      finally:
          await page.close()
   return failed