"""Playwright browser lifecycle and page rendering management."""

from playwright.async_api import Playwright, Browser
from app.config import BROWSER_TIMEOUT
from app.utils.logger import get_logger

logger = get_logger(__name__)

async def launch_browser(playwright: Playwright) -> Browser:
    logger.info("Launching browser")
    return await playwright.chromium.launch(headless=True)

async def fetch_page(browser: Browser, url: str) -> dict:
   """Visit a URL and return its title and HTML content."""
   page = await browser.new_page()
   try:
        logger.info("Fetching URL: %s", url)

        response = await page.goto(
            url,
            timeout=BROWSER_TIMEOUT,
            wait_until="domcontentloaded"
        )

        if response and response.status >= 400:
            logger.warning(
                "HTTP error %s while fetching %s",
                response.status,
                url
            )

        title = await page.title()
        html = await page.content()

        return {
            "url": url,
            "title": title,
            "html": html,
            "status": response.status if response else None
        }

    except Exception as e:
        logger.error("Failed to fetch %s: %s", url, e)
        return {
            "url": url,
            "title": "",
            "html": "",
            "status": None
        }

    finally:
        await page.close()
 
 