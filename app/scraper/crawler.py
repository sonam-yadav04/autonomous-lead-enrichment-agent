"""Domain crawling and relevant internal page discovery."""

from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from playwright.async_api import Browser, async_playwright
from app.config import MAX_PAGES_PER_DOMAIN
from app.extraction.schemas import ScrapedPage, ScrapedSiteData
from app.scraper.browser import fetch_page, launch_browser
from app.utils.logger import get_logger
from app.scraper.content_extractor import extract_emails, extract_linkedin_urls
import re

logger = get_logger(__name__)

RELEVANT_KEYWORDS = ("about", "team",  "leadership", "company","contact", "pricing")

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

def _link_priority(url: str) -> int | None:
    """Rank a URL by its path words; None means it is not relevant."""
    words = set(re.split(r"[/\-_.]+", urlparse(url).path.lower()))
    for rank, keyword in enumerate(RELEVANT_KEYWORDS):
        if keyword in words:
            return rank
    return None

def find_relevant_links(html: str, base_url: str, base_domain: str) -> list[str]:
    """Extract deduplicated internal URLs matching high-signal company keywords."""
    if not html:
        return []

    soup = BeautifulSoup(html, "html.parser")
    ranked: dict[str, int] = {}

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue

        absolute_url = urljoin(base_url, href)
        normalized = _normalize_url(absolute_url)

        if not _is_internal_url(normalized, base_domain):
            continue

        rank = _link_priority(normalized)
        if rank is not None:
            ranked[normalized] = rank

    return sorted(ranked, key=ranked.get)


def _to_scraped_page(page_data: dict) -> ScrapedPage:
    """Convert a fetch_page() result dictionary into a ScrapedPage."""

    soup = BeautifulSoup(page_data.get("html", ""), "html.parser")
    hrefs = [tag["href"].strip() for tag in soup.find_all("a", href=True)]
    mailtos = [h[7:].split("?")[0] for h in hrefs if h.lower().startswith("mailto:")]

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose() 
         
    visible_text = soup.get_text(separator=" ", strip=True)
    emails = extract_emails(" ".join([visible_text, *mailtos]))
    linkedin_urls = extract_linkedin_urls(" ".join(hrefs))

    # Menus and footers waste the LLM's limited input.
    for tag in soup(["nav", "footer"]):
        tag.decompose()

    return ScrapedPage(
        url=page_data["url"],
        title=page_data.get("title", ""),
        text=soup.get_text(separator=" ", strip=True),
        emails=emails,
        linkedin_urls=linkedin_urls,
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
