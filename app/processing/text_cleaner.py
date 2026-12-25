import re
from app.config import MAX_TEXT_LENGTH
from app.extraction.schemas import ScrapedSiteData
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Matches <script>...</script> and <style>...</style> blocks (including multiline).
_SCRIPT_STYLE_PATTERN = re.compile(
    r"<(script|style|noscript)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL,
)

# Common website boilerplate phrases that add noise without company intelligence.
_NOISE_PATTERNS = (
    re.compile(r"\bskip to (?:main )?content\b", re.IGNORECASE),
    re.compile(r"\baccept (?:all )?cookies\b", re.IGNORECASE),
    re.compile(r"\bmanage cookie preferences\b", re.IGNORECASE),
    re.compile(r"\ball rights reserved\.?\b", re.IGNORECASE),
    re.compile(r"\bback to top\b", re.IGNORECASE),
)

def clean_page_text(text: str) -> str:
    """Remove script/style blocks, common boilerplate, and extra whitespace."""
    if not text:
        return ""

    cleaned = _SCRIPT_STYLE_PATTERN.sub(" ", text)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned) #finds every match of pattern in text and replaces it with replacement.

    for pattern in _NOISE_PATTERNS:
        cleaned = pattern.sub(" ", cleaned)

    # Normalize spaces/tabs on each line and collapse repeated blank lines.
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    lines = [line.strip() for line in cleaned.splitlines()]
    non_empty_lines = [line for line in lines if line]

    return "\n".join(non_empty_lines)

def clean_site_text(site_data: ScrapedSiteData) -> str:
    """Clean and combine text from all scraped pages, capped at MAX_TEXT_LENGTH."""
    if not site_data.pages:
        logger.warning("No pages to clean for domain: %s", site_data.domain)
        return ""
    cleaned_sections: list[str] = []
    seen_texts: set[str] = set()

    for page in site_data.pages:
        cleaned = clean_page_text(page.text)
        if not cleaned or cleaned in seen_texts:
          continue
        seen_texts.add(cleaned)
        cleaned_sections.append(f"Source: {page.url}\n{cleaned}")

    combined_text = "\n\n".join(cleaned_sections)

    if len(combined_text) > MAX_TEXT_LENGTH:
        logger.info(
            "Truncating cleaned text for %s from %d to %d characters",
            site_data.domain,
            len(combined_text),
            MAX_TEXT_LENGTH,
        )
        combined_text = combined_text[:MAX_TEXT_LENGTH].rstrip()

    logger.info(
        "Cleaned text for %s (%d pages -> %d characters)",
        site_data.domain,
        len(cleaned_sections),
        len(combined_text),
    )
    return combined_text
