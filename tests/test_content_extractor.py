from app.extraction.schemas import ScrapedPage, ScrapedSiteData
from app.scraper.content_extractor import (
    extract_content,
    extract_emails,
    extract_linkedin_urls,
)

def test_emails_are_lowercased_and_unique():
    assert extract_emails("Info@Acme.com info@acme.com") == ["info@acme.com"]

def test_image_names_are_not_emails():
    assert extract_emails("logo@2x.png") == []

def test_linkedin_urls_are_normalized():
    text = "linkedin.com/in/asha/ https://linkedin.com/company/acme"
    assert extract_linkedin_urls(text) == [
        "https://linkedin.com/in/asha",
        "https://linkedin.com/company/acme",
    ]

def test_results_are_combined_across_pages():
    pages = [
        ScrapedPage(url="a", text="hi@acme.com"),
        ScrapedPage(url="b", text="hi@acme.com sales@acme.com"),
    ]
    result = extract_content(ScrapedSiteData(domain="acme.com", pages=pages))
    assert result["emails"] == ["hi@acme.com", "sales@acme.com"]

def test_no_pages():
    result = extract_content(ScrapedSiteData(domain="acme.com"))
    assert result["emails"] == []
    assert result["linkedin_urls"] == []