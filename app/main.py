import asyncio
import json
from pathlib import Path
from playwright.async_api import Browser, async_playwright
from app.extraction.llm_extractor import extract_company_intelligence
from app.extraction.schemas import EnrichedLead
from app.processing.text_cleaner import clean_site_text
from app.scraper.browser import launch_browser
from app.scraper.content_extractor import extract_content
from app.scraper.crawler import crawl_domain
from app.utils.cost_tracker import track_token_usage
from app.utils.logger import get_logger

logger = get_logger(__name__)

TARGET_DOMAINS: list[str] = [
    "postman.com",
    "supabase.com",
    "vapi.ai",
]

OUTPUT_FILE: Path = Path(__file__).resolve().parent.parent / "output" / "enriched_leads.json"

async def process_company(domain: str, browser: Browser) -> EnrichedLead | None:
    """Run the full enrichment pipeline for a single company domain."""
    logger.info("Processing company: %s", domain)

    site_data = await crawl_domain(domain, browser=browser)
    if not site_data.pages:
        logger.warning("No pages scraped for %s. Skipping.", domain)
        return None

    extracted_data = extract_content(site_data)
    cleaned_text = clean_site_text(extracted_data["site_data"])
    if not cleaned_text:
        logger.warning("No usable text left after cleaning for %s. Skipping.", domain)
        return None

    intelligence, usage = extract_company_intelligence(cleaned_text)
    if usage is not None:
        track_token_usage(usage)

    if intelligence is None:
        logger.warning("LLM extraction returned no result for %s. Skipping.", domain)
        return None

    source_urls = [page.url for page in extracted_data["site_data"].pages]
    enriched_lead = EnrichedLead(
        domain=site_data.domain,
        source_urls=source_urls,
        intelligence=intelligence,
    )

    logger.info("Successfully enriched company: %s", domain)
    return enriched_lead


def save_results(results: list[EnrichedLead], output_path: Path = OUTPUT_FILE) -> None:
    """Save enriched lead objects to a JSON file, creating parent folders if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = [lead.model_dump() for lead in results]

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(serialized, file, indent=2, ensure_ascii=False)

    logger.info("Saved %d enriched leads to %s", len(results), output_path)


async def run_pipeline(domains: list[str] | None = None) -> list[EnrichedLead]:
    """Launch a shared browser, process all target domains, and save the results."""
    target_domains = domains or TARGET_DOMAINS
    results: list[EnrichedLead] = []

    async with async_playwright() as playwright:
        browser = await launch_browser(playwright)
        try:
            for domain in target_domains:
                try:
                    lead = await process_company(domain, browser)
                    if lead is not None:
                        results.append(lead)
                except Exception as exc:
                    logger.error(
                        "Unexpected error while processing %s: %s",
                        domain,
                        exc,
                        exc_info=True,
                    )
        finally:
            await browser.close()
            logger.info("Browser closed.")

    save_results(results)
    return results


if __name__ == "__main__":
    asyncio.run(run_pipeline())
