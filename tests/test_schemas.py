import pytest
from pydantic import ValidationError
from app.extraction.schemas import CompanyIntelligence, LeadershipMember, ScrapedPage

def make_data(**overrides) -> dict:
    return {
        "company_overview": "Acme builds tools. Developers use them.",
        "target_audience": "Developers",
        "confidence_score": 0.5,
        **overrides,
    }

def test_scraped_page_defaults():
    page = ScrapedPage(url="https://acme.com")
    assert page.text == ""
    assert page.emails == []

def test_valid_intelligence():
    result = CompanyIntelligence.model_validate(make_data())
    assert result.leadership_team == []


@pytest.mark.parametrize("score", [-0.1, 1.1])
def test_score_out_of_range_is_rejected(score):
    with pytest.raises(ValidationError):
        CompanyIntelligence.model_validate(make_data(confidence_score=score))


def test_missing_fields_are_rejected():
    with pytest.raises(ValidationError):
        CompanyIntelligence.model_validate({"confidence_score": 0.5})


def test_linkedin_url_is_optional():
    assert LeadershipMember(name="Asha", role="CEO").linkedin_url is None