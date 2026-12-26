from pydantic import BaseModel, Field, field_validator

# Data collected from one webpage
class ScrapedPage(BaseModel):
    url: str
    title: str = ""
    text: str = ""
    emails: list[str] = Field(default_factory=list)
    linkedin_urls: list[str] = Field(default_factory=list)


# Collection of scraped pages for one company
class ScrapedSiteData(BaseModel):
    domain: str
    pages: list[ScrapedPage] = Field(default_factory=list)


# Leadership information
class LeadershipMember(BaseModel):
    name: str
    role: str
    linkedin_url: str | None = None

class CompanyIntelligence(BaseModel):
    company_overview: str
    target_audience: str
    contact_emails: list[str] = Field(default_factory=list)
    leadership_team: list[LeadershipMember] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0)

    @field_validator("company_overview", "target_audience", mode="before")
    @classmethod
    def fill_missing_text(cls, value):
        return value or "Not stated on the website."


# Final output for one enriched company
class EnrichedLead(BaseModel):
    domain: str
    source_urls: list[str] = Field(default_factory=list)
    intelligence: CompanyIntelligence
