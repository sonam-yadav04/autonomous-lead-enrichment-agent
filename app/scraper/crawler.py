"""Domain crawling and relevant internal page discovery"""

from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from playwright.async_api import Browser, async_playwright
from app.config import MAX_PAGES_PER_DOMAIN
from app.extraction.schemas import ScrapedPage, ScrapedSiteData
from app.scraper.browser import fetch_page, launch_browser
from app.utils.logger import get_logger

logger = get_logger(__name__)

RELEVANT_KEYWORDS = ("about", "team", "company", "leadership", "contact", "pricing")

def _parse_domain_and_homepage(domain: str) -> tuple[str, str]:
    """Normalize a raw domain string into (clean_domain, homepage_url)."""
    raw = domain.strip()
    if not raw.startswith(("http://", "https://")):
        raw = f"https://{raw}"

    parsed = urlparse(raw)
    host = parsed.netloc.lower()
    clean_domain = host.removeprefix("www.")
    homepage_url = f"{parsed.scheme}://{host}"
    return clean_domain, homepage_url


def _normalize_url(url: str) -> str:
    """Remove URL fragments and trailing slashes for reliable deduplication."""
    parsed = urlparse(url)
    clean_path = parsed.path.rstrip("/")
    return f"{parsed.scheme}://{parsed.netloc.lower()}{clean_path}"


def _is_internal_url(url: str, base_domain: str) -> bool:
    """Return True if the URL uses http(s) and belongs to the target domain."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False

    host = parsed.netloc.lower().removeprefix("www.")
    return host == base_domain


def find_relevant_links(html: str, base_url: str, base_domain: str) -> list[str]:
    """Extract deduplicated internal URLs matching high-signal company keywords."""
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    relevant_urls: list[str] = []
    seen: set[str] = set() # type annotation , means set contains str's 

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue

        absolute_url = urljoin(base_url, href)
        normalized = _normalize_url(absolute_url)

        if normalized in seen or not _is_internal_url(normalized, base_domain):
            continue

        path_lower = urlparse(normalized).path.lower()
        if any(keyword in path_lower for keyword in RELEVANT_KEYWORDS):
            seen.add(normalized)
            relevant_urls.append(normalized)

    return relevant_urls


def _to_scraped_page(page_data: dict) -> ScrapedPage:
    """Convert a fetch_page() result dictionary into a validated ScrapedPage."""
    html = page_data.get("html", "")
    text = ""
    if html:
        soup = BeautifulSoup(html, "html.parser")
        text = soup.get_text(separator=" ", strip=True)
        print(text) # for -debugging

    return ScrapedPage(
        url=page_data["url"],
        title=page_data.get("title", ""),
        text=text,
    )


async def _crawl_with_browser(browser: Browser, domain: str) -> ScrapedSiteData:
    """Crawl a company's homepage and up to MAX_PAGES_PER_DOMAIN relevant pages."""
    clean_domain, homepage_url = _parse_domain_and_homepage(domain)
    visited: set[str] = {_normalize_url(homepage_url)}
    pages: list[ScrapedPage] = []

    logger.info("Starting crawl for domain: %s", clean_domain)
    homepage_data = await fetch_page(browser, homepage_url)

    if not homepage_data.get("html"):
        logger.warning("Could not load homepage for %s; stopping crawl.", clean_domain)
        return ScrapedSiteData(domain=clean_domain, pages=pages)

    pages.append(_to_scraped_page(homepage_data))

    candidate_links = find_relevant_links(
        html=homepage_data["html"],
        base_url=homepage_url,
        base_domain=clean_domain,
    )

    for link in candidate_links:
        if len(pages) >= MAX_PAGES_PER_DOMAIN:
            break
        if link in visited:
            continue

        visited.add(link)
        page_data = await fetch_page(browser, link)
        if not page_data.get("html"):
            logger.warning("Skipping failed or empty page: %s", link)
            continue

        pages.append(_to_scraped_page(page_data))

    logger.info("Finished crawl for %s (%d pages collected)", clean_domain, len(pages))
    return ScrapedSiteData(domain=clean_domain, pages=pages)


async def crawl_domain(domain: str, browser: Browser | None = None) -> ScrapedSiteData:
    """Crawl a single company domain, reusing a browser if one is provided."""
    if browser is not None:
        return await _crawl_with_browser(browser, domain)

    async with async_playwright() as playwright:
        owned_browser = await launch_browser(playwright)
        try:
            return await _crawl_with_browser(owned_browser, domain)
        finally:
            await owned_browser.close()
