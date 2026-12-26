from app.config import MAX_TEXT_LENGTH
from app.extraction.schemas import ScrapedPage, ScrapedSiteData
from app.processing.text_cleaner import clean_page_text, clean_site_text

def make_site(*texts: str) -> ScrapedSiteData:
    pages = [ScrapedPage(url=f"https://acme.com/{i}", text=t) for i, t in enumerate(texts)]
    return ScrapedSiteData(domain="acme.com", pages=pages)

def test_removes_scripts_and_tags():
    assert clean_page_text("<script>var x = 1;</script><p>Hello</p>") == "Hello"

def test_removes_boilerplate():
    assert clean_page_text("Skip to content Acme Back to top") == "Acme"

def test_collapses_whitespace_and_blank_lines():
    assert clean_page_text("Acme    tools\n\n\n  for devs  ") == "Acme tools\nfor devs"

def test_empty_input():
    assert clean_page_text("") == ""
    assert clean_site_text(make_site()) == ""

def test_adds_source_and_removes_duplicate_pages():
    result = clean_site_text(make_site("Same text", "Same text"))
    assert result == "Source: https://acme.com/0\nSame text"

def test_truncates_long_text():
    result = clean_site_text(make_site("a" * (MAX_TEXT_LENGTH + 100)))
    assert len(result) == MAX_TEXT_LENGTH