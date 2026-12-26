import asyncio
from unittest.mock import AsyncMock, MagicMock
import pytest
from app.scraper import browser


def make_page(status: int, text: str = "Welcome to Acme") -> AsyncMock:
    page = AsyncMock()
    page.goto.return_value = MagicMock(status=status, headers={})
    page.title.return_value = "Acme"
    page.inner_text.return_value = text
    page.content.return_value = "<p>Welcome</p>"
    return page

def fetch(*pages) -> dict:
    fake = AsyncMock()
    fake.new_page.side_effect = pages
    return asyncio.run(browser.fetch_page(fake, "https://acme.com"))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(browser.asyncio, "sleep", AsyncMock())

def test_success():
    assert fetch(make_page(200))["html"] == "<p>Welcome</p>"


def test_404_returns_empty_html():
    result = fetch(make_page(404))
    assert result["html"] == ""
    assert result["status"] == 404

def test_429_is_retried():
    assert fetch(make_page(429), make_page(200))["status"] == 200

def test_429_gives_up_after_retries():
    pages = [make_page(429) for _ in range(browser.MAX_RETRIES + 1)]
    assert fetch(*pages)["html"] == ""

def test_captcha_page_is_skipped():
    assert fetch(make_page(200, "Verify you are human"))["html"] == ""