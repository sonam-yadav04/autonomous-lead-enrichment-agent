"""Lead enrichment pipeline."""
import asyncio
import json
from pathlib import Path
from playwright.async_api import Browser, async_playwright
from app.extraction.llm_extractor import extract_company_intelligence
from app.extraction.prompts import confidence_score
from app.extraction.schemas import EnrichedLead, ScrapedSiteData
from app.processing.text_cleaner import clean_site_text
from app.scraper.browser import launch_browser
from app.scraper.content_extractor import extract_content
from app.scraper.crawler import crawl_domain
from app.utils.cost_tracker import track_token_usage
from app.utils.logger import get_logger

logger = get_logger(__name__)

TARGET_DOMAINS: list[str] = [ "postman.com", "supabase.com", "vapi.ai",]

OUTPUT_FILE: Path = Path(__file__).resolve().parent.parent / "output" / "enriched_leads.json"
TEXT_BUDGET = 14_000  
MAX_LINKS = 20

def _share_budget(site_data: ScrapedSiteData) -> ScrapedSiteData:
    """Trim each page so one long page cannot push the others out."""
    per_page = TEXT_BUDGET // len(site_data.pages)
    pages = [p.model_copy(update={"text": p.text[:per_page]}) for p in site_data.pages]
    return site_data.model_copy(update={"pages": pages})

def _url_key(url) -> str:
    return str(url).rstrip("/").lower()

async def process_company(domain: str, browser: Browser) -> EnrichedLead | None:
    """Run the full enrichment pipeline for a single company domain."""
    logger.info("Processing company: %s", domain)

    site_data = await crawl_domain(domain, browser=browser)
    if not site_data.pages:
        logger.warning("No pages scraped for %s. Skipping.", domain)
        return None

    extracted = extract_content(site_data)
    cleaned_text = clean_site_text(_share_budget(extracted["site_data"]))
    if not cleaned_text:
        logger.warning("No usable text left after cleaning for %s. Skipping.", domain)
        return None

    links = extracted["linkedin_urls"][:MAX_LINKS]
    if links:
        cleaned_text += "\n\nLinkedIn links found on the site:\n" + "\n".join(links)

    intelligence, usage = extract_company_intelligence(cleaned_text)
    if usage is not None:
        track_token_usage(usage,domain)

    if intelligence is None:
        logger.warning("LLM extraction returned no result for %s. Skipping.", domain)
        return None

    # Keep only LinkedIn URLs that really appear on the site.
    found = {_url_key(url) for url in extracted["linkedin_urls"]}
    leaders = [
        person
        if person.linkedin_url and _url_key(person.linkedin_url) in found
        else person.model_copy(update={"linkedin_url": None})
        for person in intelligence.leadership_team
    ]

    # Emails come from the scraper, not the model.
    intelligence = intelligence.model_copy(
        update={"contact_emails": extracted["emails"], "leadership_team": leaders}
    )
    score = confidence_score(intelligence.model_dump())
    intelligence = intelligence.model_copy(update={"confidence_score": score})

    if score == 0:
        logger.warning("Insufficient data for %s.", domain)
    else:
        logger.info("Successfully enriched company: %s", domain)

    return EnrichedLead(
        domain=site_data.domain,
        source_urls=[page.url for page in extracted["site_data"].pages],
        intelligence=intelligence,
    )

def save_results(results: list[EnrichedLead], output_path: Path = OUTPUT_FILE) -> None:
    """Save enriched leads to a JSON file, creating parent folders if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = [lead.model_dump(mode="json") for lead in results]

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(serialized, file, indent=2, ensure_ascii=False)

    logger.info("Saved %d leads to %s", len(results), output_path)

async def run_pipeline(domains: list[str] | None = None) -> list[EnrichedLead]:
    """Launch a shared browser, process all target domains, and save the results."""
    results: list[EnrichedLead] = []

    async with async_playwright() as playwright:
        browser = await launch_browser(playwright)
        try:
            for domain in domains or TARGET_DOMAINS:
                try:
                    lead = await process_company(domain, browser)
                    if lead is not None:
                        results.append(lead)
                except Exception as exc:
                    logger.error("Unexpected error while processing %s: %s", domain, exc, exc_info=True)
        finally:
            await browser.close()
            logger.info("Browser closed.")
    save_results(results)
    return results

if __name__ == "__main__":
    asyncio.run(run_pipeline())