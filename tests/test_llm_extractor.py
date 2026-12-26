import json
from unittest.mock import MagicMock
import pytest
from groq import GroqError
from app.extraction import llm_extractor

@pytest.fixture
def client(monkeypatch):
    fake = MagicMock()
    monkeypatch.setattr(llm_extractor, "Groq", MagicMock(return_value=fake))
    monkeypatch.setattr(llm_extractor, "GROQ_API_KEY", "test-key")
    return fake


def reply(content: str) -> MagicMock:
    response = MagicMock()
    response.choices[0].message.content = content
    response.usage.prompt_tokens = 10
    response.usage.completion_tokens = 5
    response.usage.total_tokens = 15
    return response


def test_valid_json(client):
    data = {
        "company_overview": "Acme builds tools. Developers use them.",
        "target_audience": "Developers",
        "contact_emails": [],
        "leadership_team": [],
    }
    client.chat.completions.create.return_value = reply(json.dumps(data))

    intelligence, _ = llm_extractor.extract_company_intelligence("Acme text")

    assert intelligence.target_audience == "Developers"
    assert intelligence.confidence_score == 0.5


def test_invalid_json(client):
    client.chat.completions.create.return_value = reply("not json")

    intelligence, _ = llm_extractor.extract_company_intelligence("Acme text")

    assert intelligence is None


def test_api_error(client):
    client.chat.completions.create.side_effect = GroqError("boom")
    intelligence, _ = llm_extractor.extract_company_intelligence("Acme text")
    assert intelligence is None