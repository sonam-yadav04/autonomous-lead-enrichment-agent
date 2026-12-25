import re
from app.extraction.schemas import ScrapedPage, ScrapedSiteData
from app.utils.logger import get_logger

logger = get_logger(__name__)

_EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_IGNORED_EMAIL_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")

_LINKEDIN_PATTERN = re.compile(
    r"(?:https?://)?(?:[a-z]{2,3}\.|www\.)?linkedin\.com/(?:in|company)/[a-zA-Z0-9_-]+/?",
    re.IGNORECASE,
)

def extract_emails(content: str) -> list[str]:
    """Extract unique, lowercase email addresses from text or HTML content."""
    if not content:
        return []

    matches = _EMAIL_PATTERN.findall(content)
    cleaned_emails: list[str] = [] # list containing valid emails

    for email in matches:
        normalized = email.strip().lower()
        if normalized.endswith(_IGNORED_EMAIL_EXTENSIONS):
            continue
        cleaned_emails.append(normalized)

    # Preserve discovery order while removing duplicates.
    return list(dict.fromkeys(cleaned_emails))


def extract_linkedin_urls(content: str) -> list[str]:
    """Extract unique, normalized LinkedIn profile or company URLs from content."""
    if not content:
        return []

    matches = _LINKEDIN_PATTERN.findall(content)
    cleaned_urls: list[str] = []

    for url in matches:
        normalized = url.strip().rstrip("/")
        if not normalized.lower().startswith(("http://", "https://")):
            normalized = f"https://{normalized}"
        cleaned_urls.append(normalized)
    return list(dict.fromkeys(cleaned_urls))


def extract_content(site_data: ScrapedSiteData) -> dict:
    """Extract deduplicated emails and LinkedIn URLs across all scraped pages."""
    if not site_data.pages:
        logger.warning("No scraped pages found for domain: %s", site_data.domain)
        return {
            "domain": site_data.domain,
            "emails": [],
            "linkedin_urls": [],
            "site_data": site_data,
        }

    all_emails: list[str] = []
    all_linkedin_urls: list[str] = []
    updated_pages: list[ScrapedPage] = []

    for page in site_data.pages:
        # Combine text and optional raw HTML if present on the page object.
        raw_html = getattr(page, "html", "") or ""
        combined_content = f"{page.text} {raw_html}".strip()

        if not combined_content:
            logger.debug("Empty content on page: %s", page.url)
            updated_pages.append(page)
            continue

        page_emails = list(dict.fromkeys([*page.emails, *extract_emails(combined_content)]))
        page_linkedin = list(
            dict.fromkeys([*page.linkedin_urls, *extract_linkedin_urls(combined_content)])
        )

        all_emails.extend(page_emails)
        all_linkedin_urls.extend(page_linkedin)

        updated_pages.append(
            page.model_copy(
                update={
                    "emails": page_emails,
                    "linkedin_urls": page_linkedin,
                }
            )
        )

    unique_emails = list(dict.fromkeys(all_emails))
    unique_linkedin_urls = list(dict.fromkeys(all_linkedin_urls))

    logger.info(
        "Extracted %d unique emails and %d LinkedIn URLs for %s",
        len(unique_emails),
        len(unique_linkedin_urls),
        site_data.domain,
    )

    return {
        "domain": site_data.domain,
        "emails": unique_emails,
        "linkedin_urls": unique_linkedin_urls,
        "site_data": ScrapedSiteData(domain=site_data.domain, pages=updated_pages),
    }

